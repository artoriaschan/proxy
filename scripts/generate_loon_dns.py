#!/usr/bin/env -S uv run --locked
"""从 Loon 的公开分流规则同步各端 DNS。--from-plugin 只读取本地插件。"""

import argparse
import fcntl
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
    from . import check_configs as config, dns_outputs
else:
    import check_configs as config
    import dns_outputs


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
    # 保留父域通配符，但不让上游的同名条目覆盖本地 Wi-Fi 认证映射。
    lines.extend(f"{key} = {config.LOON_SERVER}" for key in mappings(exact, suffixes) if not config.wifi_domain(key))
    return "\n".join(lines) + "\n"


def snapshot(path):
    if path.is_symlink():
        raise ValueError("目标不能是符号链接")
    return path.read_bytes() if path.exists() else None


def replace_file(path, expected, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(handle.name)
    try:
        with handle:
            handle.write(content)
        temp.chmod(0o644 if expected is None else path.stat().st_mode & 0o777)
        if snapshot(path) != expected:
            raise ValueError("生成期间文件被修改，请重新生成")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def publish(before, updates):
    """按快照提交，失败时仅回退仍为本次输出的文件。"""
    if any(snapshot(path) != previous for path, previous in before.items()):
        raise ValueError("生成期间文件被修改，请重新生成")
    written = []
    try:
        for path, data in updates.items():
            if data != before[path]:
                replace_file(path, before[path], data)
                written.append(path)
        for path, previous in before.items():
            if snapshot(path) != updates.get(path, previous):
                raise ValueError("生成期间文件被修改，请重新生成")
    except BaseException:
        failed = False
        for path in reversed(written):
            try:
                if snapshot(path) != updates[path]:
                    continue
                if before[path] is None:
                    path.unlink()
                else:
                    replace_file(path, updates[path], before[path])
            except (OSError, ValueError):
                failed = True
        if failed:
            raise ValueError("回滚未完成，请核对 DNS 文件") from None
        raise
    return bool(written)


def update(root, fetch=download, *, from_plugin=False):
    template = root / "loon/loon.conf"
    output = root / config.LOON_PLUGIN
    rules = root / dns_outputs.RULES
    with template.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        paths = [template, output, rules, *(root / key for key in dns_outputs.INLINE)]
        before = {path: snapshot(path) for path in paths}
        sections = config.parse_sections(before[template].decode("utf-8"))
        previous = before[output] or b""
        plugin = previous.decode("utf-8") if from_plugin else build(sections, fetch)
        count = config.check_loon_dns_plugin(sections, plugin)
        if count < previous.count(b" = server:") * 0.9:
            raise ValueError("映射数量减少超过 10%，请检查上游规则")

        keys = dns_outputs.host_keys(plugin)
        updates = {output: plugin.encode("utf-8"), rules: dns_outputs.mihomo_rules(keys).encode("utf-8")}
        for file in dns_outputs.INLINE:
            path = root / file
            if before[path] is None:
                raise ValueError(f"缺少 {file}")
            text = before[path].decode("utf-8")
            updates[path] = dns_outputs.inline_config(file, text, keys).encode("utf-8")
        return count, publish(before, updates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-plugin", action="store_true", help="仅从已校验的本地插件生成其他客户端的 DNS 规则")
    args = parser.parse_args()
    try:
        count, changed = update(config.ROOT, from_plugin=args.from_plugin)
    except (OSError, ValueError, KeyError) as error:
        detail = str(error) if type(error) is ValueError else type(error).__name__
        sys.exit(f"DNS 同步失败，{detail}。")
    print(f"已检查 {count} 条 Loon DNS 映射，{'已同步到各端' if changed else '无需修改'}。")
