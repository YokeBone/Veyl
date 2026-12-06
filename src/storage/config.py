import json
import os
import shutil
import uuid

from ..adapters.launcher import detect_adapter, find_default_discord

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", ""), "Veyl")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


def default_config() -> dict:
    profiles = []
    discord_exe = find_default_discord()
    if discord_exe:
        profiles.append(
            {
                "id": "discord-default",
                "name": "Discord",
                "exe_path": discord_exe,
                "adapter": "discord",
            }
        )
    return {
        "language": "en",
        "whole_pc_enabled": False,
        "dpi_strategy": "auto",
        "profiles": profiles,
    }


def load_config() -> dict:
    cfg = default_config()
    if not os.path.isfile(CONFIG_FILE):
        save_config(cfg)
        return cfg
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            cfg.update(raw)
    except Exception:
        pass
    return cfg


def save_config(cfg: dict):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def add_profile(cfg: dict, exe_path: str, name: str | None = None) -> dict:
    exe_path = os.path.abspath(exe_path)
    app_name = name or os.path.splitext(os.path.basename(exe_path))[0]
    profile = {
        "id": str(uuid.uuid4())[:8],
        "name": app_name,
        "exe_path": exe_path,
        "adapter": detect_adapter(exe_path),
    }
    cfg.setdefault("profiles", []).append(profile)
    save_config(cfg)
    return profile


def remove_profile(cfg: dict, profile_id: str):
    cfg["profiles"] = [p for p in cfg.get("profiles", []) if p.get("id") != profile_id]
    save_config(cfg)


def wipe_config_dir():
    try:
        if os.path.isdir(CONFIG_DIR):
            shutil.rmtree(CONFIG_DIR, ignore_errors=True)
    except Exception:
        pass
