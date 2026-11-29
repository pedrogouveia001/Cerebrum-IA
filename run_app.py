"""Launcher local do Cerebrum-IA: sobe o FastAPI e abre o Chrome em modo aplicativo (--app)."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HOST = os.environ.get("CEREBRUM_HOST", "127.0.0.1")  # /api/pdf serves local files: keep it off the LAN by default
PORT = 8765
URL = f"http://127.0.0.1:{PORT}/"
PROJECT_ROOT = Path(__file__).resolve().parent


def _setup_stdio_for_pythonw() -> None:
    if sys.stdout is None or sys.stderr is None:
        log_file = open(PROJECT_ROOT / "cerebrum_app.log", "a", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file


def _is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def _find_chrome() -> str | None:
    for candidate in (
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def _open_app_window(wait_for_server: bool = True) -> None:
    if wait_for_server:
        for _ in range(30):
            if _is_port_open("127.0.0.1", PORT):
                break
            time.sleep(0.2)
    browser = _find_chrome()
    if browser:
        subprocess.Popen([browser, f"--app={URL}"])
    else:
        webbrowser.open(URL)


def main() -> None:
    _setup_stdio_for_pythonw()
    server_only = "--server-only" in sys.argv
    if _is_port_open("127.0.0.1", PORT):
        if not server_only:
            _open_app_window(wait_for_server=False)
        return

    import uvicorn
    from cerebrum.server import app

    if not server_only:
        threading.Thread(target=_open_app_window, kwargs={"wait_for_server": True}, daemon=True).start()
    uvicorn.run(app, host=HOST, port=PORT, log_config=None)


if __name__ == "__main__":
    main()
