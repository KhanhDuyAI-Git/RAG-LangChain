from datetime import date
import json
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from api.deps import PermissionCard, get_permission_card
from router.schema import build_tool_ai_schemas
from session_memory.store import get_session_history, append_message_session
from tools.registry import build_tools
from langchain_openai import ChatOpenAI
from ingestion.config import Settings
from router.validate import (
    build_schema_lookup,
    extract_ids,
    validate_id_provenance,
    validate_proposal_tool,
)
from router.prompts import get_system_prompt

llm = ChatOpenAI(
    model=Settings.LLM_MODEL,
    api_key=Settings.OPENAI_API_KEY,
    temperature=Settings.TEMPERATURE,
    streaming=True,
)

def run_turn(
    question: str,
    history: list[dict],
    card: PermissionCard,
    on_event=None,
) -> dict:

    def emit(event: dict) -> None:
        if on_event:
            on_event(event)

    
    tools, _ = build_tools(card)
    tool_schemas = build_tool_ai_schemas(tools)        # list[dict]
    schemas_by_name = build_schema_lookup(tool_schemas)
    tools_by_name = {fn.__name__: fn for fn in tools}
    # tool_choice="auto" every round: chitchat and questions about the
    # conversation itself are answered directly; factual questions
    # (services, prices, appointments) still trigger tool calls per the
    # system prompt rules.
    llm_with_tool = llm.bind_tools(tool_schemas, tool_choice="auto")
    ROLE_TO_MESSAGE = {"user": HumanMessage, "assistant": AIMessage}

    history_messages = [
        ROLE_TO_MESSAGE[item["role"]](content=item["content"])
        for item in history
    ]
    messages = [
            SystemMessage(content=get_system_prompt(card.role.value, date.today().isoformat())),
            *history_messages,
            HumanMessage(content=question),
        ]

    # Phase 3C: tool-calling loop — each round the LLM proposes tools,
    # code validates + executes them, appends ToolMessages, then asks
    # again. Ends when the model returns plain text (no tool_calls) or
    # MAX_TOOL_ROUNDS is hit.
    MAX_TOOL_ROUNDS = 5
    citations: list[dict] = []
    tool_used: list[str] = []
    seen_citations: set[tuple] = set()

    # Provenance tracking: IDs the model may legitimately use are only
    # those already visible in context — seeded from history/system/user
    # message and extended with every tool result. An ID arg that was
    # never emitted by a tool (or said by the user) is a hallucination.
    known_ids: set[str] = set()
    for m in messages:
        content = m.content if isinstance(m.content, str) else str(m.content)
        known_ids.update(extract_ids(content))

    for round_no in range(MAX_TOOL_ROUNDS):
        # Stream instead of invoke so content tokens can be forwarded
        # to the SSE trace UI as they arrive. Rounds that end in tool
        # calls carry no content, so llm_token events only fire for the
        # final answer round in practice.
        chunks = []
        for chunk in llm_with_tool.stream(messages):
            if isinstance(chunk.content, str) and chunk.content:
                emit({"type": "llm_token", "round": round_no, "text": chunk.content})
            chunks.append(chunk)
        response = chunks[0] if chunks else AIMessage(content="")
        for extra in chunks[1:]:
            response = response + extra
        print(f"[debug] round={round_no} tool_calls={response.tool_calls}")
        emit({
            "type": "llm_round",
            "round": round_no,
            "tool_calls": [tc["name"] for tc in response.tool_calls],
        })

        if not response.tool_calls:
            return {"answer": response.content, "citations": citations, "tool_used": tool_used}

        messages.append(response)                # AIMessage carrying tool_calls
        # Required order: AIMessage(tool_calls) -> matching ToolMessages
        # (paired by tool_call_id), exactly one ToolMessage per call.
        for proposal_tool in response.tool_calls:
            ok, err = validate_proposal_tool(proposal_tool, schemas_by_name)

            if ok:
                ok, err = validate_id_provenance(proposal_tool, known_ids)
                if not ok:
                    print(f"[debug] BLOCKED invented IDs: {err}")

            print(f"[debug] tool={proposal_tool['name']} args={proposal_tool['args']} valid={ok} err={err}")
            emit({
                "type": "validate",
                "name": proposal_tool["name"],
                "args": proposal_tool["args"],
                "ok": ok,
                "error": err,
            })

            run_ok = ok
            if ok:
                tool_used.append(proposal_tool["name"])
                try:
                    tool_fn = tools_by_name[proposal_tool["name"]]
                    tool_result = tool_fn(**proposal_tool["args"])
                    if hasattr(tool_result, "model_dump"):
                        tool_result = tool_result.model_dump()
                    result_content = json.dumps(tool_result, ensure_ascii=False, default=str)
                    _collect_citations(tool_result, citations, seen_citations)
                except Exception as e:
                    # A crashing tool must not take down the turn — feed
                    # the error back so the model can recover or report it.
                    run_ok = False
                    print(f"[debug] tool exception: {type(e).__name__}: {e}")
                    result_content = json.dumps(
                        {"status": "error", "reason": f"{type(e).__name__}: {e}"},
                        ensure_ascii=False,
                    )
            else:
                result_content = json.dumps({"error": err})
            preview = result_content if len(result_content) <= 500 else result_content[:500] + "…"
            print(f"[debug] tool result: {preview}")
            if ok:
                emit({"type": "tool_run", "name": proposal_tool["name"], "ok": run_ok, "preview": preview})
            emit({"type": "tool_message", "name": proposal_tool["name"], "ok": ok and run_ok, "preview": preview})
            known_ids |= extract_ids(result_content)

            messages.append(ToolMessage(content=result_content, tool_call_id=proposal_tool["id"]))

    # Rounds exhausted while the model still wants tools -> force a
    # plain-text answer via the unbound llm to avoid infinite tool calls.
    final = llm.invoke(messages)
    print(f"[debug] final tool_calls={final.tool_calls} content={final.content[:200]!r}")
    return {
        "answer": final.content or "Xin lỗi, tôi chưa xử lý được yêu cầu này.",
        "citations": citations,
        "tool_used": tool_used,
    }


def _collect_citations(result: dict, citations: list[dict], seen: set[tuple]) -> None:
    """Pull citation entries out of a vector_search tool result.

    ``vector_search`` returns ``list_chunks`` with ``metadata.source`` /
    ``page`` and ``page_content``; other tools return plain records and
    contribute nothing.
    """
    if not isinstance(result, dict):
        return
    for ch in result.get("list_chunks") or []:
        meta = ch.get("metadata") or {}
        key = (meta.get("source"), meta.get("page"))
        if key in seen:
            continue
        seen.add(key)
        citations.append({
            "source": meta.get("source"),
            "page": meta.get("page"),
            "content": (ch.get("page_content") or "")[:300],
        })

if __name__ == "__main__":
    from session_memory.store import get_redis

    card = get_permission_card("")
    ss_id = "ss_id4"
    try:
        get_redis().delete(f"session:{ss_id}:history")  # clear for testing
    except Exception:
        pass  # Redis down is fine — history already has a fallback

    print("Chat mode (Ctrl+C or 'exit' to quit):")
    while True:
        try:
            question = input("You: ").strip()
            if not question or question.lower() in ("exit", "quit"):
                break
        except (EOFError, KeyboardInterrupt):
            break

        history = get_session_history(ss_id)
        result = run_turn(question, history, card)
        print(f"Bot: {result['answer']}")
        append_message_session(ss_id, question, result["answer"])