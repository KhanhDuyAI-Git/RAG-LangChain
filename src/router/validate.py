"""Proposal validation — defense layer 2 for LLM tool calls.

Two checks per proposal:
1. The tool name must exist in the allowed schema set (built from the
   permission card, so tools outside the card are rejected here too).
2. The arguments must satisfy the tool's JSON Schema (required fields,
   types). Business-rule checks stay inside each tool (layer 3).
"""

import jsonschema
import re
from collections.abc import Sequence

# Args whose values must be IDs that a tool (or the user) actually
# provided — the LLM may copy them but must never invent them.
ID_ARG_NAMES = {"service_id", "appointment_id", "doctor_id", "doctor", "patient_id"}

# Matches the ID formats used across the system: DV_CLEAN, APT-1051,
# PAT-023, NGUYEN_PHU_NHAN, TRAN_THI_XUAN_DU.
ID_PATTERN = re.compile(
    r"\b(?:DV_[A-Z0-9_]+|APT-\d+|PAT-\d+|[A-Z][A-Z0-9_]*_[A-Z0-9_]+)\b"
)


def extract_ids(text: str) -> set[str]:
    """Pull every ID-shaped token out of a text blob."""
    return set(ID_PATTERN.findall(text or ""))


def build_schema_lookup(
    tool_schemas: Sequence[dict],
) -> dict[str, dict]:
    """Map tool name -> its parameters schema."""
    return {
        s["function"]["name"]: s["function"].get("parameters") or {}
        for s in tool_schemas
    }

def validate_id_provenance(tool_call: dict, known_ids: set[str]) -> tuple[bool, str | None]:
    """Reject ID args that never appeared in tool results or user text.

    Returns (True, None) when every ID arg is known, otherwise
    (False, message) listing the invented values — fed back to the LLM
    as a ToolMessage so it can look the real IDs up and retry.
    """
    invented = [
        f"{k}={v}"
        for k, v in tool_call["args"].items()
        if k in ID_ARG_NAMES and v and str(v) not in known_ids
    ]
    if invented:
        return False, (
            f"invented ID(s) not present in any tool result or user "
            f"message: {invented}. Call resolve_service / lookup_service "
            f"/ lookup_appointment first to obtain real IDs, then retry."
        )
    return True, None


def validate_proposal_tool(
    tool_call: dict,
    schemas_by_name: dict[str, dict],
) -> tuple[bool, str | None]:
    """Validate one tool call against the allowed schema set.

    Returns:
        (True, None) when the proposal may be executed;
        (False, error_message) otherwise — the message is meant to be
        fed back to the LLM as a ToolMessage so it can recover.
    """
    name = tool_call["name"]
    args = tool_call.get("args") or {}

    schema = schemas_by_name.get(name)
    if schema is None:
        return False, f"Tool '{name}' not found"
    if not schema:
        return True, None

    try:
        jsonschema.validate(instance=args, schema=schema)
    except jsonschema.ValidationError as e:
        return False, e.message
    except jsonschema.SchemaError as e:
        return False, f"Invalid tool schema: {e.message}"

    return True, None


if __name__ == "__main__":
    from api.deps import get_permission_card
    from pipeline.retriever import llm
    from tools.registry import build_tools
    from router.schema import build_tool_ai_schemas

    from ingestion.config import Settings

    card = get_permission_card(Settings.RECEPTIONIST_TOKEN)
    tools, _ = build_tools(card)
    schema_tools = build_tool_ai_schemas(tools)
    llm_with_tool = llm.bind_tools(schema_tools, tool_choice="auto")
    response = llm_with_tool.invoke("Giá cạo vôi răng bao nhiêu tiền?")
    print(response.tool_calls)
