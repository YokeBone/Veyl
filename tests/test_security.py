import asyncio
import subprocess
import threading
import unittest
from unittest.mock import patch

from src.adapters.launcher import is_safe_kill_target
from src.core.doh_resolver import DoHResolver
from src.core.unified_proxy import (
    UnifiedZeroVPNProxy,
    is_allowed_relay_host,
    is_blocked_destination_ip,
)
from src.core.update_checker import is_newer_version, is_safe_release_url, parse_version
from src.core.win_system import create_desktop_shortcut, recover_stale_proxy


class TestVeylSecurity(unittest.TestCase):
    def test_relay_allowlist_blocks_ssrf_and_metadata(self):
        # Allowed official Discord domains
        self.assertTrue(is_allowed_relay_host("updates.discord.com"))
        self.assertTrue(is_allowed_relay_host("stable.dl2.discordapp.net"))
        self.assertTrue(is_allowed_relay_host("discord.com"))
        self.assertTrue(is_allowed_relay_host("discordapp.net"))

        # Blocked SSRF / spoofed suffix / IP targets
        self.assertFalse(is_allowed_relay_host("169.254.169.254"))
        self.assertFalse(is_allowed_relay_host("127.0.0.1"))
        self.assertFalse(is_allowed_relay_host("192.168.1.1"))
        self.assertFalse(is_allowed_relay_host("localhost"))
        self.assertFalse(is_allowed_relay_host("evil-discord.com"))
        self.assertFalse(is_allowed_relay_host("discord.com.evil.org"))
        self.assertFalse(is_allowed_relay_host("google.com"))
        self.assertFalse(is_allowed_relay_host("updates.discord.com\r\nX-Injected: 1"))

    def test_destination_ip_filtering(self):
        # Non-public IPs must be blocked
        for bad_ip in ("127.0.0.1", "169.254.169.254", "0.0.0.0", "10.0.0.1", "192.168.1.1", "::1"):
            self.assertTrue(is_blocked_destination_ip(bad_ip), f"Should block {bad_ip}")
        # Public Cloudflare/Discord IP must be allowed
        self.assertFalse(is_blocked_destination_ip("162.159.135.232"))

    def test_doh_hostname_validation_blocks_query_injection(self):
        self.assertEqual(DoHResolver.validate_hostname("Discord.COM."), "discord.com")
        for bad in ("discord.com&type=TXT", "a b.com", "host\r\n", "", "../etc/passwd"):
            with self.assertRaises(ValueError):
                DoHResolver.validate_hostname(bad)

    def test_protected_system_processes_cannot_be_killed(self):
        self.assertTrue(is_safe_kill_target("Discord.exe"))
        self.assertTrue(is_safe_kill_target("chrome.exe"))
        for bad in ("explorer.exe", "csrss.exe", "lsass.exe", "svchost.exe", "*.exe", "a&calc.exe", r"C:\Discord.exe"):
            self.assertFalse(is_safe_kill_target(bad), f"Should reject {bad}")

    def test_shortcut_rejects_malicious_profile_id_and_uses_env_vars(self):
        with self.assertRaises(ValueError):
            create_desktop_shortcut("bad'; calc.exe; '", "App", r"C:\App\app.exe")

        with patch("src.core.win_system.subprocess.run") as mock_run:
            create_desktop_shortcut("abc123", "O'Brien's App", r"C:\Users\O'Brien\App.exe")
            self.assertTrue(mock_run.called)
            cmd = mock_run.call_args[0][0]
            env = mock_run.call_args[1]["env"]
            ps_script = cmd[-1]
            # PowerShell script must NOT contain raw user paths; must reference $env:
            self.assertNotIn("O'Brien", ps_script)
            self.assertIn("$env:VEYL_LNK_PATH", ps_script)
            self.assertEqual(env["VEYL_ICON"], r"C:\Users\O'Brien\App.exe,0")

    def test_recover_stale_proxy_cleans_dead_local_proxy(self):
        with patch("src.core.win_system.get_system_proxy", return_value=(1, "127.0.0.1:59998", "")), \
             patch("src.core.win_system._is_local_port_listening", return_value=False), \
             patch("src.core.win_system.reset_system_proxy") as mock_reset:
            self.assertTrue(recover_stale_proxy())
            mock_reset.assert_called_once()

        # Must NOT touch a non-local corporate proxy
        with patch("src.core.win_system.get_system_proxy", return_value=(1, "proxy.corp.local:8080", "")), \
             patch("src.core.win_system.reset_system_proxy") as mock_reset:
            self.assertFalse(recover_stale_proxy())
            mock_reset.assert_not_called()

    def test_update_checker_semver_and_url_validation(self):
        self.assertEqual(parse_version("v2.2.0"), (2, 2, 0))
        self.assertEqual(parse_version("2.1"), (2, 1, 0))
        self.assertTrue(is_newer_version("v2.2.0", "v2.2.1"))
        self.assertTrue(is_newer_version("v2.2.0", "v2.3.0"))
        self.assertTrue(is_newer_version("v2.2.0", "v3.0.0"))
        self.assertFalse(is_newer_version("v2.2.0", "v2.2.0"))
        self.assertFalse(is_newer_version("v2.2.0", "v2.1.9"))
        self.assertTrue(is_safe_release_url("https://github.com/YokeBone/Veyl/releases/tag/v2.3.0"))
        self.assertFalse(is_safe_release_url("https://evil.example.com/Veyl.exe"))
        self.assertFalse(is_safe_release_url("javascript:alert(1)"))

    def test_live_proxy_blocks_dl_ssrf_with_403(self):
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
            for url in (
                f"http://127.0.0.1:{port}/__dl__/169.254.169.254/latest/meta-data/",
                f"http://127.0.0.1:{port}/__dl__/192.168.1.1/admin",
                f"http://127.0.0.1:{port}/__dl__/evil-discord.com/file",
            ):
                code = subprocess.check_output(
                    ["curl.exe", "-s", "-o", "NUL", "-w", "%{http_code}", "--max-time", "5", url],
                    text=True,
                ).strip()
                self.assertEqual(code, "403", f"Expected 403 for {url}, got {code}")

            # Also verify CONNECT to 127.0.0.1 (proxy self-loop) is blocked with 403
            loop_res = subprocess.run(
                [
                    "curl.exe", "-s", "-o", "NUL", "-w", "%{http_connect}",
                    "-x", f"http://127.0.0.1:{port}", "--max-time", "5",
                    "https://127.0.0.1:443/",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(loop_res.returncode, 0)
            self.assertEqual(loop_res.stdout.strip(), "403")
        finally:
            stop.set()
            t.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
