"""Record the chat UI booking flow to a Playwright .webm for the README demo GIF.

Prereq: API server running (`uvicorn api.app:app` with PYTHONPATH=src).
Run with the playwright-enabled interpreter, e.g.:
    venv/Scripts/python.exe scripts/record_demo.py
Then convert with ffmpeg (two-pass palette) — see docs/images/README.md.
"""

import asyncio
from pathlib import Path

from playwright.async_api import async_playwright

URL = "http://localhost:8000/chat"
OUT_DIR = Path("docs/images/_rec")
VIEWPORT = {"width": 1440, "height": 900}

# Full booking flow: resolve_service -> check_availability -> book_appointment.
# Second turn confirms whatever the assistant asks for.
QUESTIONS = [
    "Đặt lịch cạo vôi răng cho tôi nhé — Nguyễn Văn An, sđt 0901234567, sáng mai lúc 9h30.",
    "Đặt luôn 9h30 sáng mai với BS Nguyễn Phú Nhân, xác nhận giúp tôi.",
]


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel="chrome", headless=True)
        ctx = await browser.new_context(
            viewport=VIEWPORT,
            record_video_dir=str(OUT_DIR),
            record_video_size=VIEWPORT,
        )
        page = await ctx.new_page()
        await page.goto(URL)
        await page.wait_for_selector(".bubble.bot")
        await page.wait_for_timeout(2000)  # let viewers read the greeting

        for q in QUESTIONS:
            await page.fill("#input", q)
            await page.click("#send")
            # #send is re-enabled in ask()'s finally block => stream finished
            await page.wait_for_function(
                "() => !document.getElementById('send').disabled",
                timeout=300_000,
            )
            await page.wait_for_timeout(3000)  # linger on answer + trace panel

        await ctx.close()
        await browser.close()

    video = next(OUT_DIR.glob("*.webm"))
    print(f"saved: {video}")


if __name__ == "__main__":
    asyncio.run(main())
