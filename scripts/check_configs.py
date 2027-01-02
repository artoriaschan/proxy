#!/usr/bin/env -S uv run --locked
"""离线检查五份客户端配置。错误信息不打印配置值，以免暴露私人订阅。"""

import re
import sys
from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:
    sys.exit("缺少 PyYAML，请在仓库根目录运行 uv run --locked scripts/check_configs.py")


if __package__:
    from . import dns_outputs
else:
    import dns_outputs


ROOT = Path(__file__).resolve().parents[1]
DOH = ["https://dns.alidns.com/dns-query", "https://doh.pub/dns-query"]
BOOTSTRAP = ["https://223.5.5.5/dns-query", "https://223.6.6.6/dns-query"]
LAN = ["+.local", "+.lan", "+.home.arpa", "localhost"]
LOGIN = [
    "*.10099.com.cn",
    "*.cmpassport.com",
    "*.jegotrip.com.cn",
    "*.icitymobile.mobi",
    "id6.me",
    "*.pingan.com.cn",
    "*.cmbchina.com",
]
WIFI_HOSTS = [
    "captive.apple.com",
    "connectivitycheck.gstatic.com",
    "connectivitycheck.android.com",
    "detectportal.firefox.com",
]
WIFI_ZONES = ["msftconnecttest.com", "msftncsi.com"]
YAML_WIFI = WIFI_HOSTS + ["+." + zone for zone in WIFI_ZONES]
INI_WIFI = WIFI_HOSTS + [key for zone in WIFI_ZONES for key in (zone, "*." + zone)]
LOON_DIRECT_SERVER = 'server:"' + ",".join(DOH) + '"'
WEBRTC = "🛑 WebRTC"
WEBRTC_CHOICES = ["REJECT", "全局代理", "DIRECT"]
STUN_HOST = "stun.l.google.com"
STUN_RULE = f"DOMAIN,{STUN_HOST},{WEBRTC}"
STUN_PORTS = ["3478", "5349", "19302"]
# 两份 Mihomo 配置沿用 Clash Verge 的真实 IP 例外。例外本身不拒绝解析。
YAML_STUN_REAL_IP = [
    "+.stun.playstation.net",
    STUN_HOST,
    *(f"stun{i}.l.google.com" for i in range(1, 5)),
    "+.stun.*.*",
    "+.stun.*.*.*",
    "+.stun.*.*.*.*",
]
REAL_IP = LAN + LOGIN + YAML_WIFI + YAML_STUN_REAL_IP
# YAML 的 +. 同时匹配根域和子域，INI 配置把两者分开列出。
INI_LAN = [host.removeprefix("+.") for host in LAN] + ["*" + host[1:] for host in LAN if host.startswith("+.")]
INI_REAL_IP = INI_LAN + LOGIN + INI_WIFI
LOON_ENET_SUB = "www.5bx6h.net"
CHECK_URL = "https://www.gstatic.com/generate_204"
LOON_PLUGIN = "loon/plugins/DNS.plugin"
LOON_PLUGIN_URL = f"https://raw.githubusercontent.com/artoriaschan/proxy/master/{LOON_PLUGIN}"
LOON_FOREIGN_DNS = (
    "https://dns.google/dns-query",
    "quic://unfiltered.adguard-dns.com:853",
    "h3://cloudflare-dns.com/dns-query",
)
LOON_SERVER = 'server:"' + ",".join(LOON_FOREIGN_DNS) + '"'
LOON_DNS_HEADER = (
    "#!name=境外 DNS",
    "#!desc=匹配境外规则的域名并发使用 Google DoH、AdGuard DoQ 和 Cloudflare DoH3。",
    "# 由 scripts/generate_loon_dns.py 生成。来源为 loon/loon.conf 本地代理域名和下列公开清单。",
)
BOXPROXY = "BoxProxy/Mihomo.yaml"
BOX_DNS = "🔗 DNS连接"
BOX_EHENTAI = ("E-hentai_域", "E-hentai_核心域")
AUTO = "♻️ 自动测速"
FINAL = "🕹️ 终极清单"
DEFAULTS = {
    "全局代理": "🇸🇬 新加坡",
    "🤖 AI": "🇸🇬 新加坡",
    **dict.fromkeys(
        (
            "Apple",
            "Discord",
            "GitHub",
            "Google",
            "Instagram",
            "Telegram",
            "TikTok",
            "Twitch",
            "X",
            "Spotify音乐",
            "🎬 国外视频",
            "💻 国外社交",
        ),
        "全局代理",
    ),
    "📺 港台番剧": "🇭🇰 香港",
    "哔哩哔哩": "DIRECT",
    "⚡ DNS": AUTO,
    FINAL: AUTO,
}
HEALTH = {"url": CHECK_URL, "interval": 1800, "timeout": 3000, "lazy": True}


def check(file, field, valid):
    if not valid:
        sys.exit(f"{file} 的 {field} 与公共设置不符")


def check_providers(file, cfg):
    client = Path(file).parent.name.lower()
    paths = []
    for section, prefix in (("proxy-providers", "./providers/"), ("rule-providers", f"./rules/{client}/")):
        for provider in cfg[section].values():
            if provider.get("type") == "inline":
                check(
                    file,
                    "内联名单",
                    isinstance(provider.get("payload"), list) and "path" not in provider and "url" not in provider,
                )
            elif provider.get("type") == "http":
                path = provider.get("path")
                check(
                    file,
                    f"{section} 缓存路径",
                    isinstance(path, str)
                    and path.startswith(prefix)
                    and re.fullmatch(r"[^./\\][^/\\]*\.(yaml|mrs|txt)", path.removeprefix(prefix)),
                )
                paths.append(path.lower())
    if client == "boxproxy":
        for name in ("直连名单", "代理名单"):
            check(file, name, cfg["rule-providers"].get(name, {}).get("type") == "inline")
    return paths


def check_stun_rules(file, rules, expected):
    """精确匹配规则前缀，同时检查后面没有残留的协议、通配域名或全协议端口拦截。"""
    check(file, "STUN 主机和 UDP 端口优先级", rules[: len(expected)] == expected)
    # 广告清单中含 stunning 等普通域名，只匹配独立标签或协议名。
    extra = re.compile(
        rf"(?<![a-z0-9])(?:stuns?\d*|webrtc)(?![a-z0-9])|(?:DST|DEST)-PORT,\s*(?:{'|'.join(STUN_PORTS)})\b", re.I
    )
    rest = rules[len(expected) :]
    check(
        file,
        "额外的 STUN 拦截",
        not any(
            extra.search(rule)
            for rule in rest
            if rule.rsplit(",", 1)[-1].strip().upper().startswith(("REJECT", "🛑 WEBRTC"))
        ),
    )
    return rest


