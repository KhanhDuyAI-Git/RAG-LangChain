# RAG Clinic — Dental Clinic RAG + Tool-Calling Chatbot

A Vietnamese-language dental clinic assistant: retrieval-augmented
generation over clinic documents plus a tool-calling agent that can
book, confirm, reschedule, and cancel appointments against a SQLite
backend, with role-based permissions (customer vs receptionist).

## Architecture

```
POST /ask            (or /ask/stream — same turn over SSE)
   │
   ├─ X-Token header → PermissionCard (role: customer | receptionist)
   │     customer:     5 tools, user_store only
   │     receptionist: 9 tools, user_store + receptionist_store
   │
   ├─ get_session_history(session_id)  ← Redis (10 msgs, 2h TTL)
   │
   └─ run_turn(question, history, card)
         SystemMessage(role prompt) + history + HumanMessage
         LOOP (max 5 rounds):
           LLM proposes tool_calls
             → validate_proposal_tool   (schema check)
             → validate_id_provenance   (IDs must exist in context)
             → execute tool (SQLite / Chroma)
             → ToolMessage appended (result or error)
         → final AIMessage = answer + citations
```

**Defense layers:** permission card (tool visibility) → schema
validation → ID provenance guard → per-tool business rules →
`pending` status + receptionist confirmation for writes.

## Project layout

```
src/
  api/          FastAPI app, permission card, request/response schemas,
                static/chat.html — web chat UI with live pipeline trace
  router/       turn loop, system prompts, tool schemas, validators
  tools/        9 tool functions (service lookup, availability,
                booking, appointment management, vector_search)
  session_memory/  Redis-backed chat history
  pipeline/     retrieval chain (fusion search + rerank + generate)
  ingestion/    document ingest pipeline (PDF/DOCX/XLSX → chunks)
  golden_dataset/  eval questions + RAGAS scoring
scripts/        data generation, ingest, and test scripts
data/public/sql/clinic.db   SQLite DB (patients, appointments, services, doctors)
chroma_db/      Chroma vector store (persisted locally)
```

## Prerequisites

- Python 3.11+ and a virtualenv
- Redis running locally
- Ollama running locally (embeddings: `bge-m3`) — needed by
  `lookup_service` recall and `vector_search`
- OpenAI API key (LLM: `gpt-4o`)

## Setup

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt

copy .env.example .env         # then fill in real values
```

`.env` needs at minimum: `OPENAI_API_KEY`, `OLLAMA_BASE_URL`,
`EMBEDDINGS_MODEL`, `LLM_MODEL`, `CHUNK_SIZE`, `CHUNK_OVERLAP`,
`TOP_K`, `TEMPERATURE`, `REDIS_URL`, `RECEPTIONIST_TOKEN`.

The SQLite DB ships in the repo at `data/public/sql/clinic.db`.
The Chroma store lives in `chroma_db/` (rebuild via
`scripts/build_service_index.py` if missing).

## Run

```bash
# API server
set PYTHONPATH=src
uvicorn api.app:app --reload     # http://localhost:8000

# Web chat UI (customer/receptionist toggle + live data-flow trace)
# → http://localhost:8000/chat

# Interactive chat (receptionist by default)
python src/router/turn.py
```

### Endpoints

| Method | Path     | Description |
|--------|----------|-------------|
| POST   | `/ask`   | `{question, session_id}` → `{answer, citations, cached}` |
| POST   | `/ask/stream` | Same turn as `/ask`, streamed as SSE trace events (`permission`, `llm_round`, `validate`, `tool_run`, `tool_message`, `answer`) — powers the pipeline visualization in `/chat` |
| GET    | `/chat`  | Web chat UI (no build step, single static HTML file) |
| GET    | `/health`| liveness |
| GET    | `/ready` | checks docs + Redis + LLM config |

### Roles

Send header `X-Token: <RECEPTIONIST_TOKEN>` for the receptionist card
(all 9 tools + private store). No token → customer card (5 tools,
public store only). Any other token → `401`.

## Tests

```bash
# End-to-end API checklist (9 cases, needs server running)
python scripts/test_api_fullflow.py

# Tool-calling stress suite (ID hallucination, disambiguation)
python scripts/test_id_guard.py

# Multi-turn customer scenarios
python scripts/test_chat_scenarios.py
```

## Notes

- All bookings are inserted as `status='pending'`; a receptionist
  must `confirm_appointment` before the slot is really booked.
- `vector_search` is for policies/procedures; service prices always
  come from `lookup_service`/`resolve_service` (live SQL data).
