import asyncio
import atexit
import os
import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

from ..adapters.launcher import (
    cleanup_adapter_artifacts,
    is_process_running,
    kill_process,
    launch_app_with_proxy,
)
from ..core.doh_resolver import DoHResolver
from ..core.unified_proxy import UnifiedZeroVPNProxy, probe_best_strategy
from ..core.update_checker import UpdateInfo, check_for_update
from ..core.win_system import (
    clean_all_discord_endpoints,
    create_desktop_shortcut,
    is_autostart_enabled,
    recover_stale_proxy,
    register_shutdown_cleanup,
    reset_system_proxy,
    set_autostart,
    set_system_proxy,
)
from ..i18n.translations import LANGUAGES, tr
from ..storage.config import (
    add_profile,
    default_config,
    load_config,
    remove_profile,
    save_config,
    wipe_config_dir,
)
from .animated_switch import AnimatedToggleSwitch

APP_VERSION = "v2.2.0"

BG = "#0B0F1A"
SIDEBAR = "#111626"
CARD = "#161B2E"
CARD_INNER = "#1E253D"
BORDER = "#26304D"
ACCENT = "#6366F1"
ACCENT_HOVER = "#4F46E5"
GREEN = "#16A34A"
GREEN_HOVER = "#15803D"
GREEN_BRIGHT = "#22C55E"
STOP_BG = "#E11D48"
STOP_HOVER = "#BE123C"
RED = "#DC2626"
RED_HOVER = "#B91C1C"
SLATE_BTN = "#2A3350"
SLATE_HOVER = "#384469"
TEXT = "#F8FAFC"
MUTED = "#94A3B8"