def check_yaml_stun(file, cfg, groups):
    group = groups.get(WEBRTC, {})
    choices = WEBRTC_CHOICES
    if file == BOXPROXY:
        choices = ["⛔ 拒绝连接", "🚀 总模式", "🎯 本地直连", "REJECT-DROP", "PASS"]
        kinds = {p["name"]: p["type"] for p in cfg["proxies"]}
        check(
            file, "WebRTC 拒绝和直连出口", kinds.get("⛔ 拒绝连接") == "reject" and kinds.get("🎯 本地直连") == "direct"
        )
    check(
        file,
        "WebRTC 手选组及默认拒绝",
        group.get("type") == "select"
        and group.get("proxies") == choices
        and group.get("default-selected", choices[0]) == choices[0],
    )
    check(file, "移除 STUN 和 WebRTC 域名拦截集合", {"STUN_域", "WebRTC_域"}.isdisjoint(cfg["rule-providers"]))
    return check_stun_rules(
        file,
        cfg["rules"],
        [
            STUN_RULE,
            f"AND,((NETWORK,UDP),(DST-PORT,{'/'.join(STUN_PORTS)})),{WEBRTC}",
        ],
    )


def check_boxproxy_japan(file, cfg):
    group = next((g for g in cfg["proxy-groups"] if g.get("name") == "🗾 日本网站"), None)
    check(
        file,
        "日本网站默认出口",
        group
        and group.get("type") == "select"
        and group.get("default-selected") == "🇯🇵 日本节点"
        and "🇯🇵 日本节点" in group["proxies"],
    )

    providers = cfg["rule-providers"]
    local = providers["日本网站_域"]
    domains = set(local["payload"])
    required = {
        "+.dmm.com",
        "+.dmm.co.jp",
        "+.fanza.jp",
        "+.fc2.com",
        "+.fc2blog.net",
        "+.fc2web.com",
        "+.dlsite.com",
        "+.ci-en.net",
    }
    forbidden = {"+.jp", "+.co.jp", "+.akamaized.net", "+.cloudfront.net"}
    check(
        file,
        "日本网站核心域名",
        local.get("type") == "inline"
        and local.get("behavior") == "domain"
        and required <= domains
        and domains.isdisjoint(forbidden),
    )
    media = providers["日本流媒体"]
    check(
        file,
        "日本流媒体规则源",
        media.get("type") == "http"
        and media.get("behavior") == "classical"
        and media.get("format") == "text"
        and media["url"].endswith("/Clash/non_ip/stream_jp.txt"),
    )

    prefixes = [
        "RULE-SET,直连名单,",
        "RULE-SET,No-ads-all_IP,",
        "RULE-SET,日本网站_域,🗾 日本网站",
        "RULE-SET,日本流媒体,🗾 日本网站",
        "RULE-SET,CN_域,",
    ]
    order = [next((i for i, rule in enumerate(cfg["rules"]) if rule.startswith(prefix)), -1) for prefix in prefixes]
    check(file, "日本网站分流顺序", -1 not in order and order == sorted(order))


def wifi_domain(name):
    """四个精确探测主机和两个微软探测域的根域与子域。"""
    return name in WIFI_HOSTS or any(name == zone or name.endswith("." + zone) for zone in WIFI_ZONES)


def check_yaml_wifi(file, policy):
    # 保留 gstatic 等父域的境外解析，探测例外必须排在通配规则和境外清单之前。
    rows = [(name, servers) for names, servers in policy.items() for name in names.split(",")]
    probes = [(i, name, servers) for i, (name, servers) in enumerate(rows) if wifi_domain(name)]
    first_foreign = next(
        i
        for i, (name, _) in enumerate(rows)
        if name == "rule-set:境外DNS"
        or (name.startswith(("+.", "*.")) and any(h.endswith(name[1:]) for h in WIFI_HOSTS))
    )
    check(
        file,
        "Wi-Fi 认证直连 DoH 和优先级",
        sorted(name for _, name, _ in probes) == sorted(YAML_WIFI)
        and all(i < first_foreign and servers == DOH for i, _, servers in probes),
    )


def check_yaml_dns(file, dns):
    check(file, "DNS IPv4", dns.get("enable") is True and dns.get("ipv6") is False)
    check(file, "Fake IP", dns.get("enhanced-mode") == "fake-ip" and dns.get("fake-ip-range") == "198.18.0.1/16")
    check(file, "引导 DNS", dns.get("default-nameserver") == BOOTSTRAP)
    check(file, "默认 DoH", dns["nameserver"] == DOH)
    check(
        file,
        "节点独立直连解析",
        dns.get("proxy-server-nameserver") == DOH and not dns.get("proxy-server-nameserver-policy"),
    )
    if file == BOXPROXY or "direct-nameserver" in dns:
        check(
            file, "直连 DoH", dns.get("direct-nameserver") == DOH and dns.get("direct-nameserver-follow-policy") is True
        )
    check(file, "备用 DNS", "fallback" not in dns)
    exceptions = [
        name for names, server in dns["nameserver-policy"].items() if server == "system" for name in names.split(",")
    ]
    check(file, "系统解析例外", sorted(exceptions) == sorted(LAN))
    policy = dns["nameserver-policy"]
    check(
        file,
        "运营商登录、银行和订阅使用默认 DoH",
        policy.get(",".join(LOGIN)) == DOH and policy.get(LOON_ENET_SUB) == DOH,
    )
    check(file, "规则下载主机引导解析", policy.get("raw.githubusercontent.com") == DOH)
    group = BOX_DNS if file == BOXPROXY else "⚡ DNS"
    foreign = [
        f"{LOON_FOREIGN_DNS[0]}#{group}",
        f"{LOON_FOREIGN_DNS[1]}#{group}",
        f"{dns_outputs.CLOUDFLARE}#{group}&h3=true",
    ]
    check(file, "境外三路代理 DNS", policy.get("rule-set:境外DNS") == foreign)
    check_yaml_wifi(file, policy)
    protected = {domain for entry, servers in policy.items() if servers == foreign for domain in entry.split(",")}
    check(
        file,
        "内置境外域名",
        {"+.chatgpt.com", "+.claude.ai", "+.google.com", "+.gstatic.com", "+.github.com", "+.x.com"} <= protected,
    )
    if file == BOXPROXY:
        check(file, "广告域名 DNS 拦截", policy.get("RULE-SET:No-ads-all_域") == ["rcode://success"])
        for name in BOX_EHENTAI:
            check(file, f"{name} 境外解析", policy.get(f"rule-set:{name}") == foreign)
        for name in ("CN_域", "GoogleFCM_域"):
            check(file, f"{name} 默认解析", policy.get(f"RULE-SET:{name}") == DOH)
        check_order(
            file,
            list(policy),
            [
                "RULE-SET:No-ads-all_域",
                *(f"rule-set:{name}" for name in BOX_EHENTAI),
                "rule-set:境外DNS",
                "RULE-SET:CN_域",
                "RULE-SET:GoogleFCM_域",
            ],
            "广告、境外和国内解析优先级",
        )
        check(
            file,
            "国内与 FCM 真实 IP",
            {"rule-set:CN_域", "rule-set:GoogleFCM_域", "rule-set:Fake-IP-Filter"} <= set(dns["fake-ip-filter"]),
        )
    check(
        file,
        "不在 DNS 层拦截 STUN",
        not any(
            re.search("stun|webrtc", key, re.I)
            and any(server.startswith("rcode://") for server in ([servers] if isinstance(servers, str) else servers))
            for key, servers in policy.items()
        ),
    )
    filters = [item for item in dns["fake-ip-filter"] if not item.startswith("rule-set:")]
    check(
        file,
        "Fake IP 例外",
        sorted(filters) == sorted(REAL_IP) and dns.get("fake-ip-filter-mode", "blacklist") == "blacklist",
    )


