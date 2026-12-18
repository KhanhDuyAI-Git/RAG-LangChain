"""Record the chat UI demo to a Playwright .webm for the README GIF.

One continuous take covering the full permission cycle:
  1. Customer books an appointment (resolve_service -> check_availability
     -> book_appointment, token-level answer streaming).
  2. Customer tries to cancel — no cancel tool in scope, boundary shown.
  3. Switch to Lễ tân, token field slides open, enter receptionist token.
  4. Receptionist looks up the booking, then cancels it.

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


def _env(key: str) -> str:
    for line in Path(".env").read_text().splitlines():
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip()
    return ""


TOKEN = _env("RECEPTIONIST_TOKEN")

# Fresh phone per recording => lookup_appointment returns exactly one
# appointment, so the cancel turn is unambiguous. Bump if re-recording.
PHONE = "0988111444"

ASK_LINGER_MS = 3000  # hold on the finished answer + trace panel

STEPS = [
    # --- Act 1: customer booking flow ---
    ("pause", 2000),
    ("ask", f"Đặt lịch cạo vôi răng cho tôi nhé — Nguyễn Văn An, "
            f"sđt {PHONE}, sáng mai lúc 9h30."),
    ("ask", "Đặt luôn 9h30 sáng mai với BS Nguyễn Phú Nhân, "
            "xác nhận giúp tôi."),
    # --- Act 2: customer tries beyond scope (no cancel tool) ---
    ("ask", "Hủy lịch vừa rồi giúp tôi với"),
    # --- Act 3: switch to receptionist ---
    ("role", "receptionist"),
    ("token", TOKEN),
    ("pause", 1800),
    # --- Act 4: receptionist tools ---
    ("ask", f"Lịch hẹn của bệnh nhân sđt {PHONE} là gì?"),
    ("ask", "Hủy luôn lịch sáng mai 9h30 của bệnh nhân đó, "
            "xác nhận giúp tôi"),
    ("pause", 3500),
]


async def _scroll_chat_bottom(page) -> None:
    await page.evaluate(
        "document.getElementById('chat').scrollTop = "
        "document.getElementById('chat').scrollHeight"
    )


async def _ask(page, text: str) -> None:
    await _scroll_chat_bottom(page)
    await page.fill("#input", text)
    await page.click("#send")
    # #send is re-enabled in ask()'s finally block => stream finished
    await page.wait_for_function(
        "() => !document.getElementById('send').disabled",
        timeout=300_000,
    )
    await page.wait_for_timeout(ASK_LINGER_MS)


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
        await page.wait_for_timeout(1500)

        for step in STEPS:
            kind = step[0]
            if kind == "pause":
                await page.wait_for_timeout(step[1])
            elif kind == "ask":
                await _ask(page, step[1])
            elif kind == "role":
                await page.click(f'button[data-role="{step[1]}"]')
                await page.wait_for_timeout(1200)  # thumb + token field slide
            elif kind == "token":
                await page.fill("#token", step[1])
                await page.wait_for_timeout(800)

        await ctx.close()
        await browser.close()

    video = next(OUT_DIR.glob("*.webm"))
    print(f"saved: {video}")


if __name__ == "__main__":
    asyncio.run(main())
