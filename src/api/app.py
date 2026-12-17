# $env:PYTHONPATH="src"
# uvicorn api.app:app --reload

"""FastAPI application exposing the clinic RAG endpoints."""

import json
import queue
import threading
from enum import Enum

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from redis import Redis

from api.deps import PermissionCard, get_permission_card
from api.schemas import AskRequest, AskResponse
from ingestion.config import Settings
from pipeline.retriever import get_all_documents, load_store
from router.turn import run_turn
from session_memory.store import append_message_session, get_session_history

app = FastAPI()


class CollectionName(Enum):
    USER_STORE = "user_store"
    RECEPTIONIST_STORE = "receptionist_store"


@app.get("/health")
def health() -> dict[str, str]:
    """Return a lightweight liveness response."""
    return {"status": "ok"}


@app.get("/chat", include_in_schema=False)
def chat_page() -> FileResponse:
    """Serve the thin demo chat UI (spec step 7)."""
    return FileResponse(Path(__file__).parent / "static" / "chat.html")


@app.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    card: PermissionCard = Depends(get_permission_card),
) -> AskResponse:
    """Answer a user question through the tool-calling router (run_turn)."""
    history = get_session_history(request.session_id)
    try:
        result = run_turn(request.question, history, card)
    except Exception as e:
        print(f"ask failed: {e}")  # Keep the real error visible for debugging.
        raise HTTPException(status_code=503, detail="LLM service unavailable")

    append_message_session(request.session_id, request.question, result["answer"])

    return AskResponse(
        answer=result["answer"],
        citations=result.get("citations", []),
        cached=False,
        tool_used=result.get("tool_used", []),
    )


@app.post("/ask/stream")
def ask_stream(
    request: AskRequest,
    card: PermissionCard = Depends(get_permission_card),
) -> StreamingResponse:
    """Same turn as /ask but emits trace events over Server-Sent Events.

    run_turn is synchronous, so it runs in a worker thread that pushes
    events into a queue; the SSE generator drains the queue. Event types:
    permission, llm_round, validate, tool_run, tool_message, answer, done,
    error.
    """
    history = get_session_history(request.session_id)
    events: queue.Queue = queue.Queue()

    def worker() -> None:
        try:
            events.put({
                "type": "permission",
                "role": card.role.value,
                "stores": card.stores,
                "tools": card.tools,
            })
            result = run_turn(request.question, history, card, on_event=events.put)
            append_message_session(request.session_id, request.question, result["answer"])
            events.put({"type": "answer", **result})
        except Exception as e:
            print(f"ask_stream failed: {e}")
            events.put({"type": "error", "detail": "LLM service unavailable"})
        finally:
            events.put({"type": "__eof__"})

    threading.Thread(target=worker, daemon=True).start()

    def gen():
        while True:
            event = events.get()
            if event["type"] == "__eof__":
                yield "data: {\"type\": \"done\"}\n\n"
                break
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/ready")
def ready() -> dict[str, str]:
    """Check that documents, Redis, and LLM settings are available."""
    collection_name = "user_store"
    store = load_store(collection_name)
    load_docs = get_all_documents(store)
    redis_ready = Redis.from_url(Settings.REDIS_URL).ping()  # type: ignore[arg-type]
    if len(load_docs) > 0 and redis_ready and Settings.LLM_MODEL and Settings.OPENAI_API_KEY:
        return {"status": "ready"}

    detail = []
    if len(load_docs) == 0:
        detail.append("No documents loaded")
    if not redis_ready:
        detail.append("Cache not ready")
    if not Settings.LLM_MODEL:
        detail.append("LLM model not set")
    if not Settings.OPENAI_API_KEY:
        detail.append("OpenAI API key not set")
    raise HTTPException(status_code=503, detail=", ".join(detail))