def check_regions(file, patterns):
    samples = {
        "🇭🇰 香港": (["Hong Kong", "香港", "HK-01"], ["Thailand"]),
        "🇨🇳 台湾": (["台湾", "Taiwan", "TW-01"], ["Thailand"]),
        "🇲🇴 澳门": (["澳门", "Macau", "MO-01"], ["Moscow"]),
        "🇯🇵 日本": (["东京", "Japan", "JP-01"], ["Seoul"]),
        "🇰🇷 韩国": (["韩国", "Korea", "KR-01"], ["Japan"]),
        "🇪🇺 欧洲": (["德国", "Germany", "UK-01"], ["Mexico"]),
        "🇸🇬 东南亚": (["马来西亚", "Indonesia", "MY-01"], ["Singapore"]),
        "🇸🇬 新加坡": (["SG-01", "新加坡", "Singapore", "🇸🇬"], ["US-01", "Moscow"]),
        "🇺🇸 北美": (["US-01", "加拿大", "美国", "MX"], ["Australia 01", "南美-巴西", "Russia"]),
        "🌐 其他地区": (["Australia 01", "澳大利亚", "新西兰", "巴西"], ["Singapore", "印度尼西亚", "SG-01"]),
    }
    for group, (yes, no) in samples.items():
        pattern = re.compile(patterns[group])
        check(file, f"{group} 地区匹配", all(map(pattern.search, yes)) and not any(map(pattern.search, no)))


def check_order(file, rules, expected, field):
    # 比较每条规则第一次出现的位置。
    first = {}
    for index, rule in enumerate(rules):
        first.setdefault(rule, index)
    positions = [first.get(rule, -1) for rule in expected]
    check(file, field, -1 not in positions and positions == sorted(positions))


def local_routes():
    """读取 Loon 的本地域名、关键词和 IP 规则。BoxProxy 单独校验 STUN 和 DNS。"""
    source = (ROOT / "loon/loon.conf").read_text(encoding="utf-8")
    return [
        rule
        for rule in parse_sections(source)["Rule"]
        if rule.startswith(("DOMAIN,", "DOMAIN-SUFFIX,", "DOMAIN-KEYWORD,", "IP-CIDR,"))
    ]


def check_unique_routes(file, rules):
    # 多次出现相同的本地匹配条件时，前面的错误策略不能被后面的正确策略掩盖。
    required = {tuple(rule.split(",")[:2]): rule for rule in local_routes()}
    for rule in rules:
        target = required.get(tuple(rule.split(",")[:2]))
        if target:
            check(file, "同一本地条件不得指向不同策略", target == rule)


def check_group_order(file, groups):
    source = (ROOT / "loon/loon.conf").read_text(encoding="utf-8")
    reference = entries(parse_sections(source)["Proxy Group"])
    check(file, "共用组名称与顺序", [name for name in groups if name in reference] == list(reference))
    check(file, "末尾选线组", list(groups)[-3:] == ["⚡ DNS", AUTO, FINAL])


def doq_rules(group):
    return [
        f"AND,((NETWORK,UDP),(DST-PORT,853),(DOMAIN,unfiltered.adguard-dns.com)),{group}",
        f"AND,((NETWORK,UDP),(DST-PORT,853),(IP-CIDR,94.140.14.140/31,no-resolve)),{group}",
        "DST-PORT,853,REJECT",
    ]


def check_boxproxy_routes(file, cfg, groups, rules):
    # 复用原有组和 TUN，避免 include-all 把内部 DNS 当作可选节点。
    check(file, "DNS 出站不进入节点列表", all(p.get("type") != "dns" for p in cfg["proxies"]))
    check(file, "TUN DNS 接管", cfg["tun"].get("dns-hijack") == ["any:53", "tcp://any:53"])
    check(file, "境外 DNS 清单下载出口", cfg["rule-providers"]["境外DNS"].get("proxy") == "📦 规则订阅")
    for name, first in (
        (BOX_DNS, "🚀 总模式"),
        ("🚀 总模式", "👆 手动选择"),
        ("📦 规则订阅", "🎯 本地直连"),
        ("🐟 漏网之鱼", "🚀 总模式"),
    ):
        group = groups.get(name, {})
        choices = group.get("proxies", [])
        check(
            file,
            f"{name} 默认出口",
            group.get("type") == "select" and choices and group.get("default-selected", choices[0]) == first,
        )

    check(file, "未匹配流量", rules[-1] == "MATCH,🐟 漏网之鱼")
    template = [rule for rule in local_routes() if rule != STUN_RULE]
    last_login = f"DOMAIN-SUFFIX,{LOGIN[-1].removeprefix('*.')},DIRECT"
    check("loon/loon.conf", "银行直连规则", last_login in template)
    end = template.index(last_login) + 1
    guards = [
        "RULE-SET,FanZha,REJECT-DROP",
        "DST-PORT,53,REJECT",
        *doq_rules(BOX_DNS),
        *(rule.replace("⚡ DNS", BOX_DNS) for rule in template[:end]),
    ]
    check(file, "WebRTC 之后的 DNS、HTTPDNS 和登录规则", rules[: len(guards)] == guards)

    remote, core = (cfg["rule-providers"][name] for name in BOX_EHENTAI)
    check(
        file,
        "E-hentai 远程域名集",
        remote.get("behavior") == "domain" and remote.get("url", "").endswith("/geosite/ehentai.mrs"),
    )
    check(
        file,
        "E-hentai 核心域名",
        core.get("type") == "inline"
        and core.get("behavior") == "domain"
        and set(core.get("payload", [])) == {"+.e-hentai.org", "+.exhentai.org", "+.ehgt.org", "+.hath.network"},
    )
    ehentai = [f"RULE-SET,{name},📚 E-hentai" for name in BOX_EHENTAI]
    check(file, "E-hentai 分流目标", [r for r in rules if r.startswith("RULE-SET,E-hentai_")] == ehentai)
    check_order(
        file,
        rules,
        [
            "RULE-SET,CN_IP,🎯 本地直连,no-resolve",
            *ehentai,
            "RULE-SET,AI_IP,🤖 AI,no-resolve",
            "RULE-SET,Twitter_域,🐦 Twitter(X)",
            "RULE-SET,Twitter_IP,🐦 Twitter(X),no-resolve",
        ],
        "E-hentai 与应用 IP 分流顺序",
    )


