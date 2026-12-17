# Screenshots

Placeholders referenced from `README.md`. Capture with the app running
(`uvicorn api.app:app --reload` → http://localhost:8000/chat):

- `chat.png` — normal Q&A: answer bubble + citations/tools panel.
- `trace-booking.png` — right panel mid-booking showing the pipeline
  nodes (`llm_round` → `validate` → `run_tool` → `ToolMessage`) lit up.
- `receptionist.png` — receptionist mode (token entered) showing the
  expanded tool set.
