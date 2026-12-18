# Screenshots

Placeholders referenced from `README.md`. Capture with the app running
(`uvicorn api.app:app --reload` → http://localhost:8000/chat):

- `chat.png` — normal Q&A: answer bubble + citations/tools panel.
- `trace-booking.png` — right panel mid-booking showing the pipeline
  nodes (`llm_round` → `validate` → `run_tool` → `ToolMessage`) lit up.
- `receptionist.png` — receptionist mode (token entered) showing the
  expanded tool set.
- `demo.gif` — ~30 s screen recording of the full booking flow with
  token-level answer streaming, used at the top of the README. Source:
  `scripts/record_demo.py` (Playwright `record_video`, system Chrome)
  + ffmpeg two-pass palette (`fps=15, scale=1280, setpts=PTS/1.5`).
  Raw capture lands in `docs/images/_rec/` (gitignored). Re-record
  with a live server.
