"""将已校验的 Loon Host 映射转换为其他客户端可用的 DNS 规则。"""

import re

RULES = "rules/foreign-dns.yaml"
QUANTUMULT = "quantumultx/quantumult.conf"
SHADOWROCKET = "shadowrocket/shadowrocket.conf"
BEGIN = "# BEGIN GENERATED FOREIGN DNS"
END = "# END GENERATED FOREIGN DNS"
CLOUDFLARE = "https://cloudflare-dns.com/dns-query"
INLINE = {
    QUANTUMULT: ("[dns]", "doh-server=/{}/" + CLOUDFLARE),
    SHADOWROCKET: ("[Host]", "{} = server:" + CLOUDFLARE + "#proxy"),
}


def host_keys(plugin):
    return [line.partition(" = ")[0] for line in plugin.splitlines() if " = server:" in line]


def mihomo_rules(keys):
    """+. 同时匹配根域和子域。只有通配符时用 . 保留所有层级的子域。"""
    keys = set(keys)
    lines = ["# 由 scripts/generate_loon_dns.py 根据 Loon 境外 DNS 生成。", "payload:"]
    for name in sorted(keys):
        if name.startswith("*."):
            domain = name[2:]
            pattern = ("+." if domain in keys else ".") + domain
        elif "*." + name in keys:
            continue
        else:
            pattern = name
        lines.append(f"  - '{pattern}'")
    return "\n".join(lines) + "\n"


def inline_config(file, text, keys):
    """只替换指定小节中的生成内容，保留其余内容和原始换行符。"""
    section, pattern = INLINE[file]
    lines = text.splitlines(keepends=True)
    markers = [i for i, line in enumerate(lines) if line.strip() in (BEGIN, END)]
    if len(markers) != 2 or lines[markers[0]].rstrip() != BEGIN or lines[markers[1]].rstrip() != END:
        raise ValueError(f"{file} 境外 DNS 标记缺失、重复或顺序异常")
    first, last = markers
    headers = [line.strip() for line in lines[:first] if line.strip().startswith("[")]
    if not headers or headers[-1] != section:
        raise ValueError(f"{file} 境外 DNS 标记不在 {section} 中")
    # 旧块只允许同一格式的映射。标记移动时不要覆盖用户的其他配置。
    allowed = re.compile(re.escape(pattern).replace(re.escape("{}"), r"(?:\*\.)?[a-z0-9.-]+"))
    if any(line.strip() and not allowed.fullmatch(line.rstrip()) for line in lines[first + 1 : last]):
        raise ValueError(f"{file} 境外 DNS 生成区有其他内容")
    newline = "\r\n" if lines[first].endswith("\r\n") else "\n"
    body = "".join(pattern.format(key) + newline for key in keys)
    return "".join(lines[: first + 1]) + body + "".join(lines[last:])
