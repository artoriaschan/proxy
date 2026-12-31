"""用合成的远程规则检查生成流程，测试不发出网络请求。"""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts import check_configs as config
from scripts import generate_loon_dns as dns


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
        self.output = Path(folder.name) / "DNS.plugin"
        self.output.write_bytes(b"previous")

    def test_idempotent_build(self):
        count, changed = dns.update(TEMPLATE, self.output, fixture)
        self.assertTrue(changed)
        self.assertIn("exact.example = " + config.LOON_SERVER, self.output.read_text(encoding="utf-8"))
        with patch.object(dns.os, "replace", side_effect=AssertionError("重复写入")):
            self.assertEqual(dns.update(TEMPLATE, self.output, fixture), (count, False))

    def test_failed_update_preserves_previous(self):
        def broken(url):
            if url.endswith("/Streaming.list"):
                raise OSError("private")
            return fixture(url)

        with self.assertRaisesRegex(ValueError, "Streaming.list") as caught:
            dns.update(TEMPLATE, self.output, broken)
        self.assertNotIn("private", str(caught.exception))
        with patch.object(dns.os, "replace", side_effect=OSError), self.assertRaises(OSError):
            dns.update(TEMPLATE, self.output, fixture)
        self.assertEqual(self.output.read_bytes(), b"previous")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_unexpected_reduction(self):
        old = b"example.org = server:system\n" * 6800
        self.output.write_bytes(old)
        with self.assertRaisesRegex(ValueError, "10%"):
            dns.update(TEMPLATE, self.output, fixture)
        self.assertEqual(self.output.read_bytes(), old)

    def test_concurrent_change(self):
        def concurrent(url):
            if url.endswith("/AI.list"):
                self.output.write_bytes(b"changed")
            return fixture(url)

        with self.assertRaisesRegex(ValueError, "修改"):
            dns.update(TEMPLATE, self.output, concurrent)
        self.assertEqual(self.output.read_bytes(), b"changed")
