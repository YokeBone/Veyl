import glob
import json
import os
import re
import subprocess

from ..core.win_system import clean_all_discord_endpoints

SAFE_EXE_NAME_RE = re.compile(r"^[a-zA-Z0-9._ -]+\.exe$", re.IGNORECASE)
PROTECTED_SYSTEM_EXES = {
    "csrss.exe",
    "dwm.exe",
    "explorer.exe",
    "lsass.exe",
    "services.exe",
    "smss.exe",
    "svchost.exe",
    "system.exe",
    "wininit.exe",
    "winlogon.exe",
}

CHROMIUM_MARKERS = (
    "chrome_elf.dll",
    "libegl.dll",
    "libglesv2.dll",
    "ffmpeg.dll",
    "msedge_elf.dll",
    "resources\\app.asar",
    "resources\\electron.asar",
)


def detect_adapter(exe_path: str) -> str:
    """Auto-detect the best zero-admin launch adapter for any Windows .exe."""
    name = os.path.basename(exe_path).lower()
    folder = os.path.dirname(exe_path)

    if name in ("discord.exe", "discordptb.exe", "discordcanary.exe"):
        return "discord"
    if name in ("firefox.exe", "librewolf.exe", "waterfox.exe", "zen.exe"):
        return "firefox"
    if any(
        k in name
        for k in ("chrome", "msedge", "brave", "opera", "vivaldi", "spotify", "slack", "code.exe", "whatsapp", "notion", "figma")
    ):
        return "chromium"

    for marker in CHROMIUM_MARKERS:
        if os.path.exists(os.path.join(folder, marker)):
            return "chromium"
    if os.path.exists(os.path.join(folder, "omni.ja")):
        return "firefox"
    return "generic_env"


def find_default_discord() -> str | None:
    local = os.environ.get("LOCALAPPDATA", "")
    for folder, exe_name in (
        ("Discord", "Discord.exe"),
        ("DiscordPTB", "DiscordPTB.exe"),
        ("DiscordCanary", "DiscordCanary.exe"),
    ):
        dirs = sorted(glob.glob(os.path.join(local, folder, "app-*")), reverse=True)
        for d in dirs:
            exe = os.path.join(d, exe_name)
            if os.path.isfile(exe):
                return exe
    return None


def _set_discord_endpoint(exe_path: str, endpoint: str | None):
    appdata = os.environ.get("APPDATA", "")
    low = os.path.basename(exe_path).lower()
    folder = "discordptb" if "ptb" in low else ("discordcanary" if "canary" in low else "discord")
    spath = os.path.join(appdata, folder, "settings.json")
    try:
        os.makedirs(os.path.dirname(spath), exist_ok=True)
        data = {}
        if os.path.isfile(spath):
            with open(spath, "r", encoding="utf-8") as f:
                data = json.load(f)
        if endpoint:
            data["NEW_UPDATE_ENDPOINT"] = endpoint
        else:
            data.pop("NEW_UPDATE_ENDPOINT", None)
        with open(spath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def _prepare_firefox_profile(port: int) -> str:
    prof_dir = os.path.join(os.environ.get("APPDATA", ""), "AppZeroVPN", "firefox-profile")
    os.makedirs(prof_dir, exist_ok=True)
    user_js = os.path.join(prof_dir, "user.js")
    content = (
        'user_pref("network.proxy.type", 1);\n'
        'user_pref("network.proxy.http", "127.0.0.1");\n'
        f'user_pref("network.proxy.http_port", {port});\n'
        'user_pref("network.proxy.ssl", "127.0.0.1");\n'
        f'user_pref("network.proxy.ssl_port", {port});\n'
        'user_pref("network.proxy.socks", "127.0.0.1");\n'
        f'user_pref("network.proxy.socks_port", {port});\n'
        'user_pref("network.proxy.socks_version", 5);\n'
        'user_pref("network.proxy.socks_remote_dns", true);\n'
        'user_pref("network.http.http3.enable", false);\n'
    )
    with open(user_js, "w", encoding="utf-8") as f:
        f.write(content)
    return prof_dir


def is_process_running(exe_name: str) -> bool:
    try:
        out = subprocess.check_output(
            ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/NH"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=5,
        ).decode("utf-8", errors="ignore")
        return exe_name.lower() in out.lower()
    except Exception:
        return False


def is_safe_kill_target(exe_name: str) -> bool:
    base = os.path.basename(exe_name).strip()
    if base != exe_name.strip():
        return False
    if not SAFE_EXE_NAME_RE.match(base):
        return False
    if base.lower() in PROTECTED_SYSTEM_EXES:
        return False
    return True


def kill_process(exe_name: str):
    if not is_safe_kill_target(exe_name):
        return
    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", exe_name.strip()],
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=5,
            check=False,
        )
    except Exception:
        pass


def launch_app_with_proxy(
    exe_path: str,
    adapter: str,
    port: int,
    extra_args: list[str] | None = None,
) -> subprocess.Popen:
    """Launch the selected .exe routed through our local Zero-VPN proxy."""
    env = os.environ.copy()
    proxy_http = f"http://127.0.0.1:{port}"
    proxy_socks = f"socks5h://127.0.0.1:{port}"
    env["HTTP_PROXY"] = proxy_http
    env["HTTPS_PROXY"] = proxy_http
    env["http_proxy"] = proxy_http
    env["https_proxy"] = proxy_http
    env["ALL_PROXY"] = proxy_socks
    env["all_proxy"] = proxy_socks
    env["NO_PROXY"] = "localhost,127.0.0.1"

    args = [exe_path]
    if extra_args:
        args.extend(extra_args)

    if adapter == "discord":
        _set_discord_endpoint(exe_path, f"http://127.0.0.1:{port}/__updates__/")
        args.extend([f"--proxy-server={proxy_http}", "--disable-quic"])
    elif adapter == "chromium":
        args.extend([f"--proxy-server={proxy_http}", "--disable-quic"])
    elif adapter == "firefox":
        prof_dir = _prepare_firefox_profile(port)
        args.extend(["-no-remote", "-profile", prof_dir])
    else:
        # generic_env uses process-scoped proxy environment variables
        pass

    return subprocess.Popen(args, env=env, close_fds=True)


def cleanup_adapter_artifacts():
    clean_all_discord_endpoints()