def check_yaml_alignment(file, cfg):
    box = file == BOXPROXY
    groups = {group["name"]: group for group in cfg["proxy-groups"]}
    check(file, "策略组唯一", len(groups) == len(cfg["proxy-groups"]))
    targets = groups.keys() | {p["name"] for p in cfg["proxies"]} | {"DIRECT", "REJECT", "PASS", "REJECT-DROP"}
    for group in groups.values():
        check(file, "策略组成员", set(group.get("proxies", [])) <= targets)
        if group.get("include-all") or group.get("use"):
            check(file, "空节点组不得直连", group.get("empty-fallback") == "REJECT")
            excluded = group.get("exclude-type", "").split("|")
            required = {"Direct", "Reject"} if box else {"Direct", "Reject", "Dns"}
            check(file, "排除内部出口", required <= set(excluded))
    visited = set()

    def visit(name, stack):
        if name not in groups or name in visited:
            return
        check(file, "策略组不得循环引用", name not in stack)
        for member in groups[name].get("proxies", []):
            visit(member, stack | {name})
        visited.add(name)

    for name in groups:
        visit(name, set())
    dns = cfg["dns"]
    for key in [*dns["nameserver-policy"], *dns["fake-ip-filter"]]:
        kind, _, names = key.partition(":")
        if kind.lower() == "rule-set":
            check(file, "DNS 规则集引用", set(names.split(",")) <= cfg["rule-providers"].keys())
    foreign = cfg["rule-providers"]["境外DNS"]
    check(
        file,
        "境外域名集来源",
        foreign.get("url") == "https://raw.githubusercontent.com/artoriaschan/proxy/master/" + dns_outputs.RULES
        and foreign.get("type") == "http"
        and foreign.get("format") == "yaml"
        and foreign.get("behavior") == "domain"
        and foreign.get("interval") == 86400,
    )
    hosts = cfg["hosts"]
    check(
        file,
        "加密 DNS 初始解析",
        hosts.get("dns.google") == ["8.8.8.8", "8.8.4.4"]
        and hosts.get("unfiltered.adguard-dns.com") == ["94.140.14.140", "94.140.14.141"]
        and hosts.get("cloudflare-dns.com") == ["1.1.1.1", "1.0.0.1"]
        and hosts.get("dns.alidns.com") == ["223.5.5.5", "223.6.6.6"],
    )
    rules = cfg["rules"]
    for rule in rules:
        parts = rule.removesuffix(",no-resolve").split(",")
        check(file, "分流目标", parts[-1] in targets)
        if parts[0] == "RULE-SET":
            check(file, "分流集合引用", parts[1] in cfg["rule-providers"])
    after_stun = check_yaml_stun(file, cfg, groups)
    if box:
        check_boxproxy_routes(file, cfg, groups, after_stun)
        return

    check_group_order(file, groups)
    for name, first in DEFAULTS.items():
        group = groups[name]
        check(
            file,
            f"{name} 默认出口",
            group["type"] == "select" and group.get("default-selected", group["proxies"][0]) == first,
        )
    auto = groups[AUTO]
    check(
        file,
        "兜底测速应包含全部节点",
        auto["type"] == "url-test"
        and auto.get("tolerance") == 0
        and "filter" not in auto
        and auto.get("use") == ["代理订阅"],
    )
    check_regions(file, {name: group.get("filter") for name, group in groups.items()})
    check(file, "内置 DNS 出站", {"name": "内部DNS", "type": "dns"} in cfg["proxies"])
    check(
        file,
        "Snell 手选",
        "🐚 Snell" in groups["全局代理"]["proxies"] and "Snell" not in groups["🐚 Snell"]["exclude-type"],
    )
    guards = [
        "AND,((NETWORK,UDP),(DST-PORT,53)),内部DNS",
        "AND,((NETWORK,TCP),(DST-PORT,53)),REJECT",
        *doq_rules("⚡ DNS"),
    ]
    check(file, "53/853 接管和例外顺序", after_stun[: len(guards)] == guards)
    expected = local_routes() + [
        "GEOSITE,category-ai-!cn,🤖 AI",
        "RULE-SET,apple,Apple",
        "GEOSITE,google,Google",
        "GEOSITE,twitter,X",
        "RULE-SET,proxy,全局代理",
        "RULE-SET,direct,DIRECT",
    ]
    check_order(file, rules, expected, "Loon 本地规则、应用、公共代理和直连顺序")
    check_unique_routes(file, rules)
    check(
        file,
        "未命中及 UDP 兜底",
        rules[-3:]
        == [
            f"NETWORK,UDP,{FINAL}",
            "NETWORK,UDP,REJECT",
            f"MATCH,{FINAL}",
        ]
        and sum(rule.startswith("MATCH,") for rule in rules) == 1,
    )


def check_yaml(file, placeholder):
    text = (ROOT / file).read_text(encoding="utf-8")
    # safe_load 会展开别名。先检查 YAML 事件中的原始锚点名称。
    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        if getattr(event, "anchor", None):
            check(file, "锚点首字母", re.match("[A-Z]", event.anchor))
    cfg = yaml.safe_load(text)
    if file == BOXPROXY:
        check_boxproxy_japan(file, cfg)
        # 只在内存中恢复模板，继续检查占位符、缓存路径和测速参数。
        check(file, "节点订阅应保持注释", "proxy-providers" not in cfg)
        template = re.search(r"^# proxy-providers:\n(?:#   .*\n)+", text, re.MULTILINE)
        check(file, "节点订阅模板", template)
        uncommented = re.sub(r"^# ", "", template.group(), flags=re.MULTILINE)
        cfg["proxy-providers"] = yaml.safe_load(uncommented)["proxy-providers"]

    expected = {
        "mode": "rule",
        "allow-lan": False,
        "ipv6": False,
        "log-level": "warning",
        "unified-delay": True,
        "tcp-concurrent": True,
    }
    for key, value in expected.items():
        check(file, key, type(cfg.get(key)) is type(value) and cfg[key] == value)
    for key in ("store-selected", "store-fake-ip"):
        check(file, key, cfg["profile"].get(key) is True)

    providers = list(cfg["proxy-providers"].values())
    check(file, "订阅占位符", [p.get("url") for p in providers] == [placeholder])
    provider = providers[0]
    check(file, "订阅更新周期", provider.get("interval") == 86_400)
    check(file, "订阅健康检查", provider["health-check"].get("enable") is True)
    tests = [g for g in cfg["proxy-groups"] if g.get("type") in ("url-test", "fallback", "load-balance")]
    for test in [provider["health-check"], *tests]:
        for key, value in HEALTH.items():
            check(file, f"测速 {key}", type(test.get(key)) is type(value) and test[key] == value)
    check_yaml_dns(file, cfg["dns"])
    check_yaml_alignment(file, cfg)
    return check_providers(file, cfg)


