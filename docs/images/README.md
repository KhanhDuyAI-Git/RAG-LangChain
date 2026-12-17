# Screenshots

Placeholders referenced from `README.md`. Capture with the app running
(`uvicorn api.app:app --reload` → http://localhost:8000/chat):

- `chat.png` — normal Q&A: answer bubble + citations/tools panel.
- `trace-booking.png` — right panel mid-booking showing the pipeline
  nodes (`llm_round` → `validate` → `run_tool` → `ToolMessage`) lit up.
- `receptionist.png` — receptionist mode (token entered) showing the
  expanded tool set.
- `demo.gif` — ~37 s screen recording (policy Q&A → full booking flow)
  used at the top of the README. Source: Playwright `record_video` +
  ffmpeg (`fps=7, scale=854, 2x speed`). Re-record with a live server.
