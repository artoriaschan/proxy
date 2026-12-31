"""离线检查配置，所有写入均在临时目录中完成。"""

import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import check_configs as checks


class ConfigTests(unittest.TestCase):
    def test_repeated_sections_and_keys(self):
        text = "[dns]\r\nserver = a\r\n; comment\r\n[dns]\r\nserver = b\r\nno-system\r\n"
        self.assertEqual(checks.entries(checks.parse_sections(text)["dns"]), {"server": ["a", "b"], "no-system": [""]})

    def test_loon_privacy_rules(self):
        name = "loon/loon.conf"
        text = (checks.ROOT / name).read_text(encoding="utf-8")
        checks.check_loon(name, text)
        for old, new in [
            ("\n[Host]\n", f"\n[Host]\n*.com = server:{checks.DOH[0]}\n"),
            ("DOMAIN,cloudflare-dns.com,⚡ DNS", "DOMAIN,cloudflare-dns.com,DIRECT"),
            ("disable-stun = false", "disable-stun = true"),
            ("[General]", "[General]\ndisable-udp-ports = 3478,5349,19302"),
            ("🛑 WebRTC = select,REJECT,全局代理,DIRECT", "🛑 WebRTC = select,DIRECT,全局代理,REJECT"),
            ("🛑 WebRTC = select,REJECT,全局代理,DIRECT", "🛑 WebRTC = select,REJECT,DIRECT"),
            ("DOMAIN,stun.l.google.com,🛑 WebRTC", "PROTOCOL,STUN,REJECT"),
            ("DOMAIN,stun.l.google.com,🛑 WebRTC", "DOMAIN-SUFFIX,stun.l.google.com,🛑 WebRTC"),
            ("DOMAIN,stun.l.google.com,🛑 WebRTC", "DOMAIN,stun.l.google.com,REJECT"),
            ("(DEST-PORT,3478)", "(DEST-PORT,443)"),
            ("(PROTOCOL,STUN)", "(PROTOCOL,TCP)"),
            ("(PROTOCOL,QUIC)))),🛑 WebRTC", "(PROTOCOL,QUIC)))),REJECT"),
            ("DOMAIN,ad.12306.cn,DIRECT", "PROTOCOL,STUN,REJECT\nDOMAIN,ad.12306.cn,DIRECT"),
            ("\n[Remote Proxy]\n", "\n[Remote Proxy]\nprivate = https://example.invalid/token\n"),
        ]:
            with self.subTest(rule=old, change=new):
                self.assertIn(old, text)
                with self.assertRaises(SystemExit):
                    checks.check_loon(name, text.replace(old, new, 1))

    def test_loon_parallel_dns(self):
        name = "loon/loon.conf"
        text = (checks.ROOT / name).read_text(encoding="utf-8")
        sections = checks.parse_sections(text)
        groups = sections["Proxy Group"]
        self.assertEqual([line.split(" = ")[0] for line in groups[-3:]], ["⚡ DNS", "♻️ 自动测速", "🕹️ 终极清单"])
        dns = groups[-3]
        for index in (0, -1):
            reordered = groups.copy()
            reordered.insert(index, reordered.pop(-3))
            with self.subTest(index=index), self.assertRaises(SystemExit):
                checks.check_loon_groups(name, {**sections, "Proxy Group": reordered})
        end = sections["Rule"].index("DEST-PORT,853,REJECT") + 1
        doq_domain, doq_ip, reject = sections["Rule"][end - 3 : end]
        changes = [
            (dns, dns.replace("♻️ 自动测速,全部节点", "全部节点,♻️ 自动测速")),
            (dns, dns.replace(",全部节点", "")),
            ("dns.google = ", "missing.example = "),
            ("IP-CIDR,8.8.4.4/32,⚡ DNS", "IP-CIDR,8.8.4.4/32,DIRECT"),
            ("DOMAIN,doh.pub,DIRECT", "DOMAIN,doh.pub,⚡ DNS"),
            ("IP-CIDR,223.6.6.6/32,DIRECT", "IP-CIDR,223.6.6.6/32,⚡ DNS"),
            ("doh.pub = server:", "example.org = server:"),
            ("223.5.5.5,223.6.6.6", "223.5.5.5"),
            ("[General]", "[General]\ndoq-server = quic://unfiltered.adguard-dns.com:853"),
            ("[General]", "[General]\ndoh3-server = h3://cloudflare-dns.com/dns-query"),
            (doq_domain, reject),
            (doq_ip, doq_ip.replace("/31", "/24")),
            (reject, ""),
            ("\n[Host]\n", f"\n[Host]\n*.cn = server:{checks.DOH[0]}\n"),
            ("[General]", "[General]\ndns-server = system"),
        ]
        line = "doh-server = " + ",".join(checks.DOH)
        changes.extend([(line, ""), (line, f"{line}\n{line}"), (line, f"{line},https://dns.google/dns-query")])
        for old, new in changes:
            with self.subTest(rule=old, change=new):
                self.assertIn(old, text)
                with self.assertRaises(SystemExit):
                    checks.check_loon(name, text.replace(old, new, 1))

    def test_loon_enet_direct_download_with_default_dns(self):
        name = "loon/loon.conf"
        text = (checks.ROOT / name).read_text(encoding="utf-8")
        sub = checks.LOON_ENET_SUB
        rule = f"DOMAIN,{sub},DIRECT"
        changes = [
            ("\n[Host]\n", f"\n[Host]\n{sub} = server:{checks.DOH[0]}\n"),
            ("\n[Host]\n", f"\n[Host]\n{sub} = server:system\n"),
            (rule, ""),
            (rule, f"{rule}\n{rule}"),
            (rule, f"DOMAIN-SUFFIX,{sub},DIRECT"),
            (rule, f"DOMAIN,{sub},⚡ DNS"),
            ("\n[Host]\n", f"\n[Host]\nnode.example = server:{checks.DOH[0]}\n"),
            (rule, f"{rule}\nDOMAIN-SUFFIX,{sub.partition('.')[2]},DIRECT"),
        ]
        for index, (old, new) in enumerate(changes):
            with self.subTest(case=index), self.assertRaises(SystemExit):
                checks.check_loon(name, text.replace(old, new, 1))

    def test_loon_plugin_list(self):
        name = "loon/loon.conf"
        text = (checks.ROOT / name).read_text(encoding="utf-8")
        plugins = checks.parse_sections(text)["Plugin"]
        checks.check_loon_plugins(name, plugins)
        extra = "https://example.invalid/extra.plugin,pin=false,enabled=true"
        for change in (plugins[1:], [*plugins, extra], [p.replace("policy=TikTok", "policy=DIRECT") for p in plugins]):
            with self.assertRaises(SystemExit):
                checks.check_loon_plugins(name, change)
        invalid_flags = (
            "enabled=true",
            "pin=false",
            "pin=true,enabled=true",
            "pin=false,enabled=false",
            "pin=true,pin=false,enabled=true",
            "pin=false,enabled=true,enabled=true",
        )
        for index, plugin in enumerate(plugins):
            for flags in invalid_flags:
                changed = plugins.copy()
                changed[index] = plugin.replace("pin=false,enabled=true", flags)
                with self.subTest(plugin=index, flags=flags), self.assertRaises(SystemExit):
                    checks.check_loon_plugins(name, changed)

    def test_bad_yaml_does_not_print_input(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copyfile(checks.ROOT / "scripts/check_configs.py", scripts / "check_configs.py")
            shutil.copyfile(checks.ROOT / "scripts/dns_outputs.py", scripts / "dns_outputs.py")
            (root / "BoxProxy").mkdir()
            (root / "BoxProxy/Mihomo.yaml").write_text("url: [example.invalid/private_token", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(scripts / "check_configs.py")], check=False, capture_output=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("无法读取配置".encode(), result.stderr)
            self.assertNotIn(b"private_token", result.stdout + result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
