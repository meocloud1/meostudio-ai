import shutil, sys, tempfile
from pathlib import Path

temp = tempfile.TemporaryDirectory()
folder = Path(temp.name)
capture = "--capture" in sys.argv
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=shutil.which("chromium"))
    t = b.new_page(viewport=dict(width=1320, height=990))
    t.set_default_timeout(5000)
    errors = []
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.on("dialog", lambda d: d.accept("Night train"))
    t.goto("http://127.0.0.1:8787")
    t.click("#flows")
    t.wait_for_selector("article")
    t.click("#execute")
    t.wait_for_selector('#notice:text("Completed 3")')
    t.click("#market")
    t.locator("#entries button").first.click()
    t.click("#dismiss")
    t.select_option("#types", "film")
    t.click("#append")
    t.click("#execute")
    t.wait_for_selector('#log p:text("halation")')
    with t.expect_download() as download:
        t.click("#downloadFlow")
    download.value.save_as(str(folder / "flow.json"))
    t.click("#add")
    t.set_input_files("#jsonFile", str(folder / "flow.json"))
    t.wait_for_selector("article:nth-of-type(4)")
    t.reload()
    t.click("#flows")
    t.wait_for_selector("article:nth-of-type(4)")
    t.click("#templates")
    t.locator("#entries button").nth(1).click()
    t.wait_for_selector("article:nth-of-type(5)")
    if capture:
        t.screenshot(path="workflow.png", full_page=True)
    t.route("**/agent", lambda r: r.fulfill(json={"text": "agent output"}))
    t.route("**/create", lambda r: r.fulfill(body=b"mock", content_type="audio/wav"))
    t.click("#execute")
    t.wait_for_selector('#notice:text("Completed 5")')
    t.click("#library")
    t.wait_for_selector("#images .card:nth-child(2)")
    t.click("#flows")
    t.set_viewport_size(dict(width=360, height=760))
    assert t.evaluate("document.documentElement.scrollWidth") <= 360
    assert not errors, errors
    print("Workflow test passed")
