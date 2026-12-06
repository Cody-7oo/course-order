"""Record a real screen capture of the running app for the sprint vlog."""
import sys, pathlib, shutil
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from playwright.sync_api import sync_playwright

out = pathlib.Path(r"D:\spider\数据库作业\course-order\output\vlog\raw")
out.mkdir(parents=True, exist_ok=True)
for f in out.glob("*"):
    f.unlink()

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

    # 1. 列表扫一眼
    page.wait_for_timeout(2500)
    # 2. 对话：只读查询
    page.click("#chat-input")
    page.wait_for_timeout(600)
    page.fill("#chat-input", "查看未完成作业")
    page.wait_for_timeout(900)
    page.click("#send-button")
    page.wait_for_timeout(4500)
    # 3. 表单新增 -> 生成确认单 -> 确认
    page.click("#add-button")
    page.wait_for_timeout(1200)
    page.fill("input[name=title]", "软件工程 alpha 冲刺总结博客")
    page.wait_for_timeout(700)
    page.fill("input[name=course]", "软件工程")
    page.wait_for_timeout(500)
    page.fill("input[name=due]", "2026-12-06")
    page.wait_for_timeout(900)
    page.screenshot(path=str(out / "form.png"))
    page.click("#task-form button[type=submit]")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(out / "confirm.png"))
    # 4. 确认
    try:
        page.click("#proposals button.primary")
        page.wait_for_timeout(2000)
    except Exception as e:
        print("confirm click failed:", e)
    # 5. 操作记录
    page.wait_for_timeout(1500)
    page.click("#audit-button")
    page.wait_for_timeout(3000)
    page.click("#close-audit")
    page.wait_for_timeout(2000)

    path = page.video.path()
    page.close()
    ctx.close()
    target = out / "demo.webm"
    shutil.move(path, target)
    print("saved", target)
