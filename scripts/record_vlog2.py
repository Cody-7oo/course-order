"""Second capture: complete a task, review audit log, export the list."""
import sys, pathlib, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

out = pathlib.Path(r"D:\spider\数据库作业\course-order\output\vlog\raw")

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9223")
    ctx = b.new_context(
        viewport={"width": 1280, "height": 720},
        record_video_dir=str(out),
        record_video_size={"width": 1280, "height": 720},
    )
    page = ctx.new_page()
    page.goto("http://127.0.0.1:8767/", wait_until="domcontentloaded")
    page.wait_for_timeout(2500)
    page.click("#chat-input"); page.wait_for_timeout(500)
    page.fill("#chat-input", "完成任务 3")
    page.wait_for_timeout(800)
    page.click("#send-button")
    page.wait_for_timeout(3000)
    page.screenshot(path=str(out / "complete-proposal.png"))
    try:
        page.click("#proposals button.primary"); page.wait_for_timeout(2200)
    except Exception as e:
        print("confirm failed", e)
    page.click("[data-filter=all]"); page.wait_for_timeout(1800)
    page.click("[data-filter=done]"); page.wait_for_timeout(2200)
    page.click("#audit-button"); page.wait_for_timeout(2600)
    page.screenshot(path=str(out / "audit.png"))
    page.click("#close-audit"); page.wait_for_timeout(1200)
    # open export in a new tab so the recording stays on the workbench
    page.goto("http://127.0.0.1:8767/api/export", wait_until="domcontentloaded")
    page.wait_for_timeout(2600)
    page.screenshot(path=str(out / "export.png"))
    page.goto("http://127.0.0.1:8767/", wait_until="domcontentloaded")
    page.wait_for_timeout(1500)

    path = page.video.path()
    page.close(); ctx.close()
    target = out / "demo2.webm"
    shutil.move(path, target)
    print("saved", target)
