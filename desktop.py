"""Start a dedicated Chromium app window and private loopback server."""

import os
import uuid
import socket
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROFILE = Path.home() / ".meostudio"
PROFILE.mkdir(exist_ok=True)
os.chdir(ROOT)
os.environ.setdefault("MEO_DB", str(PROFILE / "team.db"))


def save_download(download):
    output = Path.home() / "Downloads" / "MeoStudio"
    output.mkdir(exist_ok=True, parents=True)
    name = Path(download.suggested_filename).name
    download.save_as(output / (uuid.uuid4().hex[:8] + "-" + name))


def main():
    host = "127.0.0.1"
    port = int(os.getenv("MEO_PORT", "8787"))
    with socket.socket() as sock:
        sock.bind((host, port))
        server = uvicorn.Server(
            uvicorn.Config("app:app", host=host, port=port, proxy_headers=False)
        )
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(200):
                if server.started:
                    break
                if not thread.is_alive():
                    raise RuntimeError("Studio startup failed")
                time.sleep(0.05)
            else:
                raise RuntimeError("Studio startup timed out")
            with sync_playwright() as pw:
                window = pw.chromium.launch_persistent_context(
                    str(PROFILE / "browser"),
                    headless=False,
                    no_viewport=True,
                    chromium_sandbox=True,
                    executable_path=os.getenv("MEO_CHROMIUM"),
                    ignore_default_args=["about:blank", "--enable-automation"],
                    args=[f"--app=http://{host}:{port}/", "--window-size=1360,920"],
                )
                for page in window.pages:
                    page.on("download", save_download)
                window.on("page", lambda page: page.on("download", save_download))
                window.wait_for_event("close", timeout=0)
        finally:
            server.should_exit = True
            thread.join(5)


if __name__ == "__main__":
    main()