class AppZeroVPNWindow:
    def __init__(self, start_minimized: bool = False):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.cfg = load_config()
        self.lang = self.cfg.get("language", "en")
        self.whole_pc_active = False
        self.active_view = "apps"

        # Crash / unexpected reboot protection: clear any stale 127.0.0.1 proxy lock
        recover_stale_proxy()

        self.resolver = DoHResolver()
        self.strategy = "sni_split"
        self.proxy_port = 0
        self._stop_event = threading.Event()
        self._log_queue: queue.Queue[str] = queue.Queue()
        self._log_entries: list[tuple[str, str | None, dict, str | None]] = []
        self._running_map: dict[str, bool] = {}
        self._running_lock = threading.Lock()
        self._lang_buttons: dict[str, ctk.CTkButton] = {}
        self._update_info: UpdateInfo | None = None
        self._update_queue: queue.Queue[UpdateInfo] = queue.Queue()

        self.root = ctk.CTk()
        self.root.geometry("920x650")
        self.root.minsize(820, 580)
        self.root.configure(fg_color=BG)
        self._try_set_icon()

        self._build_ui()
        self._start_proxy_engine()
        self._start_process_watcher()
        self._start_update_check()
        self.apply_language()
        self._switch_view("apps")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        atexit.register(self._safe_emergency_cleanup)
        register_shutdown_cleanup(self._safe_emergency_cleanup)

        if self.cfg.get("whole_pc_enabled") and self.proxy_port:
            self._set_whole_pc(True, sync_switch=True)

        if start_minimized:
            self.root.iconify()

        self.root.after(200, self._poll_updates)

    @staticmethod
    def _asset_path(filename: str) -> str:
        base = getattr(
            sys,
            "_MEIPASS",
            os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")),
        )
        return os.path.join(base, "assets", filename)

    def _try_set_icon(self):
        ico = self._asset_path("veyl.ico")
        if os.path.isfile(ico):
            try:
                self.root.iconbitmap(ico)
            except Exception:
                pass

    def _build_ui(self):
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        # === LEFT MODERN SIDEBAR ===
        self.sidebar = ctk.CTkFrame(
            self.root, width=228, fg_color=SIDEBAR, corner_radius=0
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Brand block
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(22, 18))

        self._logo_img = None
        logo_png = self._asset_path("veyl_logo.png")
        if os.path.isfile(logo_png):
            try:
                pil_img = Image.open(logo_png)
                self._logo_img = ctk.CTkImage(
                    light_image=pil_img, dark_image=pil_img, size=(40, 40)
                )
                ctk.CTkLabel(brand, image=self._logo_img, text="").pack(
                    side="left", padx=(0, 10)
                )
            except Exception:
                pass

        brand_text = ctk.CTkFrame(brand, fg_color="transparent")
        brand_text.pack(side="left", fill="x")

        ctk.CTkLabel(
            brand_text,
            text="Veyl",
            font=ctk.CTkFont(family="Segoe UI", size=21, weight="bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            brand_text,
            text=APP_VERSION,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#818CF8",
            anchor="w",
        ).pack(anchor="w")

        # Divider
        ctk.CTkFrame(self.sidebar, height=1, fg_color=BORDER).pack(
            fill="x", padx=16, pady=(0, 14)
        )

        # Sidebar Nav Buttons
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for view_key in ("apps", "settings", "logs"):
            btn = ctk.CTkButton(
                self.sidebar,
                text="",
                height=42,
                corner_radius=11,
                anchor="w",
                font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                fg_color="transparent",
                hover_color=CARD_INNER,
                text_color=MUTED,
                command=lambda v=view_key: self._switch_view(v),
            )
            btn.pack(fill="x", padx=14, pady=4)
            self.nav_buttons[view_key] = btn

        # Bottom Sidebar: Engine Status Pill + Big Red Reset Button
        sb_bottom = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        sb_bottom.pack(side="bottom", fill="x", padx=14, pady=(10, 18))

        status_box = ctk.CTkFrame(
            sb_bottom,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=12,
        )
        status_box.pack(fill="x", pady=(0, 12))

        self.lbl_status = ctk.CTkLabel(
            status_box,
            text="...",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=GREEN_BRIGHT,
            wraplength=178,
            justify="left",
        )
        self.lbl_status.pack(fill="x", padx=12, pady=10)

        self.btn_reset_all = ctk.CTkButton(
            sb_bottom,
            text="",
            height=44,
            corner_radius=12,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=RED,
            hover_color=RED_HOVER,
            text_color=TEXT,
            command=self._on_reset_all,
        )
        self.btn_reset_all.pack(fill="x")

        # === RIGHT MAIN CONTENT CONTAINER ===
        self.main_area = ctk.CTkFrame(self.root, fg_color=BG, corner_radius=0)
        self.main_area.grid(row=0, column=1, sticky="nsew", padx=24, pady=20)
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(2, weight=1)

        # Page Header (Clean title + circular '?' Help button)
        top_hdr = ctk.CTkFrame(self.main_area, fg_color="transparent")
        top_hdr.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        # Hidden Update Banner (row 1 — shown smoothly only when a newer GitHub release exists)
        self.update_banner = ctk.CTkFrame(
            self.main_area,
            fg_color="#1D264A",
            border_width=1,
            border_color=ACCENT,
            corner_radius=12,
        )
        ub_inner = ctk.CTkFrame(self.update_banner, fg_color="transparent")
        ub_inner.pack(fill="x", padx=14, pady=9)

        self.lbl_update_msg = ctk.CTkLabel(
            ub_inner,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_update_msg.pack(side="left", fill="x", expand=True)

        self.btn_update_download = ctk.CTkButton(
            ub_inner,
            text="",
            width=96,
            height=28,
            corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color=GREEN,
            hover_color=GREEN_HOVER,
            command=self._on_open_update_url,
        )
        self.btn_update_download.pack(side="left", padx=(8, 6))

        ctk.CTkButton(
            ub_inner,
            text="✕",
            width=28,
            height=28,
            corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            fg_color="transparent",
            hover_color=SLATE_BTN,
            text_color=MUTED,
            command=self._dismiss_update_banner,
        ).pack(side="left")

        self.lbl_page_title = ctk.CTkLabel(
            top_hdr,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=22, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_page_title.pack(side="left")

        self.btn_help = ctk.CTkButton(
            top_hdr,
            text="?",
            width=36,
            height=36,
            corner_radius=18,
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            fg_color=CARD,
            hover_color=ACCENT,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=self._open_help_dialog,
        )
        self.btn_help.pack(side="right")

        # Stacked View Frames
        self.views: dict[str, ctk.CTkFrame] = {}
        self._build_apps_view()
        self._build_settings_view()
        self._build_logs_view()

    def _build_apps_view(self):
        frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.views["apps"] = frame

        # Hero Card: Whole-PC Mode with Smooth Animated Pill Toggle Switch
        pc_card = ctk.CTkFrame(
            frame,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=16,
        )
        pc_card.pack(fill="x", pady=(0, 18))

        pc_row = ctk.CTkFrame(pc_card, fg_color="transparent")
        pc_row.pack(fill="x", padx=18, pady=16)

        pc_left = ctk.CTkFrame(pc_row, fg_color="transparent")
        pc_left.pack(side="left", fill="x", expand=True, padx=(0, 16))

        self.lbl_whole_pc_title = ctk.CTkLabel(
            pc_left,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_whole_pc_title.pack(anchor="w")

        self.lbl_whole_pc_desc = ctk.CTkLabel(
            pc_left,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=MUTED,
            anchor="w",
            justify="left",
            wraplength=460,
        )
        self.lbl_whole_pc_desc.pack(anchor="w", pady=(4, 0))

        pc_right = ctk.CTkFrame(pc_row, fg_color="transparent")
        pc_right.pack(side="right")

        self.lbl_whole_pc_state = ctk.CTkLabel(
            pc_right,
            text="KAPALI",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color=MUTED,
            width=68,
            anchor="e",
        )
        self.lbl_whole_pc_state.pack(side="left", padx=(0, 10))

        self.whole_pc_switch = AnimatedToggleSwitch(
            pc_right,
            width=62,
            height=32,
            bg_color=CARD,
            initial=False,
            command=self._on_whole_pc_switch,
        )
        self.whole_pc_switch.pack(side="left")

        # Saved Apps Header Row
        apps_hdr = ctk.CTkFrame(frame, fg_color="transparent")
        apps_hdr.pack(fill="x", pady=(0, 10))

        self.lbl_apps_header = ctk.CTkLabel(
            apps_hdr,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_apps_header.pack(side="left")

        self.btn_add_app = ctk.CTkButton(
            apps_hdr,
            text="",
            height=36,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            command=self._on_add_app,
        )
        self.btn_add_app.pack(side="right")

        # Scrollable Apps List
        self.apps_scroll = ctk.CTkScrollableFrame(
            frame,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=16,
            scrollbar_button_color=SLATE_BTN,
            scrollbar_button_hover_color=SLATE_HOVER,
        )
        self.apps_scroll.pack(fill="both", expand=True)

    def _build_settings_view(self):
        frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.views["settings"] = frame

        # Auto-Start Card
        gen_card = ctk.CTkFrame(
            frame,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=16,
        )
        gen_card.pack(fill="x", pady=(0, 16))

        self.lbl_settings_general = ctk.CTkLabel(
            gen_card,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_settings_general.pack(fill="x", padx=18, pady=(14, 8))

        self.autostart_var = tk.BooleanVar(value=is_autostart_enabled())
        self.chk_autostart = ctk.CTkCheckBox(
            gen_card,
            text="",
            variable=self.autostart_var,
            command=self._on_toggle_autostart,
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=TEXT,
            fg_color=GREEN_BRIGHT,
            hover_color=GREEN,
            border_color=BORDER,
            corner_radius=6,
        )
        self.chk_autostart.pack(anchor="w", padx=18, pady=(0, 16))

        # 10-Language Live List Card
        lang_card = ctk.CTkFrame(
            frame,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=16,
        )
        lang_card.pack(fill="both", expand=True)

        self.lbl_settings_lang = ctk.CTkLabel(
            lang_card,
            text="",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.lbl_settings_lang.pack(fill="x", padx=18, pady=(14, 10))

        lang_scroll = ctk.CTkScrollableFrame(
            lang_card,
            fg_color="transparent",
            scrollbar_button_color=SLATE_BTN,
            scrollbar_button_hover_color=SLATE_HOVER,
        )
        lang_scroll.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for code, label in LANGUAGES:
            btn = ctk.CTkButton(
                lang_scroll,
                text=f"  {label}   ({code.upper()})",
                height=38,
                corner_radius=10,
                anchor="w",
                font=ctk.CTkFont(family="Segoe UI", size=13),
                fg_color=CARD_INNER,
                hover_color=SLATE_HOVER,
                text_color=TEXT,
                command=lambda c=code: self._on_select_language(c),
            )
            btn.pack(fill="x", padx=4, pady=3)
            self._lang_buttons[code] = btn

    def _build_logs_view(self):
        frame = ctk.CTkFrame(self.main_area, fg_color="transparent")
        self.views["logs"] = frame

        top = ctk.CTkFrame(frame, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))

        self.btn_clear_log = ctk.CTkButton(
            top,
            text="",
            height=34,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color=SLATE_BTN,
            hover_color=SLATE_HOVER,
            command=self._clear_log,
        )
        self.btn_clear_log.pack(side="right")

        self.txt_log = ctk.CTkTextbox(
            frame,
            fg_color=CARD,
            border_width=1,
            border_color=BORDER,
            corner_radius=14,
            text_color="#CBD5E1",
            font=ctk.CTkFont(family="Consolas", size=12),
            state="disabled",
            wrap="word",
        )
        self.txt_log.pack(fill="both", expand=True)

    def _switch_view(self, view_key: str):
        self.active_view = view_key
        for k, f in self.views.items():
            if k == view_key:
                f.grid(row=2, column=0, sticky="nsew")
            else:
                f.grid_forget()

        for k, btn in self.nav_buttons.items():
            if k == view_key:
                btn.configure(fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color=TEXT)
            else:
                btn.configure(fg_color="transparent", hover_color=CARD_INNER, text_color=MUTED)

        self._update_page_title()

    def _update_page_title(self):
        key_map = {"apps": "tab_apps", "settings": "tab_settings", "logs": "tab_logs"}
        self.lbl_page_title.configure(text=tr(self.lang, key_map[self.active_view]))

    def _start_proxy_engine(self):
        self.strategy = probe_best_strategy(self.resolver, test_host="discord.com")
        ready = threading.Event()
        port_box: dict[str, int] = {}

        def _on_proxy_event(msg: str):
            ts = time.strftime("%H:%M:%S")
            self._log_queue.put(f"[{ts}] {msg}")

        def _run():
            async def _serve():
                srv = UnifiedZeroVPNProxy(
                    host="127.0.0.1",
                    port=18080,
                    strategy=self.strategy,
                    resolver=self.resolver,
                    on_event=_on_proxy_event,
                )
                port_box["port"] = await srv.start()
                ready.set()
                try:
                    while not self._stop_event.is_set():
                        await asyncio.sleep(0.4)
                finally:
                    await srv.stop()

            try:
                asyncio.run(_serve())
            except Exception as exc:
                self._log_queue.put(f"[ERROR] {exc}")
                ready.set()

        self._proxy_thread = threading.Thread(target=_run, daemon=True)
        self._proxy_thread.start()
        ready.wait(timeout=5)
        self.proxy_port = port_box.get("port", 0)
        if self.proxy_port:
            self._log_key("log_ready", port=self.proxy_port, strategy=self.strategy)

    def _start_process_watcher(self):
        self._last_rendered_running: dict[str, bool] = {}

        def _watch():
            while not self._stop_event.is_set():
                profiles = list(self.cfg.get("profiles", []))
                snap: dict[str, bool] = {}
                for p in profiles:
                    exe = os.path.basename(p.get("exe_path", ""))
                    if exe:
                        snap[p["id"]] = is_process_running(exe)
                with self._running_lock:
                    self._running_map = snap
                for _ in range(25):
                    if self._stop_event.is_set():
                        break
                    time.sleep(0.1)

        threading.Thread(target=_watch, daemon=True).start()

    def _start_update_check(self):
        def _check():
            time.sleep(1.5)
            if self._stop_event.is_set():
                return
            info = check_for_update(APP_VERSION)
            if info is not None:
                self._update_queue.put(info)

        threading.Thread(target=_check, daemon=True).start()

    def _show_update_banner(self, info: UpdateInfo):
        self._update_info = info
        self._refresh_update_banner_text()
        self.update_banner.grid(row=1, column=0, sticky="ew", pady=(0, 12))

    def _refresh_update_banner_text(self):
        if self._update_info is not None:
            self.lbl_update_msg.configure(
                text=tr(self.lang, "update_available", version=self._update_info.latest_tag)
            )
            self.btn_update_download.configure(text=tr(self.lang, "btn_download_update"))

    def _on_open_update_url(self):
        if self._update_info is not None:
            webbrowser.open(self._update_info.release_url)

    def _dismiss_update_banner(self):
        self.update_banner.grid_forget()
        self._update_info = None

    def _poll_updates(self):
        try:
            while True:
                line = self._log_queue.get_nowait()
                self._log_raw(line)
        except queue.Empty:
            pass

        try:
            while True:
                info = self._update_queue.get_nowait()
                self._show_update_banner(info)
        except queue.Empty:
            pass

        with self._running_lock:
            cur_snap = dict(self._running_map)
        if cur_snap != self._last_rendered_running:
            self._last_rendered_running = cur_snap
            self._render_profiles()

        if not self._stop_event.is_set():
            self.root.after(250, self._poll_updates)

    def _format_log_entry(self, entry: tuple[str, str | None, dict, str | None]) -> str:
        ts, key, kwargs, raw = entry
        if key is not None:
            return f"[{ts}] {tr(self.lang, key, **kwargs)}"
        return raw or ""

    def _log_key(self, key: str, **kwargs):
        ts = time.strftime("%H:%M:%S")
        entry = (ts, key, kwargs, None)
        self._log_entries.append(entry)
        self._append_log_line(self._format_log_entry(entry))

    def _log_raw(self, raw_line: str):
        entry = ("", None, {}, raw_line)
        self._log_entries.append(entry)
        self._append_log_line(raw_line)

    def _append_log_line(self, line: str):
        self.txt_log.configure(state="normal")
        self.txt_log.insert("end", line + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _rerender_logs(self):
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        for entry in self._log_entries:
            self.txt_log.insert("end", self._format_log_entry(entry) + "\n")
        self.txt_log.see("end")
        self.txt_log.configure(state="disabled")

    def _clear_log(self):
        self._log_entries.clear()
        self.txt_log.configure(state="normal")
        self.txt_log.delete("1.0", "end")
        self.txt_log.configure(state="disabled")

    def _open_help_dialog(self):
        dlg = ctk.CTkToplevel(self.root)
        dlg.title(tr(self.lang, "help_title"))
        dlg.geometry("520x420")
        dlg.resizable(False, False)
        dlg.configure(fg_color=BG)
        dlg.transient(self.root)
        dlg.grab_set()
        ico = self._asset_path("veyl.ico")
        if os.path.isfile(ico):
            try:
                dlg.after(150, lambda: dlg.iconbitmap(ico))
            except Exception:
                pass

        card = ctk.CTkFrame(
            dlg, fg_color=CARD, border_width=1, border_color=BORDER, corner_radius=16
        )
        card.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(
            card,
            text=tr(self.lang, "help_title"),
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(fill="x", padx=20, pady=(18, 10))

        body = ctk.CTkTextbox(
            card,
            fg_color="transparent",
            text_color="#CBD5E1",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            wrap="word",
            border_width=0,
        )
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        body.insert("1.0", tr(self.lang, "help_body"))
        body.configure(state="disabled")

        ctk.CTkButton(
            card,
            text=tr(self.lang, "help_close"),
            height=38,
            corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            command=dlg.destroy,
        ).pack(fill="x", padx=20, pady=(0, 18))

    def apply_language(self):
        """Instantly update every UI string AND existing logs without restarting."""
        L = self.lang
        self.root.title(tr(L, "app_title"))
        self._update_page_title()

        self.nav_buttons["apps"].configure(text=f"   {tr(L, 'tab_apps')}")
        self.nav_buttons["settings"].configure(text=f"   {tr(L, 'tab_settings')}")
        self.nav_buttons["logs"].configure(text=f"   {tr(L, 'tab_logs')}")

        if self.proxy_port:
            self.lbl_status.configure(
                text=f"●  {tr(L, 'proxy_status_on', port=self.proxy_port, strategy=self.strategy)}",
                text_color=GREEN_BRIGHT,
            )
        else:
            self.lbl_status.configure(
                text=f"●  {tr(L, 'proxy_status_off')}", text_color="#F87171"
            )

        self.lbl_whole_pc_title.configure(text=tr(L, "whole_pc_title"))
        self.lbl_whole_pc_desc.configure(text=tr(L, "whole_pc_desc"))
        self._refresh_whole_pc_label()

        self.lbl_apps_header.configure(text=tr(L, "apps_header"))
        self.btn_add_app.configure(text=tr(L, "btn_add_app"))

        self.lbl_settings_general.configure(text=tr(L, "settings_general"))
        self.chk_autostart.configure(text=tr(L, "chk_autostart"))
        self.lbl_settings_lang.configure(text=tr(L, "settings_lang"))
        self._refresh_lang_buttons()

        self.btn_clear_log.configure(text=tr(L, "btn_clear_log"))
        self.btn_reset_all.configure(text=tr(L, "btn_reset_all"))

        self._render_profiles()
        self._rerender_logs()
        self._refresh_update_banner_text()

    def _refresh_whole_pc_label(self):
        if self.whole_pc_active:
            self.lbl_whole_pc_state.configure(
                text=tr(self.lang, "whole_pc_state_on"), text_color=GREEN_BRIGHT
            )
        else:
            self.lbl_whole_pc_state.configure(
                text=tr(self.lang, "whole_pc_state_off"), text_color=MUTED
            )

    def _refresh_lang_buttons(self):
        for code, label in LANGUAGES:
            btn = self._lang_buttons[code]
            if code == self.lang:
                btn.configure(
                    text=f"  ✓  {label}   ({code.upper()})",
                    fg_color=ACCENT,
                    hover_color=ACCENT_HOVER,
                    text_color=TEXT,
                )
            else:
                btn.configure(
                    text=f"      {label}   ({code.upper()})",
                    fg_color=CARD_INNER,
                    hover_color=SLATE_HOVER,
                    text_color=MUTED,
                )

    def _render_profiles(self):
        for w in self.apps_scroll.winfo_children():
            w.destroy()

        profiles = self.cfg.get("profiles", [])
        if not profiles:
            ctk.CTkLabel(
                self.apps_scroll,
                text=tr(self.lang, "empty_apps"),
                font=ctk.CTkFont(family="Segoe UI", size=13),
                text_color=MUTED,
                justify="center",
            ).pack(pady=48, padx=20)
            return

        with self._running_lock:
            run_snap = dict(self._running_map)

        for prof in profiles:
            pid = prof["id"]
            running = run_snap.get(pid, False)

            card = ctk.CTkFrame(
                self.apps_scroll,
                fg_color=CARD_INNER,
                border_width=1,
                border_color=GREEN_BRIGHT if running else BORDER,
                corner_radius=13,
            )
            card.pack(fill="x", padx=6, pady=6)

            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=14, pady=12)

            # Left info column
            left = ctk.CTkFrame(inner, fg_color="transparent")
            left.pack(side="left", fill="x", expand=True)

            top_line = ctk.CTkFrame(left, fg_color="transparent")
            top_line.pack(fill="x")

            ctk.CTkLabel(
                top_line,
                text=prof.get("name", "App"),
                font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                text_color=TEXT,
            ).pack(side="left")

            adapter_key = f"adapter_{prof.get('adapter', 'generic_env')}"
            badge = ctk.CTkLabel(
                top_line,
                text=tr(self.lang, adapter_key),
                font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                fg_color=SIDEBAR,
                text_color="#93C5FD",
                corner_radius=6,
                padx=8,
                pady=2,
            )
            badge.pack(side="left", padx=(10, 6))

            status_txt = (
                f"● {tr(self.lang, 'status_running')}"
                if running
                else f"● {tr(self.lang, 'status_idle')}"
            )
            ctk.CTkLabel(
                top_line,
                text=status_txt,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                text_color=GREEN_BRIGHT if running else MUTED,
            ).pack(side="left", padx=(4, 0))

            raw_path = prof.get("exe_path", "")
            short_path = raw_path if len(raw_path) <= 56 else "..." + raw_path[-53:]
            ctk.CTkLabel(
                left,
                text=short_path,
                font=ctk.CTkFont(family="Segoe UI", size=11),
                text_color=MUTED,
                anchor="w",
            ).pack(anchor="w", pady=(3, 0))

            # Right action buttons: Başlat | Durdur | Kısayol | Sil
            right = ctk.CTkFrame(inner, fg_color="transparent")
            right.pack(side="right", padx=(10, 0))

            ctk.CTkButton(
                right,
                text=tr(self.lang, "btn_launch"),
                width=74,
                height=32,
                corner_radius=9,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                fg_color=GREEN,
                hover_color=GREEN_HOVER,
                command=lambda p=prof: self._on_launch_profile(p),
            ).pack(side="left", padx=(0, 6))

            ctk.CTkButton(
                right,
                text=tr(self.lang, "btn_stop"),
                width=74,
                height=32,
                corner_radius=9,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                fg_color=STOP_BG if running else SLATE_BTN,
                hover_color=STOP_HOVER,
                command=lambda p=prof: self._on_stop_profile(p),
            ).pack(side="left", padx=(0, 6))

            ctk.CTkButton(
                right,
                text=tr(self.lang, "btn_shortcut"),
                width=72,
                height=32,
                corner_radius=9,
                font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
                fg_color=ACCENT,
                hover_color=ACCENT_HOVER,
                command=lambda p=prof: self._on_create_shortcut(p),
            ).pack(side="left", padx=(0, 6))

            ctk.CTkButton(
                right,
                text="✕",
                width=32,
                height=32,
                corner_radius=9,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                fg_color=SLATE_BTN,
                hover_color=RED,
                command=lambda p_id=pid: self._on_remove_profile(p_id),
            ).pack(side="left")

    def _on_add_app(self):
        selected = filedialog.askopenfilename(
            parent=self.root,
            title=tr(self.lang, "pick_exe_title"),
            filetypes=[("Windows Executable", "*.exe")],
        )
        if not selected or not os.path.isfile(selected):
            return
        add_profile(self.cfg, selected)
        self._render_profiles()

    def _on_remove_profile(self, profile_id: str):
        remove_profile(self.cfg, profile_id)
        self._render_profiles()

    def _on_create_shortcut(self, prof: dict):
        exe_path = prof.get("exe_path", "")
        if not os.path.isfile(exe_path):
            messagebox.showerror(
                tr(self.lang, "file_missing_title"),
                tr(self.lang, "file_missing_msg", path=exe_path),
                parent=self.root,
            )
            return
        lnk = create_desktop_shortcut(prof["id"], prof["name"], exe_path)
        messagebox.showinfo(
            tr(self.lang, "shortcut_created_title"),
            tr(self.lang, "shortcut_created_msg", path=lnk),
            parent=self.root,
        )

    def _on_launch_profile(self, prof: dict):
        exe_path = prof.get("exe_path", "")
        if not os.path.isfile(exe_path):
            messagebox.showerror(
                tr(self.lang, "file_missing_title"),
                tr(self.lang, "file_missing_msg", path=exe_path),
                parent=self.root,
            )
            return

        exe_name = os.path.basename(exe_path)
        if is_process_running(exe_name):
            ans = messagebox.askyesno(
                tr(self.lang, "already_running_title"),
                tr(self.lang, "already_running_msg", name=prof.get("name", exe_name)),
                parent=self.root,
            )
            if not ans:
                return
            kill_process(exe_name)
            time.sleep(1.0)

        adapter = prof.get("adapter", "generic_env")
        launch_app_with_proxy(exe_path, adapter, self.proxy_port)
        with self._running_lock:
            self._running_map[prof["id"]] = True
        self._render_profiles()
        self._log_key(
            "log_launched", name=prof.get("name", exe_name), adapter=adapter
        )

    def _on_stop_profile(self, prof: dict):
        exe_path = prof.get("exe_path", "")
        exe_name = os.path.basename(exe_path)
        if exe_name:
            kill_process(exe_name)
        if prof.get("adapter") == "discord":
            kill_process("Update.exe")
            clean_all_discord_endpoints()
        with self._running_lock:
            self._running_map[prof["id"]] = False
        self._render_profiles()
        self._log_key("log_stopped", name=prof.get("name", exe_name))

    def _on_whole_pc_switch(self, new_state: bool):
        self._set_whole_pc(new_state, sync_switch=False)

    def _set_whole_pc(self, enabled: bool, sync_switch: bool = True):
        if enabled and not self.proxy_port:
            if sync_switch:
                self.whole_pc_switch.set(False, animate=False)
            return
        set_system_proxy(enabled, "127.0.0.1", self.proxy_port)
        self.whole_pc_active = enabled
        self.cfg["whole_pc_enabled"] = enabled
        save_config(self.cfg)
        if sync_switch:
            self.whole_pc_switch.set(enabled, animate=True)
        self._refresh_whole_pc_label()
        if enabled:
            self._log_key("log_whole_pc_on", port=self.proxy_port)
        else:
            self._log_key("log_whole_pc_off")

    def _on_toggle_autostart(self):
        set_autostart(bool(self.autostart_var.get()))

    def _on_select_language(self, code: str):
        if code != self.lang:
            self.lang = code
            self.cfg["language"] = code
            save_config(self.cfg)
            self.apply_language()

    def _on_reset_all(self):
        ok = messagebox.askyesno(
            tr(self.lang, "reset_confirm_title"),
            tr(self.lang, "reset_confirm_msg"),
            parent=self.root,
            icon="warning",
        )
        if not ok:
            return

        self.whole_pc_active = False
        self.whole_pc_switch.set(False, animate=True)
        reset_system_proxy()
        set_autostart(False)
        self.autostart_var.set(False)
        clean_all_discord_endpoints()

        cur_lang = self.lang
        wipe_config_dir()
        self.cfg = default_config()
        self.cfg["language"] = cur_lang
        save_config(self.cfg)

        self.apply_language()
        self._log_key("log_reset")
        messagebox.showinfo(
            tr(self.lang, "reset_done_title"),
            tr(self.lang, "reset_done_msg"),
            parent=self.root,
        )

    def _safe_emergency_cleanup(self):
        if self.whole_pc_active:
            reset_system_proxy()
            self.whole_pc_active = False
        cleanup_adapter_artifacts()

    def _on_close(self):
        self._safe_emergency_cleanup()
        self._stop_event.set()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