def parse_sections(template: str) -> dict[str, list[str]]:
    """按顺序合并同名小节，保留重复键和无等号的规则行。"""
    result: dict[str, list[str]] = {}
    current = None
    for line in template.splitlines():
        line = line.strip()
        if line.startswith("["):
            current = result.setdefault(line[1:-1], []) if line.endswith("]") else None
        elif current is not None and line and not line.startswith(("#", ";", "//")):
            current.append(line)
    return result


def entries(lines):
    """保留重复键。Quantumult X 每个例外使用一条 server 指令。"""
    result = {}
    for line in lines:
        key, _, value = line.partition("=")
        result.setdefault(key.strip(), []).append(value.strip())
    return result


def csv(settings, key):
    return [item.strip() for value in settings.get(key, []) for item in value.split(",")]


def check_discovery_bypass(file, general, key, conflicts):
    """Loon 和 Quantumult X 只让 SSDP 组播和 IPv4 有限广播绕过隧道。"""
    check(
        file,
        "局域网发现的隧道例外",
        len(general.get(key, [])) == 1
        and sorted(csv(general, key)) == ["239.255.255.250/32", "255.255.255.255/32"]
        and not conflicts.intersection(general),
    )


def check_generated_dns(file, text):
    keys = dns_outputs.host_keys((ROOT / LOON_PLUGIN).read_text(encoding="utf-8"))
    try:
        expected = dns_outputs.inline_config(file, text, keys)
    except ValueError:
        sys.exit(f"{file} 境外 DNS 生成区格式异常")
    check(file, "境外域名应与 Loon 同步", expected == text)
    return len(keys)


def check_ini_groups(file, lines):
    qx = file == dns_outputs.QUANTUMULT
    groups, patterns = {}, {}
    options = {}
    for line in lines:
        left, right = (part.strip() for part in line.split("=", 1))
        first, *items = (part.strip() for part in right.split(","))
        name, kind = (first, left) if qx else (left, first)
        check(file, "策略组唯一", name not in groups)
        groups[name] = [item for item in items if "=" not in item]
        options[name] = [item for item in items if "=" in item and not item.startswith("img-url=")]
        expected = "static" if qx else "select"
        if name == AUTO:
            expected = "url-latency-benchmark" if qx else "url-test"
        check(file, "策略组类型", kind == expected)
        for item in options[name]:
            if item.startswith("server-tag-regex=" if qx else "policy-regex-filter="):
                patterns[name] = item.split("=", 1)[1]
    check_regions(file, patterns)
    check(file, "测速与手选所有节点", patterns.get(AUTO) == patterns.get("全部节点") == ".*")
    params = (
        ["check-interval=1800", "alive-checking=true", "tolerance=0", "server-tag-regex=.*"]
        if qx
        else [f"url={CHECK_URL}", "interval=1800", "timeout=3", "tolerance=0", "policy-regex-filter=.*"]
    )
    check(file, "自动测速参数", sorted(options[AUTO]) == sorted(params))
    check(file, "WebRTC 手选组及默认拒绝", groups.get(WEBRTC) == WEBRTC_CHOICES and not options[WEBRTC])
    loon = parse_sections((ROOT / "loon/loon.conf").read_text(encoding="utf-8"))
    reference = entries(loon["Proxy Group"])
    filters = entries(loon["Remote Filter"])
    check_group_order(file, groups)
    check(file, "全部节点手选", set(groups) == reference.keys() | {"全部节点"})
    for name in reference:
        if name == AUTO:
            continue
        choices = [item for item in csv(reference, name)[1:] if "=" not in item]
        if choices[0] in filters:
            check(file, "地区筛选", name in patterns and not groups[name])
        else:
            check(file, "手选组成员及默认值", groups[name] == choices)
    return set(groups) | {"DIRECT", "REJECT"}


def check_ini_routes(file, sections, targets):
    qx = file == dns_outputs.QUANTUMULT
    rules = sections["filter_local" if qx else "Rule"]
    if qx:
        normalized = []
        for rule in rules:
            kind, *parts = (item.strip() for item in rule.split(","))
            kind = kind.upper().replace("HOST", "DOMAIN")
            normalized.append(",".join([kind, *parts] + (["no-resolve"] if kind == "IP-CIDR" else [])))
        rules = normalized
        check_stun_rules(file, rules, [STUN_RULE])
    check_order(file, rules, local_routes(), "与 Loon 本地规则的对应关系")
    check_unique_routes(file, rules)
    check(file, "TikTok 应用分流", "USER-AGENT,TikTok*,TikTok" in rules)
    check(file, "本地兜底顺序", rules[-1] == f"FINAL,{FINAL}" and sum(r.startswith("FINAL,") for r in rules) == 1)
    for rule in rules:
        target = rule.removesuffix(",no-resolve").rsplit(",", 1)[-1]
        check(file, "本地分流策略", target in targets or target == "Reject")
    if qx:
        remote = []
        for line in sections["filter_remote"]:
            url, *options = line.split(",")
            fields = entries(options)
            check(file, "远程规则启用", fields.get("enabled") == ["true"])
            remote.append((Path(url).name, fields["force-policy"][0]))
    else:
        remote = [
            (Path(url).name, target)
            for _, url, target in (line.split(",") for line in rules if line.startswith(("RULE-SET,", "DOMAIN-SET,")))
        ]
    check(file, "远程规则策略", all(target in targets for _, target in remote))
    check_order(
        file,
        remote,
        [
            ("Privacy.list", "REJECT"),
            ("AI.list", "🤖 AI"),
            ("Apple.list", "Apple"),
            ("Twitter.list", "X"),
            ("TikTok.list", "TikTok"),
            ("Google.list", "Google"),
            ("GitHub.list", "GitHub"),
            ("Twitch.list", "Twitch"),
            ("DMM.list", "🇯🇵 日本"),
            ("BiliBiliIntl.list", "📺 港台番剧"),
            ("StreamingSE.list", "哔哩哔哩"),
            ("Proxy.list", "全局代理"),
            ("WeChat.list", "DIRECT"),
            ("direct.txt", "DIRECT"),
            ("ChinaIPs_No_IPv6.list" if qx else "ChinaIPs.list", "DIRECT"),
        ],
        "远程规则优先级",
    )


