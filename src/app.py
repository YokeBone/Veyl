import argparse
import asyncio
import atexit
import os
import sys
import threading
import time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.adapters.launcher import (
        cleanup_adapter_artifacts,
        is_process_running,
        kill_process,
        launch_app_with_proxy,
    )
    from src.core.doh_resolver import DoHResolver
    from src.core.unified_proxy import UnifiedZeroVPNProxy, probe_best_strategy
    from src.core.win_system import recover_stale_proxy
    from src.storage.config import load_config
    from src.ui.main_window import AppZeroVPNWindow
else:
    from .adapters.launcher import (
        cleanup_adapter_artifacts,
        is_process_running,
        kill_process,
        launch_app_with_proxy,
    )
    from .core.doh_resolver import DoHResolver
    from .core.unified_proxy import UnifiedZeroVPNProxy, probe_best_strategy
    from .core.win_system import recover_stale_proxy
    from .storage.config import load_config
    from .ui.main_window import AppZeroVPNWindow


def run_headless_launch(profile_id: str):
    """Silent 1-click launcher mode invoked by Desktop shortcuts (--launch <id>)."""
    cfg = load_config()
    prof = next((p for p in cfg.get("profiles", []) if p.get("id") == profile_id), None)
    if not prof or not os.path.isfile(prof.get("exe_path", "")):
        return

    exe_path = prof["exe_path"]
    exe_name = os.path.basename(exe_path)
    adapter = prof.get("adapter", "generic_env")

    if is_process_running(exe_name):
        kill_process(exe_name)
        time.sleep(1.0)

    resolver = DoHResolver()
    strategy = probe_best_strategy(resolver, test_host="discord.com")
    stop_event = threading.Event()
    ready = threading.Event()
    port_box: dict[str, int] = {}

    def _run():
        async def _serve():
            srv = UnifiedZeroVPNProxy(
                host="127.0.0.1", port=0, strategy=strategy, resolver=resolver
            )
            port_box["port"] = await srv.start()
            ready.set()
            try:
                while not stop_event.is_set():
                    await asyncio.sleep(0.5)
            finally:
                await srv.stop()

        asyncio.run(_serve())

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    ready.wait(timeout=5)
    port = port_box.get("port", 0)
    if not port:
        return

    atexit.register(cleanup_adapter_artifacts)
    launch_app_with_proxy(exe_path, adapter, port)

    time.sleep(5)
    while is_process_running(exe_name):
        time.sleep(4)

    cleanup_adapter_artifacts()
    stop_event.set()
    t.join(timeout=3)


def main():
    recover_stale_proxy()
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--launch", dest="launch_id", default=None)
    parser.add_argument("--autostart", action="store_true")
    args, _ = parser.parse_known_args()

    if args.launch_id:
        run_headless_launch(args.launch_id)
        return

    win = AppZeroVPNWindow(start_minimized=args.autostart)
    win.run()


if __name__ == "__main__":
    main()
