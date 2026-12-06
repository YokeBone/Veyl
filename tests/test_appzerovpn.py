import asyncio
import subprocess
import threading
import unittest

from src.adapters.launcher import detect_adapter
from src.core.doh_resolver import DoHResolver
from src.core.unified_proxy import UnifiedZeroVPNProxy
from src.i18n.translations import LANGUAGES, TRANSLATIONS


class TestAppZeroVPN(unittest.TestCase):
    def test_ten_languages_complete_keys(self):
        self.assertEqual(len(LANGUAGES), 10)
        base_keys = set(TRANSLATIONS["en"].keys())
        for code, _label in LANGUAGES:
            self.assertIn(code, TRANSLATIONS)
            self.assertEqual(
                set(TRANSLATIONS[code].keys()),
                base_keys,
                f"Missing/extra keys for language {code}",
            )

    def test_adapter_detection(self):
        self.assertEqual(detect_adapter(r"C:\Fake\Discord.exe"), "discord")
        self.assertEqual(detect_adapter(r"C:\Fake\chrome.exe"), "chromium")
        self.assertEqual(detect_adapter(r"C:\Fake\firefox.exe"), "firefox")
        self.assertEqual(detect_adapter(r"C:\Fake\custom_tool.exe"), "generic_env")

    def test_unified_proxy_http_socks5_and_relay_live(self):
        stop = threading.Event()
        ready = threading.Event()
        box = {}

        def _run():
            async def _serve():
                srv = UnifiedZeroVPNProxy("127.0.0.1", 0, "sni_split", DoHResolver())
                box["port"] = await srv.start()
                ready.set()
                while not stop.is_set():
                    await asyncio.sleep(0.1)
                await srv.stop()

            asyncio.run(_serve())

        t = threading.Thread(target=_run, daemon=True)
        t.start()
        self.assertTrue(ready.wait(timeout=5))
        port = box["port"]

        try:
            # 1. HTTP CONNECT over Zero-VPN TLS record split
            r_http = subprocess.check_output(
                [
                    "curl.exe", "-x", f"http://127.0.0.1:{port}",
                    "-w", "%{http_code}", "-o", "NUL", "-s", "--max-time", "8",
                    "https://discord.com/api/v10/gateway",
                ],
                text=True,
            ).strip()
            self.assertEqual(r_http, "200")

            # 2. SOCKS5 on the EXACT SAME port!
            r_socks = subprocess.check_output(
                [
                    "curl.exe", "-x", f"socks5h://127.0.0.1:{port}",
                    "-w", "%{http_code}", "-o", "NUL", "-s", "--max-time", "8",
                    "https://discord.com/api/v10/gateway",
                ],
                text=True,
            ).strip()
            self.assertEqual(r_socks, "200")

            # 3. TLS 1.3 updater relay on the EXACT SAME port!
            r_relay = subprocess.check_output(
                [
                    "curl.exe",
                    "-w", "%{http_code}", "-o", "NUL", "-s", "--max-time", "8",
                    f"http://127.0.0.1:{port}/__updates__/distributions/app/manifests/latest?channel=stable&platform=win&arch=x64",
                ],
                text=True,
            ).strip()
            self.assertEqual(r_relay, "200")
        finally:
            stop.set()
            t.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