def check_quantumult(file, text):
    count = check_generated_dns(file, text)
    sections = parse_sections(text)
    general = entries(sections["general"])
    dns = entries(sections["dns"])
    check(
        file,
        "节点测速",
        general.get("server_check_url") == [CHECK_URL] and general.get("server_check_timeout") == ["3000"],
    )
    check(file, "DNS 开关", dns.get("no-system") == [""] and dns.get("no-ipv6") == [""])
    check(
        file,
        "DoH",
        len(dns["doh-server"]) == count + 1 + len(INI_WIFI)
        and [item.strip() for item in dns["doh-server"][0].split(",")] == DOH
        and "doq-server" not in dns,
    )
    check(
        file,
        "Wi-Fi 认证直连 DoH 应先于境外映射",
        sorted(dns["doh-server"][1 : 1 + len(INI_WIFI)]) == sorted(f"/{host}/" + ", ".join(DOH) for host in INI_WIFI),
    )
    check(file, "占位 IP 例外", sorted(csv(general, "dns_exclusion_list")) == sorted(INI_REAL_IP))
    check(file, "系统解析例外", sorted(dns["server"]) == sorted(f"/{host}/system" for host in INI_LAN))
    check_discovery_bypass(file, general, "excluded_routes", {"included_routes", "reflected_routes"})
    check(
        file,
        "UDP 兜底和白名单",
        general.get("fallback_udp_policy") == ["reject"] and "udp_whitelist" not in general,
    )
    check(file, "UDP 丢弃列表只保留 853", general.get("udp_drop_list") == ["853"])
    check(file, "节点留空", not sections["server_local"] and not sections["server_remote"])
    tiktok = [s for s in sections["rewrite_remote"] if "/TikTok-" in s and "enabled=true" in s]
    check(file, "只启用美国 TikTok 重写", len(tiktok) == 1 and "/TikTok-US.conf" in tiktok[0])
    check_ini_routes(file, sections, check_ini_groups(file, sections["policy"]))


def check_loon_groups(file, sections):
    groups = entries(sections["Proxy Group"])
    filters = entries(sections["Remote Filter"])
    choices = {name: [item for item in csv(groups, name) if "=" not in item] for name in groups}
    obsolete = {"PROXY", "🚀 全球加速", "Twitter", "♻️ 自动选择"}
    check(file, "策略组名称", obsolete.isdisjoint(groups) and all(len(values) == 1 for values in groups.values()))
    targets = groups.keys() | filters.keys() | {"DIRECT", "REJECT"}
    for items in choices.values():
        members = items[1:]
        check(file, "策略组选项有效且无重复", members and len(set(members)) == len(members) and set(members) <= targets)
    for name, default in DEFAULTS.items():
        check(file, f"{name} 默认出口", choices.get(name, [])[:2] == ["select", default])

    auto = "♻️ 自动测速"
    final = "🕹️ 终极清单"
    check(file, "末尾策略组顺序", list(groups)[-3:] == ["⚡ DNS", auto, final])
    check(file, "WebRTC 手选组及默认拒绝", choices.get(WEBRTC) == ["select", *WEBRTC_CHOICES])
    check(file, "DNS 默认自动测速并支持手选", choices["⚡ DNS"] == ["select", auto, "全部节点"])
    params = [item for item in csv(groups, auto) if item.startswith(("url=", "interval=", "tolerance="))]
    check(
        file,
        "自动测速节点与参数",
        choices[auto] == ["url-test", "全部节点"]
        and sorted(params) == ["interval=1800", "tolerance=0", f"url={CHECK_URL}"],
    )
    check(file, "终极清单默认自动测速", choices[final] == ["select", auto, "全局代理"])
    check(file, "X 默认使用全局代理", choices.get("X", [])[:2] == ["select", "全局代理"])

    regions = [
        "🇸🇬 新加坡",
        "🇭🇰 香港",
        "🇨🇳 台湾",
        "🇲🇴 澳门",
        "🇺🇸 北美",
        "🇯🇵 日本",
        "🇰🇷 韩国",
        "🇪🇺 欧洲",
        "🇸🇬 东南亚",
        "🌐 其他地区",
    ]
    check(
        file,
        "全局代理地区和节点入口",
        "全部节点" in filters and sorted(choices["全局代理"][1:]) == sorted(regions + [auto, "全部节点"]),
    )
    for name in regions:
        target = name.partition(" ")[2] + "节点"
        check(file, f"{name} 节点筛选", choices.get(name) == ["select", target] and target in filters)

    pattern = re.search(r'FilterKey="([^"]+)"', filters["其他地区节点"][0])
    check(file, "其他地区筛选表达式", pattern)
    other = re.compile(pattern.group(1))
    included = ["印度", "孟加拉国", "澳洲", "新西兰", "阿根廷", "巴西", "IN", "BD", "AU", "NZ", "AR", "BR"]
    excluded = ["印度尼西亚", "印度尼西亞", "Singapore", "Austria", "Barcelona"]
    check(file, "其他地区筛选范围", all(map(other.search, included)) and not any(map(other.search, excluded)))


def check_loon_rules(file, sections):
    rules = sections["Rule"]
    ip_rules = [line for line in rules if re.match(r"(IP-CIDR6?|IP-ASN|GEOIP),", line, re.IGNORECASE)]
    check(file, "本地 IP 规则按已有地址匹配", all(line.endswith(",no-resolve") for line in ip_rules))
    login_rules = {
        f"DOMAIN-SUFFIX,{host[2:]},DIRECT" if host.startswith("*.") else f"DOMAIN,{host},DIRECT" for host in LOGIN
    }
    check(file, "登录域名直连", login_rules.issubset(rules))
    check(file, "Apple 网段归属", "IP-CIDR,17.0.0.0/8,Apple,no-resolve" in rules)
    remote = sections["Remote Rule"]
    check(file, "X 分流", any(line.endswith("/Twitter.list,policy=X,tag=X,enabled=true") for line in remote))
    check(
        file,
        "全局代理分流",
        "DOMAIN-SUFFIX,ddgksf2013.top,全局代理" in rules
        and any("/Proxy.list,policy=全局代理," in line for line in remote),
    )
    direct = [line for line in remote if re.search(r",\s*policy=DIRECT,", line, re.IGNORECASE)]
    domestic = "https://raw.githubusercontent.com/Loyalsoldier/surge-rules/release/ruleset/direct.txt"
    names = sorted(Path(line.partition(",")[0]).name for line in direct)
    check(
        file,
        "远程直连清单",
        names == ["ChinaIPs_No_IPv6.list", "WeChat.list", "direct.txt"]
        and any(line.startswith(f"{domestic},policy=DIRECT,") for line in direct)
        and all("enabled=true" in line for line in direct),
    )
    check(
        file,
        "未匹配流量走终极清单",
        [line for line in rules if line.upper().startswith("FINAL,")] == ["FINAL,🕹️ 终极清单"],
    )


def check_loon_plugins(file, lines):
    plugins = [[part.strip() for part in line.split(",")] for line in lines]
    check(file, "境外 DNS 插件", plugins and plugins[0][:-2] == [LOON_PLUGIN_URL, "tag=境外 DNS"])
    expected = [
        "DNS",
        "BlockHTTPDNS",
        "SafeRedirect",
        "bilibili",
        "youtube",
        "zhihu",
        "spotify",
        "TikTok-US",
        "TikTok-TW",
        "TikTok-JP",
        "TikTok-KR",
    ]
    names = [Path(url).name for url, *_ in plugins]
    check(file, "预置插件清单", sorted(names) == sorted(f"{name}.plugin" for name in expected))
    for url, *options in plugins:
        flags = [opt for opt in options if re.match(r"(?:pin|enabled)\s*=", opt, re.IGNORECASE)]
        check(file, "所有插件启用并允许更新", flags == ["pin=false", "enabled=true"])
        if Path(url).name.startswith("TikTok-"):
            policies = [opt for opt in options if re.match(r"policy\s*=", opt, re.IGNORECASE)]
            check(file, "TikTok 插件策略", policies == ["policy=TikTok"])


