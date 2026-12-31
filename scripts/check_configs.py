#!/usr/bin/env -S uv run --locked
"""离线检查五份客户端配置。错误信息不打印配置值，以免暴露私人订阅。"""

import re
import sys
from pathlib import Path

try:
    import yaml
except ModuleNotFoundError:
    sys.exit("缺少 PyYAML，请在仓库根目录运行 uv run --locked scripts/check_configs.py")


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
SYSTEM = LAN + LOGIN
# YAML 的 +. 同时匹配根域和子域，INI 配置把两者分开列出。
INI_LAN = [host.removeprefix("+.") for host in LAN] + ["*" + host[1:] for host in LAN if host.startswith("+.")]
INI_SYSTEM = INI_LAN + LOGIN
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


def check_boxproxy_webrtc(file, cfg):
    group = next((g for g in cfg["proxy-groups"] if g.get("name") == "🛑 WebRTC"), None)
    check(file, "WebRTC 策略组", group and group.get("type") == "select")
    default = group["proxies"][0]
    check(file, "WebRTC 默认拒绝", any(p.get("name") == default and p.get("type") == "reject" for p in cfg["proxies"]))

    domains = ["STUN_域", "WebRTC_域"]
    guards = [f"RULE-SET,{name},🛑 WebRTC" for name in domains] + [
        "DST-PORT,3478/5349,🛑 WebRTC",
        "AND,((NETWORK,UDP),(DST-PORT,19302)),🛑 WebRTC",
    ]
    check(file, "WebRTC 域名和端口拦截优先级", cfg["rules"][: len(guards)] == guards)
    dns = cfg["dns"]
    check(file, "WebRTC 跳过 Fake IP", all(f"rule-set:{name}" in dns["fake-ip-filter"] for name in domains))
    policy = dns["nameserver-policy"]
    check(file, "WebRTC DNS 拒绝", policy.get("RULE-SET:" + ",".join(domains)) == ["rcode://name_error"])

    stun = cfg["rule-providers"]["STUN_域"]
    check(
        file,
        "STUN 内联域名规则",
        stun.get("type") == "inline"
        and stun.get("behavior") == "classical"
        and len(stun["payload"]) == 1
        and stun["payload"][0].startswith("DOMAIN-REGEX,"),
    )
    pattern = re.compile(stun["payload"][0].removeprefix("DOMAIN-REGEX,"), re.IGNORECASE)
    blocked = ["stun.cloudflare.com", "stun1.l.google.com", "global.stun.twilio.com", "stuns.example.org"]
    allowed = ["stunning.example.org", "antistun.example.org", "www.example.org"]
    check(file, "STUN 域名范围", all(map(pattern.search, blocked)) and not any(map(pattern.search, allowed)))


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


def check_yaml_dns(file, dns):
    check(file, "DNS IPv4", dns.get("enable") is True and dns.get("ipv6") is False)
    check(file, "Fake IP", dns.get("enhanced-mode") == "fake-ip" and dns.get("fake-ip-range") == "198.18.0.1/16")
    check(file, "引导 DNS", dns.get("default-nameserver") == BOOTSTRAP)
    check(file, "默认 DoH", [server.partition("#")[0] for server in dns["nameserver"]] == DOH)
    check(file, "节点 DoH", dns.get("proxy-server-nameserver") == DOH)
    if "direct-nameserver" in dns:
        check(file, "直连 DoH", dns["direct-nameserver"] == DOH and dns.get("direct-nameserver-follow-policy") is True)
    check(file, "备用 DNS", "fallback" not in dns)
    exceptions = [
        name for names, server in dns["nameserver-policy"].items() if server == "system" for name in names.split(",")
    ]
    check(file, "系统解析例外", sorted(exceptions) == sorted(SYSTEM))
    filters = [item for item in dns["fake-ip-filter"] if not item.startswith("rule-set:")]
    check(
        file,
        "Fake IP 例外",
        sorted(filters) == sorted(SYSTEM) and dns.get("fake-ip-filter-mode", "blacklist") == "blacklist",
    )


def check_yaml(file, placeholder):
    text = (ROOT / file).read_text(encoding="utf-8")
    # safe_load 会展开别名。先检查 YAML 事件中的原始锚点名称。
    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        if getattr(event, "anchor", None):
            check(file, "锚点首字母", re.match("[A-Z]", event.anchor))
    cfg = yaml.safe_load(text)
    if file == "BoxProxy/Mihomo.yaml":
        check_boxproxy_webrtc(file, cfg)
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


