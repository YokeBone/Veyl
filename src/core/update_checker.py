import json
import re
import urllib.request
from typing import NamedTuple

GITHUB_LATEST_RELEASE_API = "https://api.github.com/repos/YokeBone/Veyl/releases/latest"
ALLOWED_RELEASE_PREFIX = "https://github.com/YokeBone/Veyl/"
VERSION_RE = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


class UpdateInfo(NamedTuple):
    latest_tag: str
    release_url: str


def parse_version(tag: str) -> tuple[int, int, int]:
    """Parse semantic version tags like 'v2.2.0' or '2.1' into comparable integer tuples."""
    m = VERSION_RE.search(tag or "")
    if not m:
        return (0, 0, 0)
    major = int(m.group(1))
    minor = int(m.group(2))
    patch = int(m.group(3) or 0)
    return (major, minor, patch)


def is_newer_version(current_tag: str, latest_tag: str) -> bool:
    return parse_version(latest_tag) > parse_version(current_tag)


def is_safe_release_url(url: str) -> bool:
    return isinstance(url, str) and url.startswith(ALLOWED_RELEASE_PREFIX)


def check_for_update(current_version: str, timeout: float = 5.0) -> UpdateInfo | None:
    """
    Check GitHub Releases for a newer version of Veyl.
    Returns UpdateInfo if a newer version exists, otherwise None (fails silently if offline).
    """
    try:
        req = urllib.request.Request(
            GITHUB_LATEST_RELEASE_API,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"Veyl/{current_version}",
            },
        )
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=timeout) as resp:
            data = json.loads(resp.read(131072).decode("utf-8"))
        tag = str(data.get("tag_name") or "").strip()
        html_url = str(data.get("html_url") or "").strip()
        if not tag or not is_newer_version(current_version, tag):
            return None
        if not is_safe_release_url(html_url):
            html_url = ALLOWED_RELEASE_PREFIX + "releases/latest"
        return UpdateInfo(latest_tag=tag, release_url=html_url)
    except Exception:
        return None