def loon_dns_sources(sections):
    """只从模板的远程规则选取公开地址，排除拦截、直连和国内哔哩哔哩。"""
    urls = []
    for line in sections["Remote Rule"]:
        url, *options = (part.strip() for part in line.split(","))
        fields = entries(options)
        if fields.get("enabled") != ["true"]:
            continue
        check("loon/loon.conf", "境外规则策略", len(fields.get("policy", [])) == 1)
        if fields["policy"][0] in ("REJECT", "DIRECT", "哔哩哔哩"):
            continue
        check(
            "loon/loon.conf",
            "境外规则公开地址",
            re.fullmatch(r"https://raw\.githubusercontent\.com/(?:[\w.-]+/){3,}[\w.-]+\.list", url, re.ASCII)
            and "/../" not in url,
        )
        urls.append(url)
    check("loon/loon.conf", "19 份境外规则", len(urls) == len({Path(url).name for url in urls}) == 19)
    return urls


def valid_domain(domain):
    labels = domain.split(".")
    return (
        len(domain) <= 253
        and len(labels) >= 2
        and not labels[-1].isdigit()
        and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part) for part in labels)
    )


def dns_plugin_header(urls):
    return [*LOON_DNS_HEADER, *(f"# {url}" for url in urls), "", "[Host]"]


def loon_local_domains(sections):
    """分离本地代理域名和不能被插件覆盖的名称，包括解析服务自身。"""
    exact, suffixes = set(), set()
    protected = set(entries(sections["Host"]))
    for rule in sections["Rule"]:
        # WebRTC 只控制连接，仍允许 *.google.com 使用境外 DNS 解析。
        if rule == STUN_RULE:
            continue
        if not rule.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")):
            continue
        kind, name, policy, *_ = (part.strip() for part in rule.split(","))
        if policy in ("DIRECT", "REJECT", "⚡ DNS"):
            protected.add(name)
            if kind == "DOMAIN-SUFFIX":
                protected.add("*." + name)
        else:
            (suffixes if kind == "DOMAIN-SUFFIX" else exact).add(name)
    return exact, suffixes, protected


def check_loon_dns_plugin(sections, text):
    """只允许生成器的纯 Host 输出，保护本地解析、订阅和 DNS 上游。"""
    lines = text.splitlines()
    header = dns_plugin_header(loon_dns_sources(sections))
    check(LOON_PLUGIN, "来源与插件头", lines[: len(header)] == header)
    keys = set()
    for line in lines[len(header) :]:
        key, _, value = line.partition(" = ")
        domain = key.removeprefix("*.")
        check(LOON_PLUGIN, "域名和三路上游", value == LOON_SERVER and (valid_domain(domain) or key == "*.youtube"))
        check(LOON_PLUGIN, "映射唯一", key not in keys)
        keys.add(key)

    def covered(name):
        parts = name.split(".")
        return name in keys or any("*." + ".".join(parts[i:]) in keys for i in range(1, len(parts)))

    local, zones, protected = loon_local_domains(sections)
    check(LOON_PLUGIN, "本地代理域名", all(map(covered, local | zones)) and all(covered("*." + d) for d in zones))
    # 仅允许已配置直连 DoH 的精确探测主机与境外父域通配符共存。
    hosts = entries(sections["Host"])
    check(LOON_PLUGIN, "Wi-Fi 认证直连 DoH", all(hosts.get(name) == [LOON_DIRECT_SERVER] for name in INI_WIFI))
    check(LOON_PLUGIN, "Wi-Fi 认证不得生成境外映射", not any(map(wifi_domain, keys)))
    check(LOON_PLUGIN, "上游、直连和拦截域名不走代理解析", not any(map(covered, protected.difference(WIFI_HOSTS))))
    suffixes = tuple(name[1:] for name in protected if name.startswith("*."))
    check(LOON_PLUGIN, "保留本地后缀", not any(key.endswith(suffixes) for key in keys))
    check(
        LOON_PLUGIN, "境外域名覆盖", all(map(covered, ("api.x.com", "pbs.twimg.com", "github.com", "www.google.com")))
    )
    domestic = ("www.baidu.com", "www.taobao.com", "www.qq.com", "www.jd.com", "render.amap.com")
    check(LOON_PLUGIN, "国内解析", not any(map(covered, domestic)))
    check(LOON_PLUGIN, "映射规模", 5000 <= len(keys) <= 15000)
    return len(keys)


def check_loon_dns(file, sections, general):
    check(
        file,
        "默认仅并发查询阿里和 DNSPod DoH",
        general.get("doh-server") == [",".join(DOH)]
        and not {"dns-server", "doq-server", "doh3-server"}.intersection(general),
    )
    check(file, "UDP DNS 接管", general.get("hijack-dns") == ["*:53"])
    check(file, "真实 IP 例外", sorted(csv(general, "real-ip")) == sorted(INI_REAL_IP))

    expected = {
        "dns.alidns.com": ['"223.5.5.5,223.6.6.6",use-in-proxy=true'],
        "doh.pub": [f"server:{DOH[0]}"],
        "dns.google": ['"8.8.8.8,8.8.4.4",use-in-proxy=true'],
        "unfiltered.adguard-dns.com": ['"94.140.14.140,94.140.14.141",use-in-proxy=true'],
        "cloudflare-dns.com": ['"1.1.1.1,1.0.0.1",use-in-proxy=true'],
        **{key: ["server:system"] for key in INI_LAN},
        **{key: [LOON_DIRECT_SERVER] for key in INI_WIFI},
    }
    check(file, "加密 DNS 初始解析、局域网和 Wi-Fi 认证解析", entries(sections["Host"]) == expected)

    # 仅允许指定的 DoQ 端点使用 UDP 853，例外必须先于通用拒绝规则。
    udp = "(OR,((PROTOCOL,UDP),(PROTOCOL,STUN),(PROTOCOL,QUIC)))"
    rules = check_stun_rules(
        file, sections["Rule"], [STUN_RULE, *(f"AND,((DEST-PORT,{port}),{udp}),{WEBRTC}" for port in STUN_PORTS)]
    )
    doq = "AND,((DEST-PORT,853),(OR,((PROTOCOL,UDP),(PROTOCOL,QUIC))),"
    guards = [
        "AND,((PROTOCOL,TCP),(DEST-PORT,53)),REJECT",
        doq + "(DOMAIN,unfiltered.adguard-dns.com)),⚡ DNS",
        doq + "(IP-CIDR,94.140.14.140/31,no-resolve)),⚡ DNS",
        "DEST-PORT,853,REJECT",
    ]
    check(file, "STUN、DNS 拦截和 DoQ 例外顺序", rules[: len(guards)] == guards)
    routes = [
        "DOMAIN,dns.alidns.com,DIRECT",
        "DOMAIN,doh.pub,DIRECT",
        "IP-CIDR,223.5.5.5/32,DIRECT,no-resolve",
        "IP-CIDR,223.6.6.6/32,DIRECT,no-resolve",
        "DOMAIN,dns.google,⚡ DNS",
        "DOMAIN,cloudflare-dns.com,⚡ DNS",
        "IP-CIDR,8.8.8.8/32,⚡ DNS,no-resolve",
        "IP-CIDR,8.8.4.4/32,⚡ DNS,no-resolve",
        "IP-CIDR,1.1.1.1/32,⚡ DNS,no-resolve",
        "IP-CIDR,1.0.0.1/32,⚡ DNS,no-resolve",
    ]
    end = len(guards) + len(routes)
    check(file, "加密 DNS 出口和优先级", sorted(rules[len(guards) : end]) == sorted(routes))

    # 订阅主机使用默认 DNS，仅允许一条精确直连规则。
    download = f"DOMAIN,{LOON_ENET_SUB},DIRECT"
    check(file, "ENET 订阅直连优先级", rules[end : end + 1] == [download])
    matches = []
    for line in rules:
        kind, _, rest = line.partition(",")
        kind = kind.strip().upper()
        target = rest.partition(",")[0].strip().lower()
        if (kind == "DOMAIN" and target == LOON_ENET_SUB) or (
            kind == "DOMAIN-SUFFIX" and (target == LOON_ENET_SUB or LOON_ENET_SUB.endswith("." + target))
        ):
            matches.append(line)
    check(file, "ENET 只直连订阅主机", matches == [download])


