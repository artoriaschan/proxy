"""用合成的远程规则检查生成流程，测试不发出网络请求。"""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import yaml

from scripts import check_configs as config
from scripts import generate_loon_dns as dns
from scripts import dns_outputs


TEMPLATE = config.ROOT / "loon/loon.conf"
SECTIONS = config.parse_sections(TEMPLATE.read_text(encoding="utf-8"))


def fixture(url):
    if url.endswith("/Apple_Domain.list"):
        return ".apple.example\nexact.example"
    if url.endswith("/Apple.list"):
        return "USER-AGENT,App*\nIP-CIDR,192.0.2.0/24,no-resolve"
    if url.endswith("/Proxy.list"):
        return "\n".join("DOMAIN-SUFFIX," + domain for domain in ("google.com", "github.com", "twimg.com", "x.com"))
    name = Path(url).stem.lower()
    return "\n".join(f"DOMAIN-SUFFIX,{name}{i}.example" for i in range(180))


class RuleTests(unittest.TestCase):
    def test_sources_from_config(self):
        urls = config.loon_dns_sources(SECTIONS)
        expected = {
            "AI", "Apple_Domain", "Apple", "Twitter", "Telegram", "TikTok", "Instagram", "Discord", "Google",
            "YouTube", "Gemini", "GitHub", "Spotify", "Twitch", "DMM", "Bahamut", "BiliBiliIntl", "Streaming", "Proxy",
        }
        self.assertEqual({Path(url).stem for url in urls}, expected)
        for replacement in ("", "https://example.invalid/private.list", urls[1], urls[0] + "?secret=private"):
            text = TEMPLATE.read_text(encoding="utf-8").replace(urls[0], replacement)
            with self.assertRaises(SystemExit) as caught:
                dns.build(config.parse_sections(text), lambda _: self.fail("不应发出请求"))
            self.assertNotIn("private", str(caught.exception))

    def test_rule_syntax_and_suffix_boundaries(self):
        text = """
        # source
        DOMAIN,  Exact.Example. // comment
        DOMAIN,Exact.Example
        DOMAIN,x.Site.Example
        DOMAIN-SUFFIX, site.example
        DOMAIN-SUFFIX,child.site.example
        DOMAIN,othersite.example
        DOMAIN-KEYWORD,site
        AND,((DOMAIN,skip.example),(DEST-PORT,80))
        IP-ASN,1234
        """
        self.assertEqual(
            list(dns.mappings(*dns.parse_rules("Proxy.list", text))),
            ["exact.example", "othersite.example", "site.example", "*.site.example"],
        )
        self.assertEqual(
            list(dns.mappings(*dns.parse_rules("Apple_Domain.list", ".a.example\nb.example"))),
            ["a.example", "*.a.example", "b.example"],
        )
        self.assertEqual(list(dns.mappings(*dns.parse_rules("YouTube.list", "DOMAIN-SUFFIX,youtube"))), ["*.youtube"])

    def test_local_supplements_and_endpoints(self):
        exact, zones, protected = config.loon_local_domains(SECTIONS)
        self.assertIn("cursor.com", zones)
        self.assertTrue({"doh.pub", "dns.google", config.LOON_ENET_SUB} <= protected)
        self.assertTrue(protected.isdisjoint(exact | zones))
        example = 'server-dns="' + ",".join(config.BOOTSTRAP) + '",block-quic=false'
        text = TEMPLATE.read_text(encoding="utf-8")
        self.assertIn(example, text)
        self.assertFalse(SECTIONS["Remote Proxy"])

    def test_webrtc_selection_does_not_suppress_google_dns(self):
        host = "stun.l.google.com"
        self.assertIn("DOMAIN," + host + ",🛑 WebRTC", SECTIONS["Rule"])
        exact, zones, protected = config.loon_local_domains(SECTIONS)
        self.assertNotIn(host, exact | zones | protected)
        self.assertIn("dns.weixin.qq.com", protected)
        plugin = (config.ROOT / config.LOON_PLUGIN).read_text(encoding="utf-8")
        self.assertIn("*.google.com = " + config.LOON_SERVER, plugin)
        config.check_loon_dns_plugin(SECTIONS, plugin)

    def test_wifi_probe_exceptions_survive_generation(self):
        def upstream(url):
            if url.endswith("/Apple_Domain.list"):
                return (
                    ".apple.com\n.android.com\n.gstatic.com\ndetectportal.firefox.com\n"
                    ".msftconnecttest.com\ndns.msftncsi.com\nothermsftncsi.com"
                )
            return fixture(url)

        plugin = dns.build(SECTIONS, upstream)
        config.check_loon_dns_plugin(SECTIONS, plugin)
        keys = set(dns_outputs.host_keys(plugin))
        self.assertTrue({"*.apple.com", "*.android.com", "*.gstatic.com", "othermsftncsi.com"} <= keys)
        self.assertFalse(keys.intersection(config.INI_WIFI))
        self.assertNotIn("dns.msftncsi.com", keys)
        for name in [*config.INI_WIFI, "ipv6.msftconnecttest.com", "dns.msftncsi.com"]:
            with self.subTest(name=name), self.assertRaises(SystemExit):
                config.check_loon_dns_plugin(SECTIONS, plugin + f"{name} = {config.LOON_SERVER}\n")
        missing = [line for line in SECTIONS["Host"] if not line.startswith("captive.apple.com ")]
        with self.assertRaises(SystemExit):
            config.check_loon_dns_plugin({**SECTIONS, "Host": missing}, plugin)

    def test_bad_rules_and_empty_sources(self):
        for line in (
            "", "# empty", "USER-AGENT,App", "[Script]", "DOMAIN-SUFFIX,com", "DOMAIN,*.example.org",
            "DOMAIN-SUFFIX,cn", "DOMAIN,1.2.3.4", "DOMAIN,-bad.example", "DOMAIN,foo..example",
            "DOMAIN,host.example,DIRECT", "DOMAIN,host.example = server:system",
        ):
            with self.subTest(line=line), self.assertRaises(ValueError):
                dns.parse_rules("AI.list", line)

    def test_plugin_checks(self):
        plugin = (config.ROOT / config.LOON_PLUGIN).read_text(encoding="utf-8")
        config.check_loon_dns_plugin(SECTIONS, plugin)
        for key in (
            "*.lan", "test.home.arpa", "dns.google", "doh.pub", "dns.alidns.com", config.LOON_ENET_SUB,
            "*." + config.LOON_ENET_SUB.partition(".")[2], "*.cn", "www.baidu.com", "*.x.com",
        ):
            with self.subTest(key=key), self.assertRaises(SystemExit):
                config.check_loon_dns_plugin(SECTIONS, plugin + f"{key} = {config.LOON_SERVER}\n")
        for bad in (
            plugin + "[Script]\n",
            plugin.replace(":853", ":784", 1),
            plugin.replace("*.twimg.com =", "*.other.example =", 1),
        ):
            with self.assertRaises(SystemExit):
                config.check_loon_dns_plugin(SECTIONS, bad)


class GenerationTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.output = self.root / config.LOON_PLUGIN
        self.output.parent.mkdir(parents=True)
        self.template = self.root / "loon/loon.conf"
        self.template.write_bytes(TEMPLATE.read_bytes())
        self.rules = self.root / dns_outputs.RULES
        for file, (section, _) in dns_outputs.INLINE.items():
            path = self.root / file
            path.parent.mkdir()
            path.write_bytes(f"{section}\r\n{dns_outputs.BEGIN}\r\n{dns_outputs.END}\r\n# keep".encode())
        self.output.write_bytes(b"previous")

    def test_idempotent_build(self):
        count, changed = dns.update(self.root, fixture)
        self.assertTrue(changed)
        self.assertIn("exact.example = " + config.LOON_SERVER, self.output.read_text(encoding="utf-8"))
        with patch.object(dns.os, "replace", side_effect=AssertionError("重复写入")):
            self.assertEqual(dns.update(self.root, fixture), (count, False))

    def test_failed_update_preserves_previous(self):
        def broken(url):
            if url.endswith("/Streaming.list"):
                raise OSError("private")
            return fixture(url)

        with self.assertRaisesRegex(ValueError, "Streaming.list") as caught:
            dns.update(self.root, broken)
        self.assertNotIn("private", str(caught.exception))
        with patch.object(dns.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            dns.update(self.root, fixture)
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_unexpected_reduction(self):
        old = b"example.org = server:system\n" * 6800
        self.output.write_bytes(old)
        with self.assertRaisesRegex(ValueError, "10%"):
            dns.update(self.root, fixture)
        self.assertEqual(self.output.read_bytes(), old)

    def test_concurrent_change(self):
        def concurrent(url):
            if url.endswith("/AI.list"):
                self.output.write_bytes(b"changed")
            return fixture(url)

        with self.assertRaisesRegex(ValueError, "修改"):
            dns.update(self.root, concurrent)
        self.assertEqual(self.output.read_bytes(), b"changed")

    def test_offline_fanout_and_newlines(self):
        self.output.write_bytes((config.ROOT / config.LOON_PLUGIN).read_bytes())

        def offline():
            return dns.update(self.root, lambda _: self.fail("不应联网"), from_plugin=True)

        count, changed = offline()
        self.assertTrue(changed)
        self.assertEqual(offline(), (count, False))
        for name, (_, pattern) in dns_outputs.INLINE.items():
            data = (self.root / name).read_bytes()
            self.assertTrue(data.endswith(b"\r\n# keep"))
            self.assertEqual(data.count(b"\r\n"), count + 3)
            self.assertIn(pattern.format("*.github.com").encode(), data)
        data = yaml.safe_load(self.rules.read_text(encoding="utf-8"))["payload"]
        self.assertIn("+.github.com", data)
        self.assertNotIn("github.com", data)
        self.assertNotIn("+.com", data)
        self.assertNotIn(config.LOON_ENET_SUB, data)

    def test_mihomo_suffixes_and_exact_hosts(self):
        keys = ["one.example", "both.example", "*.both.example", "*.youtube", "sub.other.example"]
        result = yaml.safe_load(dns_outputs.mihomo_rules(keys))
        self.assertCountEqual(result["payload"], ["one.example", "+.both.example", ".youtube", "sub.other.example"])

    def test_unknown_block_content_and_misplaced_markers(self):
        for file, (section, _) in dns_outputs.INLINE.items():
            start, end = dns_outputs.BEGIN, dns_outputs.END
            for block in (
                f"{section}\n{start}\ncustom\n{end}",
                f"{section}\n{end}\n{start}",
                f"{section}\n{start}\n{end}\n{end}",
                f"[other]\n{start}\n{end}",
                f"{section}\n{start}",
            ):
                with self.subTest(file=file), self.assertRaises(ValueError):
                    dns_outputs.inline_config(file, block, [])

    def test_late_failure_rolls_back_all_outputs(self):
        last = self.root / dns_outputs.SHADOWROCKET
        first = self.root / dns_outputs.QUANTUMULT
        previous = first.read_bytes()

        replace = os.replace

        def fail_last(source, target):
            if target == last:
                raise OSError
            replace(source, target)

        with patch.object(dns.os, "replace", side_effect=fail_last), self.assertRaises(OSError):
            dns.update(self.root, fixture)
        self.assertEqual(first.read_bytes(), previous)
        self.assertFalse(self.rules.exists())
        self.assertEqual(self.output.read_bytes(), b"previous")

    def test_concurrent_edit_after_first_write(self):
        replace = os.replace

        def change(source, target):
            replace(source, target)
            if target == self.rules:
                self.output.write_bytes(b"edited")
                self.template.write_bytes(b"changed")

        with patch.object(dns.os, "replace", side_effect=change), self.assertRaisesRegex(ValueError, "修改"):
            dns.update(self.root, fixture)
        self.assertEqual(self.output.read_bytes(), b"edited")
        self.assertEqual(self.template.read_bytes(), b"changed")
        self.assertFalse(self.rules.exists())
