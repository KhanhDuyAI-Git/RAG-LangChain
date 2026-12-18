# Screenshots

Placeholders referenced from `README.md`. Capture with the app running
(`uvicorn api.app:app --reload` → http://localhost:8000/chat):

- `chat.png` — normal Q&A: answer bubble + citations/tools panel.
- `trace-booking.png` — right panel mid-booking showing the pipeline
  nodes (`llm_round` → `validate` → `run_tool` → `ToolMessage`) lit up.
- `receptionist.png` — receptionist mode (token entered) showing the
  expanded tool set.
- `demo.gif` — ~42 s continuous screen recording of the full permission
  cycle: customer booking → customer denied cancel → camera zooms into
  the header (click Lễ tân, token typed, "Phiên mới" resets to a clean
  session) → receptionist lookup + cancel, with token-level answer
  streaming. Used at the top of the README. Source:
  `scripts/record_demo.py` (Playwright `record_video`, system Chrome —
  requires Redis up for session memory) + ffmpeg two-pass palette
  (`fps=15, scale=1100, setpts=PTS/1.75`). Raw capture lands in
  `docs/images/_rec/` (gitignored). Re-record with a live server.