def check_loon(file, text):
    sections = parse_sections(text)
    general = entries(sections["General"])
    check(
        file, "IPv6 接管和 IPv4 出站", general.get("ip-mode") == ["v4-only"] and general.get("ipv6-vif") == ["always"]
    )
    check(
        file,
        "STUN 和 UDP",
        general.get("disable-stun") == ["false"]
        and "disable-udp-ports" not in general
        and general.get("udp-fallback-mode") == ["REJECT"],
    )
    check_discovery_bypass(file, general, "bypass-tun", {"include-tun", "skip-proxy"})
    check(file, "节点测速", general.get("proxy-test-url") == [CHECK_URL] and general.get("test-timeout") == ["3"])
    check_loon_dns(file, sections, general)
    check(file, "本地节点和订阅应留空", not sections.get("Proxy") and not sections.get("Remote Proxy"))
    check_loon_groups(file, sections)
    check_loon_plugins(file, sections["Plugin"])
    check_loon_rules(file, sections)
    plugin = (ROOT / LOON_PLUGIN).read_text(encoding="utf-8")
    check_loon_dns_plugin(sections, plugin)
    keys = dns_outputs.host_keys(plugin)
    check(
        dns_outputs.RULES,
        "域名应与 Loon 同步",
        (ROOT / dns_outputs.RULES).read_text(encoding="utf-8") == dns_outputs.mihomo_rules(keys),
    )


def check_shadowrocket(file, text):
    count = check_generated_dns(file, text)
    sections = parse_sections(text)
    general = entries(sections["General"])
    check(file, "IPv6", general.get("ipv6") == ["false"])
    check(
        file,
        "DoH",
        csv(general, "dns-server") == DOH
        and general.get("dns-direct-system") == ["false"]
        and general.get("dns-fallback-system") == ["false"],
    )
    hosts = entries(sections["Host"])
    check(file, "真实 IP 例外", sorted(csv(general, "always-real-ip")) == sorted(INI_REAL_IP))
    system = [key for key, values in hosts.items() if values == ["server:system"]]
    check(file, "系统解析例外", sorted(system) == sorted(INI_LAN))
    check(
        file,
        "Wi-Fi 认证直连 DoH 应先于境外映射",
        len(sections["Host"]) == count + len(INI_LAN) + len(INI_WIFI)
        and all(hosts.get(name) == ["server:" + ",".join(DOH)] for name in INI_WIFI)
        and set(list(hosts)[: len(INI_LAN) + len(INI_WIFI)]) == set(INI_LAN + INI_WIFI),
    )
    check(file, "UDP 回退", general.get("udp-policy-not-supported-behaviour") == ["REJECT"])
    check(
        file,
        "DNS 接管",
        set(csv(general, "hijack-dns")) == {f"{ip}:53" for ip in ("8.8.8.8", "8.8.4.4", "1.1.1.1", "1.0.0.1")},
    )
    after_stun = check_stun_rules(
        file,
        sections["Rule"],
        [
            STUN_RULE,
            *(f"AND,((PROTOCOL,UDP),(DST-PORT,{port})),{WEBRTC}" for port in STUN_PORTS),
        ],
    )
    check(file, "DNS 端口", after_stun[:2] == ["DST-PORT,53,REJECT", "DST-PORT,853,REJECT"])
    check(
        file,
        "京东脚本默认关闭",
        all("jd.com" not in line and "JD_extra_cookie" not in line for line in sections["Script"] + sections["MITM"]),
    )
    check_ini_routes(file, sections, check_ini_groups(file, sections["Proxy Group"]))
    suffixes = {}
    for rule in sections["Rule"]:
        if rule.startswith(("DOMAIN-SUFFIX,", "DOMAIN,")):
            kind, domain, action = rule.lower().split(",")
            labels = domain.split(".")
            check(
                file,
                "域名被前面的不同策略遮蔽",
                all(suffixes.get(".".join(labels[i:]), action) == action for i in range(len(labels))),
            )
            if kind == "domain-suffix":
                suffixes[domain] = action


def main():
    paths = check_yaml(BOXPROXY, "https://example.invalid/REPLACE_WITH_SUBSCRIPTION_URL")
    paths += check_yaml("clash/clash.yaml", "")
    check("两份 YAML", "缓存路径唯一性", len(paths) == len(set(paths)))
    for file, validator in (
        ("quantumultx/quantumult.conf", check_quantumult),
        ("loon/loon.conf", check_loon),
        ("shadowrocket/shadowrocket.conf", check_shadowrocket),
    ):
        text = (ROOT / file).read_text(encoding="utf-8")
        validator(file, text)
    print("五份主配置的默认出口、DNS 同步、隐私保护和分流检查通过。")


if __name__ == "__main__":
    try:
        main()
    except (
        yaml.YAMLError,
        LookupError,
        TypeError,
        AttributeError,
        ValueError,
        re.error,
        OSError,
        RecursionError,
    ) as error:
        # 解析器异常的详细文本可能带有订阅内容，只报告异常类型。
        sys.exit(f"无法读取配置或缺少必要字段（{type(error).__name__}）。")
