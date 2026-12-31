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
            ("DOMAIN,cloudflare-dns.com,全局代理", "DOMAIN,cloudflare-dns.com,DIRECT"),
            ("PROTOCOL,STUN,REJECT", "PROTOCOL,STUN,DIRECT"),
            ("\n[Remote Proxy]\n", "\n[Remote Proxy]\nprivate = https://example.invalid/token\n"),
        ]:
            with self.subTest(rule=old), self.assertRaises(SystemExit):
                checks.check_loon(name, text.replace(old, new, 1))

    def test_loon_plugin_list(self):
        name = "loon/loon.conf"
        text = (checks.ROOT / name).read_text(encoding="utf-8")
        plugins = checks.parse_sections(text)["Plugin"]
        checks.check_loon_plugins(name, plugins)
        with self.assertRaises(SystemExit):
            checks.check_loon_plugins(name, [*plugins, "https://example.invalid/extra.plugin,enabled=false"])
        with self.assertRaises(SystemExit):
            checks.check_loon_plugins(name, [plugins[0].replace("enabled=false", "enabled=true"), *plugins[1:]])

    def test_bad_yaml_does_not_print_input(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            scripts = root / "scripts"
            scripts.mkdir()
            shutil.copyfile(checks.ROOT / "scripts/check_configs.py", scripts / "check_configs.py")
            (root / "BoxProxy").mkdir()
            (root / "BoxProxy/Mihomo.yaml").write_text("url: [example.invalid/private_token", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(scripts / "check_configs.py")], check=False, capture_output=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("无法读取配置".encode(), result.stderr)
            self.assertNotIn(b"private_token", result.stdout + result.stderr)
            self.assertNotIn(b"Traceback", result.stderr)
