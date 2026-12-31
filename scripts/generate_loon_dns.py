#!/usr/bin/env -S uv run --locked
"""从 Loon 的公开境外分流规则生成纯 Host 插件。只有运行入口会联网。"""

import os
import re
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import check_configs as config
else:
    import check_configs as config


MAX_BYTES = 2 * 1024 * 1024
SKIP = {"DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6", "IP-ASN", "USER-AGENT", "AND"}


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=15) as response:
                data = response.read(MAX_BYTES + 1)
                if response.status != 200 or response.url != url or len(data) > MAX_BYTES:
                    raise ValueError("响应异常")
                return data.decode("utf-8-sig")
        except (OSError, HTTPException):
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def parse_rules(name, text):
    """区分 Loon 行规则和 DOMAIN-SET，不把关键词或条件组合扩大为后缀。"""
    exact, suffixes = set(), set()
    skipped = 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";", "//")):
            continue
        line = re.split(r"\s+(?://|#|;)", line, maxsplit=1)[0].strip()
        if name.endswith("_Domain.list"):
            suffix = line.startswith(".")
            domain = line.removeprefix(".")
        else:
            fields = [part.strip() for part in line.split(",")]
            kind = fields[0].upper()
            if kind in SKIP and len(fields) >= 2 and fields[1]:
                skipped += 1
                continue
            if kind not in ("DOMAIN", "DOMAIN-SUFFIX") or len(fields) != 2:
                raise ValueError("未知的规则格式")
            domain = fields[1]
            suffix = kind == "DOMAIN-SUFFIX"

        domain = domain.lower().removesuffix(".")
        # 只接受明确使用的品牌顶级域，禁止将 com、cn 等整个后缀导向代理。
        if not config.valid_domain(domain) and not (suffix and name == "YouTube.list" and domain == "youtube"):
            raise ValueError("域名格式异常")
        (suffixes if suffix else exact).add(domain)

    # Apple.list 的域名在配套的 Apple_Domain.list 中。
    if not (exact or suffixes) and not (name == "Apple.list" and skipped):
        raise ValueError("缺少可转换的域名")
    return exact, suffixes


def mappings(exact, suffixes):
    """仅在已覆盖整个后缀时省略子域，精确规则不覆盖其子域。"""
    for domain in sorted(exact | suffixes):
        parts = domain.split(".")
        if any(".".join(parts[i:]) in suffixes for i in range(1, len(parts))):
            continue
        if "." in domain:
            yield domain
        if domain in suffixes:
            yield "*." + domain


def build(sections, fetch):
    urls = config.loon_dns_sources(sections)
    exact, suffixes, _ = config.loon_local_domains(sections)

    def load(url):
        name = Path(url).name
        try:
            return parse_rules(name, fetch(url))
        except (ValueError, OSError, HTTPException) as exc:
            raise ValueError(f"{name} 下载或解析失败（{type(exc).__name__}）") from None

    with ThreadPoolExecutor(max_workers=5) as pool:
        for domains, zones in pool.map(load, urls):
            exact.update(domains)
            suffixes.update(zones)
    lines = config.dns_plugin_header(urls)
    lines.extend(f"{key} = {config.LOON_SERVER}" for key in mappings(exact, suffixes))
    return "\n".join(lines) + "\n"


def update(template, output, fetch=download):
    original = template.read_bytes()
    previous = output.read_bytes() if output.exists() else None
    sections = config.parse_sections(original.decode("utf-8"))
    plugin = build(sections, fetch)
    count = config.check_loon_dns_plugin(sections, plugin)
    if previous and count < previous.count(b" = server:") * 0.9:
        raise ValueError("映射数量减少超过 10%，请检查上游规则")

    data = plugin.encode("utf-8")
    if previous == data:
        return count, False
    output.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=output.parent, delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            handle.write(data)
        temp.chmod(0o644)
        current = output.read_bytes() if output.exists() else None
        if template.read_bytes() != original or current != previous:
            raise ValueError("生成期间模板或插件被修改，请重新生成")
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)
    return count, True


if __name__ == "__main__":
    try:
        count, changed = update(config.ROOT / "loon/loon.conf", config.ROOT / config.LOON_PLUGIN)
    except (OSError, ValueError, KeyError) as error:
        detail = str(error) if type(error) is ValueError else type(error).__name__
        sys.exit(f"未更新 DNS 插件，{detail}。")
    print(f"已检查 19 份境外规则，{count} 条 DNS 映射，{'插件已更新' if changed else '无需修改'}。")
