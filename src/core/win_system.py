import ctypes
import json
import os
import re
import socket
import subprocess
import sys
import winreg

INET_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "Veyl"
PROXY_BYPASS = "localhost;127.*;10.*;172.16.*;192.168.*;<local>"

INTERNET_OPTION_SETTINGS_CHANGED = 39
INTERNET_OPTION_REFRESH = 37

SAFE_PROFILE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")
_CTRL_HANDLER_REF = None


def notify_windows_proxy_changed():
    """Notify Windows / WinINET immediately so apps pick up proxy changes without restart."""
    try:
        wininet = ctypes.windll.wininet
        wininet.InternetSetOptionW(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
        wininet.InternetSetOptionW(0, INTERNET_OPTION_REFRESH, 0, 0)
    except Exception:
        pass


def get_system_proxy() -> tuple[int, str, str]:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, INET_REG_PATH, 0, winreg.KEY_READ) as k:
            try:
                enable, _ = winreg.QueryValueEx(k, "ProxyEnable")
            except FileNotFoundError:
                enable = 0
            try:
                server, _ = winreg.QueryValueEx(k, "ProxyServer")
            except FileNotFoundError:
                server = ""
            try:
                override, _ = winreg.QueryValueEx(k, "ProxyOverride")
            except FileNotFoundError:
                override = ""
            return int(enable), str(server), str(override)
    except Exception:
        return 0, "", ""


def set_system_proxy(enable: bool, host: str = "127.0.0.1", port: int = 18080):
    """Enable or disable HKCU system proxy (Whole-PC mode) safely with zero admin rights."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, INET_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as k:
            winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enable else 0)
            if enable:
                winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, f"{host}:{port}")
                winreg.SetValueEx(k, "ProxyOverride", 0, winreg.REG_SZ, PROXY_BYPASS)
        notify_windows_proxy_changed()
    except Exception:
        pass


def reset_system_proxy():
    """Disable Windows system proxy and clear local proxy server entry."""
    try:
        _, cur_server, _ = get_system_proxy()
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, INET_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as k:
            winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 0)
            if cur_server.lower().startswith(("127.0.0.1:", "localhost:")):
                winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, "")
        notify_windows_proxy_changed()
    except Exception:
        pass


def _is_local_port_listening(port: int) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.3)
            return s.connect_ex(("127.0.0.1", port)) == 0
    except OSError:
        return False


def recover_stale_proxy() -> bool:
    """
    Crash / unexpected reboot protection:
    If Windows ProxyEnable=1 is stuck pointing at a dead local 127.0.0.1:<port> proxy,
    disable and clear it immediately so the user is never left without internet.
    Returns True if a stale proxy entry was detected and cleaned.
    """
    enable, server, _ = get_system_proxy()
    if enable != 1 or not server:
        return False

    low = server.strip().lower()
    if not low.startswith(("127.0.0.1:", "localhost:")):
        return False

    try:
        port_str = low.rsplit(":", 1)[1].split(";", 1)[0]
        port = int(port_str)
    except (ValueError, IndexError):
        reset_system_proxy()
        return True

    if not _is_local_port_listening(port):
        reset_system_proxy()
        return True
    return False


def register_shutdown_cleanup(callback):
    """Ensure Windows logoff/shutdown cleanly invokes proxy cleanup."""
    global _CTRL_HANDLER_REF
    try:
        handler_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)

        def _handler(ctrl_type: int) -> bool:
            # CTRL_C(0), CTRL_BREAK(1), CTRL_CLOSE(2), CTRL_LOGOFF(5), CTRL_SHUTDOWN(6)
            if ctrl_type in (0, 1, 2, 5, 6):
                try:
                    callback()
                except Exception:
                    pass
            return False

        _CTRL_HANDLER_REF = handler_type(_handler)
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_CTRL_HANDLER_REF, True)
    except Exception:
        pass


def get_autostart_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --autostart'
    app_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))
    pyw = sys.executable.replace("python.exe", "pythonw.exe")
    if not os.path.isfile(pyw):
        pyw = sys.executable
    return f'"{pyw}" "{app_py}" --autostart'


def is_autostart_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_READ) as k:
            val, _ = winreg.QueryValueEx(k, RUN_VALUE_NAME)
            return bool(val)
    except Exception:
        return False


def set_autostart(enabled: bool):
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as k:
            if enabled:
                winreg.SetValueEx(k, RUN_VALUE_NAME, 0, winreg.REG_SZ, get_autostart_command())
            else:
                try:
                    winreg.DeleteValue(k, RUN_VALUE_NAME)
                except FileNotFoundError:
                    pass
    except Exception:
        pass


def clean_all_discord_endpoints():
    """Remove NEW_UPDATE_ENDPOINT from Discord / PTB / Canary settings.json if present."""
    appdata = os.environ.get("APPDATA", "")
    for folder in ("discord", "discordptb", "discordcanary"):
        spath = os.path.join(appdata, folder, "settings.json")
        if not os.path.isfile(spath):
            continue
        try:
            with open(spath, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "NEW_UPDATE_ENDPOINT" in data:
                data.pop("NEW_UPDATE_ENDPOINT", None)
                with open(spath, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
        except Exception:
            pass


def create_desktop_shortcut(profile_id: str, app_name: str, target_exe: str) -> str:
    """
    Create a 1-click Desktop .lnk shortcut safely using environment variables
    (zero string interpolation -> immune to single quotes and PowerShell injection).
    """
    if not SAFE_PROFILE_ID_RE.match(profile_id):
        raise ValueError(f"Invalid profile_id: {profile_id!r}")

    desktop = os.path.join(os.environ.get("USERPROFILE", ""), "OneDrive", "Desktop")
    if not os.path.isdir(desktop):
        desktop = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")
    safe_name = "".join(c for c in app_name if c not in r'\/:*?"<>|').strip() or "App"
    lnk_path = os.path.join(desktop, f"{safe_name} (Veyl).lnk")

    if getattr(sys, "frozen", False):
        launcher = sys.executable
        args = f'--launch "{profile_id}"'
    else:
        launcher = sys.executable.replace("python.exe", "pythonw.exe")
        if not os.path.isfile(launcher):
            launcher = sys.executable
        app_py = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "app.py"))
        args = f'"{app_py}" --launch "{profile_id}"'

    env = os.environ.copy()
    env["VEYL_LNK_PATH"] = lnk_path
    env["VEYL_TARGET"] = launcher
    env["VEYL_ARGS"] = args
    env["VEYL_ICON"] = f"{target_exe},0"

    ps_script = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$sc = $ws.CreateShortcut($env:VEYL_LNK_PATH); "
        "$sc.TargetPath = $env:VEYL_TARGET; "
        "$sc.Arguments = $env:VEYL_ARGS; "
        "$sc.IconLocation = $env:VEYL_ICON; "
        "$sc.Save()"
    )
    subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        env=env,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
        timeout=10,
    )
    return lnk_path
