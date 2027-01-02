"""破坏各客户端的关键策略，确保离线检查能识别配置漂移。"""

import unittest
from copy import deepcopy

import yaml

from scripts import check_configs as checks
from scripts import dns_outputs


class AlignmentTests(unittest.TestCase):
    def test_clash_defaults_and_privacy(self):
        name = "clash/clash.yaml"
        source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))
        checks.check_yaml_alignment(name, source)
        for case in (
            "global",
            "ai",
            "final",
            "dns",
            "region",
            "tolerance",
            "udp",
            "doq",
            "missing",
            "order",
            "shadow",
            "cycle",
            "group_order",
            "direct",
        ):
            cfg = deepcopy(source)
            groups = {g["name"]: g for g in cfg["proxy-groups"]}
            rules = cfg["rules"]
            if case in ("global", "ai", "final", "dns"):
                group = {"global": "全局代理", "ai": "🤖 AI", "final": checks.FINAL, "dns": "⚡ DNS"}[case]
                groups[group]["proxies"][0] = "DIRECT"
            elif case == "region":
                groups["🇺🇸 北美"]["filter"] = "(?i)(美|US|加拿大|MX)"
            elif case == "tolerance":
                groups[checks.AUTO]["tolerance"] = 50
            elif case == "udp":
                rules.remove("NETWORK,UDP,REJECT")
            elif case == "doq":
                rules.remove("DST-PORT,853,REJECT")
            elif case == "shadow":
                rules.insert(12, "DOMAIN-KEYWORD,github,DIRECT")
            elif case == "cycle":
                groups[checks.FINAL]["proxies"].append("⚡ DNS")
                groups["⚡ DNS"]["proxies"].append(checks.FINAL)
            elif case == "group_order":
                cfg["proxy-groups"].reverse()
            elif case == "direct":
                groups[checks.AUTO]["exclude-type"] = "Reject|Dns"
            elif case == "missing":
                rules.remove("DOMAIN-SUFFIX,cursor.com,🤖 AI")
            else:
                rules.insert(10, rules.pop(rules.index("DOMAIN-KEYWORD,github,GitHub")))
            with self.subTest(name=name, case=case), self.assertRaises(SystemExit):
                checks.check_yaml_alignment(name, cfg)

    def test_boxproxy_dns_routes(self):
        name = checks.BOXPROXY
        source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))
        checks.check_yaml_alignment(name, source)
        self.assertEqual(len(source["proxy-groups"]), 51)
        self.assertNotIn("⚡ DNS", [group["name"] for group in source["proxy-groups"]])
        for case in (
            "dns",
            "manual",
            "download",
            "internal",
            "tun",
            "plain",
            "doq",
            "httpdns",
            "ip",
            "filter",
            "match",
        ):
            cfg = deepcopy(source)
            groups = {g["name"]: g for g in cfg["proxy-groups"]}
            rules = cfg["rules"]
            if case == "dns":
                groups["🔗 DNS连接"]["default-selected"] = "🎯 本地直连"
            elif case == "manual":
                groups["🚀 总模式"]["proxies"][0] = "🇸🇬 狮城节点"
            elif case == "download":
                cfg["rule-providers"]["境外DNS"]["proxy"] = "🔗 DNS连接"
            elif case == "internal":
                cfg["proxies"].append({"name": "内部DNS", "type": "dns"})
            elif case == "tun":
                cfg["tun"]["dns-hijack"].remove("tcp://any:53")
            elif case == "plain":
                rules.remove("DST-PORT,53,REJECT")
            elif case == "doq":
                rules.remove("DST-PORT,853,REJECT")
            elif case == "filter":
                cfg["rule-providers"].pop("Fake-IP-Filter")
            elif case == "httpdns":
                rules.remove("DOMAIN,httpdns.alicdn.com,REJECT")
            elif case == "ip":
                rules[rules.index("IP-CIDR,8.8.8.8/32,🔗 DNS连接,no-resolve")] = "DOMAIN,8.8.8.8,🔗 DNS连接"
            else:
                rules[-1] = "MATCH,🚀 总模式"
            with self.subTest(case=case), self.assertRaises(SystemExit):
                checks.check_yaml_alignment(name, cfg)

    def test_boxproxy_ehentai(self):
        name = checks.BOXPROXY
        source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))
        checks.check_yaml_alignment(name, source)
        checks.check_yaml_dns(name, source["dns"])
        for provider in ("E-hentai_域", "E-hentai_核心域"):
            for case in ("after_twitter", "wrong_group", "duplicate", "dns_missing", "dns_direct", "dns_late"):
                cfg = deepcopy(source)
                rules = cfg["rules"]
                route = f"RULE-SET,{provider},📚 E-hentai"
                key = f"rule-set:{provider}"
                policy = cfg["dns"]["nameserver-policy"]
                if case == "after_twitter":
                    rules.remove(route)
                    rules.insert(rules.index("RULE-SET,Twitter_IP,🐦 Twitter(X),no-resolve") + 1, route)
                elif case == "wrong_group":
                    rules[rules.index(route)] = f"RULE-SET,{provider},🐦 Twitter(X)"
                elif case == "duplicate":
                    rules.insert(-1, route)
                elif case == "dns_missing":
                    policy.pop(key)
                elif case == "dns_direct":
                    policy[key] = checks.DOH
                else:
                    policy[key] = policy.pop(key)
                with self.subTest(provider=provider, case=case), self.assertRaises(SystemExit):
                    if case.startswith("dns_"):
                        checks.check_yaml_dns(name, cfg["dns"])
                    else:
                        checks.check_yaml_alignment(name, cfg)

        for domain in ("+.e-hentai.org", "+.exhentai.org", "+.ehgt.org", "+.hath.network"):
            cfg = deepcopy(source)
            cfg["rule-providers"]["E-hentai_核心域"]["payload"].remove(domain)
            with self.subTest(domain=domain), self.assertRaises(SystemExit):
                checks.check_yaml_alignment(name, cfg)

    def test_boxproxy_resolution(self):
        name = checks.BOXPROXY
        source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))["dns"]
        for case in ("order", "ad", "ip", "follow", "missing", "group"):
            dns = deepcopy(source)
            policy = dns["nameserver-policy"]
            if case == "order":
                policy["rule-set:境外DNS"] = policy.pop("rule-set:境外DNS")
            elif case == "ad":
                policy.pop("RULE-SET:No-ads-all_域")
            elif case == "ip":
                dns["fake-ip-filter"].remove("rule-set:GoogleFCM_域")
            elif case == "follow":
                dns["direct-nameserver-follow-policy"] = False
            elif case == "missing":
                dns.pop("direct-nameserver")
            else:
                policy["rule-set:境外DNS"][0] = "https://dns.google/dns-query#⚡ DNS"
            with self.subTest(case=case), self.assertRaises(SystemExit):
                checks.check_yaml_dns(name, dns)

    def test_yaml_stun_scope(self):
        for name in ("clash/clash.yaml", checks.BOXPROXY):
            cfg = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))
            target = "🛑 WebRTC"
            self.assertEqual(
                cfg["rules"][:2],
                [
                    f"DOMAIN,stun.l.google.com,{target}",
                    f"AND,((NETWORK,UDP),(DST-PORT,3478/5349/19302)),{target}",
                ],
            )
            for case in ("tcp", "wildcard", "extra", "provider", "dns", "fake_ip"):
                changed = deepcopy(cfg)
                check = checks.check_yaml_alignment
                if case == "tcp":
                    changed["rules"][1] = f"DST-PORT,3478/5349/19302,{target}"
                elif case == "wildcard":
                    changed["rules"][0] = f"DOMAIN-WILDCARD,stun.*,{target}"
                elif case == "extra":
                    changed["rules"].insert(-3, f"DST-PORT,3478,{target}")
                elif case == "provider":
                    changed["rule-providers"]["WebRTC_域"] = {"type": "inline", "payload": []}
                else:
                    check = checks.check_yaml_dns
                    changed = changed["dns"]
                    if case == "dns":
                        changed["nameserver-policy"]["+.stun.example.com"] = ["rcode://name_error"]
                    else:
                        changed["fake-ip-filter"].remove("stun1.l.google.com")
                with self.subTest(name=name, case=case), self.assertRaises(SystemExit):
                    check(name, changed)

    def test_yaml_webrtc_selection(self):
        for name, choices in (
            ("clash/clash.yaml", ["REJECT", "全局代理", "DIRECT"]),
            (checks.BOXPROXY, ["⛔ 拒绝连接", "🚀 总模式", "🎯 本地直连", "REJECT-DROP", "PASS"]),
        ):
            source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))
            for case in ("default", "hard_block", *choices):
                cfg = deepcopy(source)
                group = next(g for g in cfg["proxy-groups"] if g["name"] == "🛑 WebRTC")
                self.assertEqual(group["proxies"], choices)
                if case == "default":
                    group["default-selected"] = choices[-1]
                elif case == "hard_block":
                    cfg["rules"][0] = "DOMAIN,stun.l.google.com,REJECT"
                else:
                    group["proxies"].remove(case)
                with self.subTest(name=name, case=case), self.assertRaises(SystemExit):
                    checks.check_yaml_alignment(name, cfg)

    def test_yaml_wifi_dns(self):
        for name in ("clash/clash.yaml", checks.BOXPROXY):
            source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))["dns"]
            for case in ("missing", "system", "foreign", "order", "fake_ip", "conflict"):
                dns = deepcopy(source)
                policy = dns["nameserver-policy"]
                key = next(k for k in policy if "connectivitycheck.gstatic.com" in k)
                if case == "missing":
                    policy.pop(key)
                elif case == "system":
                    policy[key] = "system"
                elif case == "foreign":
                    policy[key] = policy["rule-set:境外DNS"]
                elif case == "order":
                    policy[key] = policy.pop(key)
                elif case == "conflict":
                    policy["dns.msftncsi.com"] = policy["rule-set:境外DNS"]
                else:
                    dns["fake-ip-filter"].remove("+.msftconnecttest.com")
                with self.subTest(name=name, case=case), self.assertRaises(SystemExit):
                    checks.check_yaml_dns(name, dns)

    def test_ini_wifi_dns(self):
        for name, validate in (
            ("loon/loon.conf", checks.check_loon),
            (dns_outputs.QUANTUMULT, checks.check_quantumult),
            (dns_outputs.SHADOWROCKET, checks.check_shadowrocket),
        ):
            source = (checks.ROOT / name).read_text(encoding="utf-8")
            host = next(line for line in source.splitlines() if "captive.apple.com" in line and checks.DOH[0] in line)
            changes = [source.replace(host, value, 1) for value in ("", host + "#proxy", host + "\n" + host)]
            changes.append(source.replace("*.msftncsi.com", "wrong.example", 1))
            if name in dns_outputs.INLINE:
                moved = source.replace(host + "\n", "", 1)
                changes.append(moved.replace(dns_outputs.END, dns_outputs.END + "\n" + host))
            for i, changed in enumerate(changes):
                with self.subTest(name=name, case=i), self.assertRaises(SystemExit):
                    validate(name, changed)

    def test_yaml_dns(self):
        for name in ("clash/clash.yaml", "BoxProxy/Mihomo.yaml"):
            source = yaml.safe_load((checks.ROOT / name).read_text(encoding="utf-8"))["dns"]
            checks.check_yaml_dns(name, source)
            for case in ("system", "direct", "fallback", "redirect", "bootstrap", "node", "node_policy", "cold_start"):
                dns = deepcopy(source)
                policy = dns["nameserver-policy"]
                if case == "system":
                    policy[",".join(checks.LOGIN)] = "system"
                elif case == "direct":
                    policy["rule-set:境外DNS"] = checks.DOH
                elif case == "fallback":
                    dns["fallback"] = ["system"]
                elif case == "bootstrap":
                    policy["raw.githubusercontent.com"] = policy["rule-set:境外DNS"]
                elif case == "node":
                    dns["proxy-server-nameserver"] = policy["rule-set:境外DNS"]
                elif case == "node_policy":
                    dns["proxy-server-nameserver-policy"] = {"+.github.com": policy["rule-set:境外DNS"]}
                elif case == "cold_start":
                    policy.pop("+.github.com,+.githubcopilot.com,+.githubusercontent.com")
                else:
                    dns["nameserver"][0] += "#⚡ DNS"
                with self.subTest(name=name, case=case), self.assertRaises(SystemExit):
                    checks.check_yaml_dns(name, dns)

    def test_discovery_bypass(self):
        for name, validate, key, conflicts in (
            ("loon/loon.conf", checks.check_loon, "bypass-tun", ("include-tun", "skip-proxy")),
            (dns_outputs.QUANTUMULT, checks.check_quantumult, "excluded_routes", ("included_routes", "reflected_routes")),
        ):
            source = (checks.ROOT / name).read_text(encoding="utf-8")
            (setting,) = [line for line in source.splitlines() if line.partition("=")[0].strip() == key]
            reversed_routes = f"{key} = 255.255.255.255/32, 239.255.255.250/32"
            validate(name, source.replace(setting, reversed_routes, 1))
            for replacement in (
                "",
                f"{key}=239.255.255.250/32",
                setting.replace("239.255.255.250/32", "239.255.255.0/24"),
                f"{setting},192.168.0.0/16",
                f"{setting},239.255.255.250/32",
                setting.replace(",", f"\n{key}="),
                *(f"{setting}\n{other}=239.255.255.250/32" for other in conflicts),
            ):
                with self.subTest(name=name, replacement=replacement), self.assertRaisesRegex(SystemExit, "隧道例外"):
                    validate(name, source.replace(setting, replacement, 1))

    def test_quantumult_udp_drop_list_only_853(self):
        name = dns_outputs.QUANTUMULT
        source = (checks.ROOT / name).read_text(encoding="utf-8")
        setting = "udp_drop_list=853"
        self.assertIn(setting, source.splitlines())
        for replacement in (
            "",
            "udp_drop_list=STUN, 853",
            "udp_drop_list=853, 3478, 5349, 19302",
            "udp_drop_list=853\nudp_drop_list=19302",
            "udp_drop_list=853, 853",
        ):
            with self.subTest(replacement=replacement), self.assertRaisesRegex(SystemExit, "UDP 丢弃列表"):
                checks.check_quantumult(name, source.replace(setting, replacement, 1))

    def test_ini(self):
        for name, validate, changes in (
            (
                dns_outputs.QUANTUMULT,
                checks.check_quantumult,
                [
                    ("url-latency-benchmark=", "static="),
                    ("check-interval=1800", "check-interval=300"),
                    ("host, stun.l.google.com, 🛑 WebRTC", "host-suffix, stun.l.google.com, 🛑 WebRTC"),
                    ("host, stun.l.google.com, 🛑 WebRTC", "host, stun.l.google.com, REJECT"),
                    ("static=🛑 WebRTC, REJECT, 全局代理, DIRECT", "static=🛑 WebRTC, REJECT, DIRECT"),
                    ("[general]", "[general]\nudp_whitelist=443"),
                    ("host-keyword, github, GitHub", "host-keyword, github, PROXY"),
                    ("[general]", "[general]\nexcluded_routes=17.0.0.0/8"),
                    ("force-policy=Twitch", "force-policy=全局代理"),
                    ("server=/local/system", "server=/id6.me/system"),
                ],
            ),
            (
                dns_outputs.SHADOWROCKET,
                checks.check_shadowrocket,
                [
                    ("DST-PORT,853,REJECT", "DST-PORT,853,DIRECT"),
                    ("DOMAIN,stun.l.google.com,🛑 WebRTC", "DOMAIN-WILDCARD,stun.*,REJECT"),
                    ("AND,((PROTOCOL,UDP),(DST-PORT,3478)),🛑 WebRTC", "DST-PORT,3478,🛑 WebRTC"),
                    ("AND,((PROTOCOL,UDP),(DST-PORT,3478)),🛑 WebRTC", "AND,((PROTOCOL,UDP),(DST-PORT,3478)),REJECT"),
                    ("🛑 WebRTC = select,REJECT,全局代理,DIRECT", "🛑 WebRTC = select,REJECT,全局代理"),
                    ("(PROTOCOL,UDP),(DST-PORT,5349)", "(PROTOCOL,TCP),(DST-PORT,5349)"),
                    ("DST-PORT,853,REJECT", "DST-PORT,853,REJECT\nDOMAIN-WILDCARD,stuns.*,REJECT"),
                    ("# 获取京东Cookie", "获取京东Cookie"),
                    ("FINAL,🕹️ 终极清单", "FINAL,PROXY"),
                    ("url-test,url=", "select,url="),
                    ("IP-CIDR,17.0.0.0/8,Apple", "IP-CIDR,17.0.0.0/8,DIRECT"),
                    ("[Rule]", "[Rule]\nDOMAIN-SUFFIX,apple.com,DIRECT"),
                    ("DOMAIN-SUFFIX,apple.com,Apple", "DOMAIN-SUFFIX,apple.com,Apple\nDOMAIN,news.apple.com,DIRECT"),
                    ("local = server:system", "id6.me = server:system"),
                ],
            ),
        ):
            source = (checks.ROOT / name).read_text(encoding="utf-8")
            validate(name, source)
            mapping = dns_outputs.INLINE[name][1].format("*.github.com")
            for old, new in [*changes, (mapping, ""), (mapping, mapping.replace("github.com", "example.org"))]:
                with self.subTest(name=name, change=old):
                    self.assertIn(old, source)
                    with self.assertRaises(SystemExit):
                        validate(name, source.replace(old, new, 1))
