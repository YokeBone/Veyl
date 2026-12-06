import json
import re
import socket
import threading
import time
import urllib.parse
import urllib.request

DEFAULT_FALLBACK_IPS = {
    "discord.com": "162.159.135.232",
    "gateway.discord.gg": "162.159.130.234",
    "cdn.discordapp.com": "162.159.129.233",
    "media.discordapp.net": "162.159.130.232",
    "images-ext-1.discordapp.net": "162.159.129.232",
    "images-ext-2.discordapp.net": "162.159.130.232",
    "updates.discord.com": "162.159.138.232",
    "stable.dl2.discordapp.net": "34.126.226.51",
}

DOH_ENDPOINTS = (
    ("https://1.1.1.1/dns-query?name={host}&type=A", {"accept": "application/dns-json"}),
    ("https://8.8.8.8/resolve?name={host}&type=A", {"accept": "application/dns-json"}),
)

VALID_HOST_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$")


class DoHResolver:
    """Thread-safe encrypted DNS-over-HTTPS resolver using literal IPs (bypasses ISP DNS)."""

    def __init__(self, timeout: float = 4.0):
        self._timeout = timeout
        self._cache: dict[str, tuple[str, float]] = {}
        self._lock = threading.Lock()
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @staticmethod
    def _is_ipv4(host: str) -> bool:
        try:
            socket.inet_aton(host)
            return True
        except OSError:
            return False

    @staticmethod
    def validate_hostname(host: str) -> str:
        if any(c in host for c in ("\r", "\n", "\x00", "\t")):
            raise ValueError(f"Control characters in hostname: {host!r}")
        cleaned = host.strip().lower().rstrip(".")
        if not cleaned or len(cleaned) > 253:
            raise ValueError(f"Invalid hostname length: {host!r}")
        if DoHResolver._is_ipv4(cleaned):
            return cleaned
        if not VALID_HOST_RE.match(cleaned):
            raise ValueError(f"Invalid hostname characters: {host!r}")
        return cleaned

    def resolve(self, host: str) -> str:
        host = self.validate_hostname(host)
        if self._is_ipv4(host):
            return host

        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(host)
            if cached and cached[1] > now:
                return cached[0]

        safe_host = urllib.parse.quote(host, safe="")
        for template, headers in DOH_ENDPOINTS:
            try:
                req = urllib.request.Request(template.format(host=safe_host), headers=headers)
                with self._opener.open(req, timeout=self._timeout) as resp:
                    data = json.loads(resp.read(65536).decode("utf-8"))
                    for ans in data.get("Answer", []):
                        if ans.get("type") == 1 and ans.get("data"):
                            ip = str(ans["data"]).strip()
                            if not self._is_ipv4(ip):
                                continue
                            ttl = max(60, min(3600, int(ans.get("TTL", 300))))
                            with self._lock:
                                self._cache[host] = (ip, time.monotonic() + ttl)
                            return ip
            except Exception:
                continue

        if host in DEFAULT_FALLBACK_IPS:
            return DEFAULT_FALLBACK_IPS[host]

        ip = socket.gethostbyname(host)
        with self._lock:
            self._cache[host] = (ip, time.monotonic() + 60)
        return ip