def check_quantumult(file, text):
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
        file, "DoH", len(dns.get("doh-server", [])) == 1 and csv(dns, "doh-server") == DOH and "doq-server" not in dns
    )
    check(file, "占位 IP 例外", sorted(csv(general, "dns_exclusion_list")) == sorted(INI_SYSTEM))
    check(file, "系统解析例外", sorted(dns["server"]) == sorted(f"/{host}/system" for host in INI_SYSTEM))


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
    for name in ("全局代理", "🤖 AI"):
        check(file, f"{name} 首选新加坡", choices.get(name, [])[:2] == ["select", "🇸🇬 新加坡"])

    auto = "♻️ 自动测速"
    final = "🕹️ 终极清单"
    check(
        file,
        "DNS 策略组置顶、默认自动测速并支持手选",
        list(groups)[:1] == ["⚡ DNS"] and choices["⚡ DNS"] == ["select", auto, "全部节点"],
    )
    check(file, "末尾策略组顺序", list(groups)[-2:] == [auto, final])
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
    check(LOON_PLUGIN, "来源与插件头", lines[:len(header)] == header)
    keys = set()
    for line in lines[len(header):]:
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
    check(LOON_PLUGIN, "上游、直连和拦截域名不走代理解析", not any(map(covered, protected)))
    suffixes = tuple(name[1:] for name in protected if name.startswith("*."))
    check(LOON_PLUGIN, "保留本地后缀", not any(key.endswith(suffixes) for key in keys))
    check(LOON_PLUGIN, "境外域名覆盖", all(map(covered, ("api.x.com", "pbs.twimg.com", "github.com", "www.google.com"))))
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
    check(file, "真实 IP 例外", sorted(csv(general, "real-ip")) == sorted(INI_SYSTEM))

    expected = {
        "dns.alidns.com": ['"223.5.5.5,223.6.6.6",use-in-proxy=true'],
        "doh.pub": [f"server:{DOH[0]}"],
        "dns.google": ['"8.8.8.8,8.8.4.4",use-in-proxy=true'],
        "unfiltered.adguard-dns.com": ['"94.140.14.140,94.140.14.141",use-in-proxy=true'],
        "cloudflare-dns.com": ['"1.1.1.1,1.0.0.1",use-in-proxy=true'],
        **{key: ["server:system"] for key in INI_LAN},
    }
    check(file, "加密 DNS 初始解析和局域网解析", entries(sections["Host"]) == expected)

    # 仅允许指定的 DoQ 端点使用 UDP 853，例外必须先于通用拒绝规则。
    rules = sections["Rule"]
    doq = "AND,((DEST-PORT,853),(OR,((PROTOCOL,UDP),(PROTOCOL,QUIC))),"
    guards = [
        "PROTOCOL,STUN,REJECT",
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
        file, "STUN 和 UDP", general.get("disable-stun") == ["true"] and general.get("udp-fallback-mode") == ["REJECT"]
    )
    check(file, "隧道例外", "bypass-tun" not in general and "skip-proxy" not in general)
    check(file, "节点测速", general.get("proxy-test-url") == [CHECK_URL] and general.get("test-timeout") == ["3"])
    check_loon_dns(file, sections, general)
    check(file, "本地节点和订阅应留空", not sections.get("Proxy") and not sections.get("Remote Proxy"))
    check_loon_groups(file, sections)
    check_loon_plugins(file, sections["Plugin"])
    check_loon_rules(file, sections)
    check_loon_dns_plugin(sections, (ROOT / LOON_PLUGIN).read_text(encoding="utf-8"))


def check_shadowrocket(file, text):
    sections = parse_sections(text)
    general = entries(sections["General"])
    check(file, "IPv6", general.get("ipv6") == ["false"])
    check(file, "DoH", csv(general, "dns-server") == DOH and general.get("dns-direct-system") == ["false"])
    hosts = entries(sections["Host"])
    check(file, "真实 IP 例外", sorted(csv(general, "always-real-ip")) == sorted(INI_SYSTEM))
    system = [key for key, values in hosts.items() if values == ["server:system"]]
    check(file, "系统解析例外", sorted(system) == sorted(INI_SYSTEM))


def main():
    paths = check_yaml("BoxProxy/Mihomo.yaml", "https://example.invalid/REPLACE_WITH_SUBSCRIPTION_URL")
    paths += check_yaml("clash/clash.yaml", "")
    check("两份 YAML", "缓存路径唯一性", len(paths) == len(set(paths)))
    for file, validator in (
        ("quantumultx/quantumult.conf", check_quantumult),
        ("loon/loon.conf", check_loon),
        ("shadowrocket/shadowrocket.conf", check_shadowrocket),
    ):
        text = (ROOT / file).read_text(encoding="utf-8")
        validator(file, text)
    print("五份主配置的公共设置、BoxProxy 分流及 BoxProxy、Loon 隐私规则检查通过。")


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
