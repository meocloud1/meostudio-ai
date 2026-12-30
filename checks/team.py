"""End-to-end check using temporary accounts, a database and two isolated sessions."""

import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from playwright.sync_api import sync_playwright


def exercise(browser, address, users):
    def login(name):
        page = browser.new_page(
            http_credentials={"username": name, "password": users[name]}
        )
        page.set_default_timeout(10000)
        page.on("dialog", lambda dialog: dialog.accept("Winter sky"))
        page.goto(address)
        page.click("#flows")
        page.click("#team")
        page.wait_for_selector('#account:text("Signed in")')
        return page

    owner = login("Ali")
    owner.click("#newTeam")
    owner.wait_for_selector('#teamStatus:text("Shared revision 1")')
    peer = login("Bea")
    peer.click("#pull")
    peer.locator("article textarea").first.fill("Moonrise above the mountains")
    peer.click("#team")
    peer.click("#updateTeam")
    peer.wait_for_selector('#teamStatus:text("Shared revision 2")')
    peer.fill("#message", "Try a longer exposure.")
    peer.click("#comment")
    peer.wait_for_selector("#thread p")
    owner.click("#updateTeam")
    owner.wait_for_selector('#teamStatus:text("teammate")')
    owner.click("#refreshTeam")
    owner.wait_for_selector('#thread p:text("longer exposure")')
    if "--capture" in sys.argv:
        owner.screenshot(path="collaboration.png")
    owner.click("#pull")
    assert (
        owner.locator("article textarea").first.input_value()
        == "Moonrise above the mountains"
    )


with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    accounts = {name: secrets.token_urlsafe(24) for name in ("Ali", "Bea")}
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    address = f"http://127.0.0.1:{port}"
    env = dict(
        os.environ,
        MEO_USERS=json.dumps(accounts),
        MEO_DB=str(Path(folder) / "check.db"),
    )
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "app:app",
            "--port",
            str(port),
            "--log-level",
            "error",
        ],
        env=env,
    )
    try:
        with httpx.Client(trust_env=False) as client:
            for attempt in range(100):
                try:
                    if client.get(address).status_code == 401:
                        break
                except httpx.ConnectError:
                    pass
                time.sleep(0.1)
            else:
                raise RuntimeError("No authenticated test server")
        with pw.chromium.launch(executable_path=shutil.which("chromium")) as browser:
            exercise(browser, address, accounts)
        print("Team check passed")
    finally:
        proc.terminate()
        proc.wait(timeout=10)
