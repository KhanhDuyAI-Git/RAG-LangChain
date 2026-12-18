"""Record the chat UI demo to a Playwright .webm for the README GIF.

One continuous take covering the full permission cycle:
  1. Customer books an appointment (resolve_service -> book_appointment,
     token-level answer streaming).
  2. Customer tries to cancel — no cancel tool in scope, boundary shown.
  3. Camera zooms into the header: click Lễ tân, token field slides open,
     token typed visibly, then "Phiên mới" resets to a clean session.
  4. Receptionist (fresh session) looks up the booking, then cancels it.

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
PHONE = "0988111555"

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
    # --- Act 3: zoom into header, switch role, type token, new session ---
    ("zoom", True),
    ("role", "receptionist"),
    ("token_type", TOKEN),
    ("new_session",),
    ("zoom", False),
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


async def _set_header_zoom(page, on: bool) -> None:
    """Fake camera zoom: scale the header so the role/token controls fill
    the frame. Pure CSS transform — layout underneath is untouched."""
    await page.evaluate(
        """(on) => {
            let s = document.getElementById('demo-zoom');
            if (!s) {
                s = document.createElement('style');
                s.id = 'demo-zoom';
                document.head.appendChild(s);
            }
            s.textContent = on
                ? 'header{transform:scale(1.7)!important;'
                  + 'transform-origin:top right!important;'
                  + 'transition:transform .45s ease!important;'
                  + 'position:relative!important;z-index:60!important;'
                  + 'box-shadow:0 10px 40px rgba(0,0,0,.35)!important}'
                : '';
        }""",
        on,
    )
    await page.wait_for_timeout(500)  # let the scale transition read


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
            elif kind == "token_type":
                # Visible typing so viewers see the credential being entered
                await page.click("#token")
                await page.keyboard.type(step[1], delay=90)
                await page.wait_for_timeout(600)
            elif kind == "new_session":
                await page.click("#newSession")
                await page.wait_for_timeout(800)  # chat wipe + panel reset
            elif kind == "zoom":
                await _set_header_zoom(page, step[1])

        await ctx.close()
        await browser.close()

    video = next(OUT_DIR.glob("*.webm"))
    print(f"saved: {video}")


if __name__ == "__main__":
    asyncio.run(main())
