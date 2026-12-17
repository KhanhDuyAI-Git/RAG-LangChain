"""Unit tests for router.validate — no network, LLM, or DB needed."""

from router.validate import (
    build_schema_lookup,
    extract_ids,
    validate_id_provenance,
    validate_proposal_tool,
)

SCHEMAS = {
    "lookup_service": {
        "type": "object",
        "properties": {"service": {"type": "string"}},
        "required": ["service"],
    }
}


def test_unknown_tool_rejected():
    ok, err = validate_proposal_tool({"name": "drop_table", "args": {}}, SCHEMAS)
    assert ok is False
    assert "not found" in err


def test_missing_required_arg_rejected():
    ok, err = validate_proposal_tool(
        {"name": "lookup_service", "args": {}}, SCHEMAS
    )
    assert ok is False
    assert err


def test_wrong_arg_type_rejected():
    ok, err = validate_proposal_tool(
        {"name": "lookup_service", "args": {"service": 123}}, SCHEMAS
    )
    assert ok is False


def test_valid_args_accepted():
    ok, err = validate_proposal_tool(
        {"name": "lookup_service", "args": {"service": "cạo vôi răng"}}, SCHEMAS
    )
    assert ok is True
    assert err is None


def test_provenance_rejects_invented_id():
    call = {"name": "lookup_appointment", "args": {"appointment_id": "APT-9999"}}
    ok, err = validate_id_provenance(call, known_ids=set())
    assert ok is False
    assert "APT-9999" in err


def test_provenance_accepts_known_id():
    call = {"name": "lookup_appointment", "args": {"appointment_id": "APT-1051"}}
    ok, err = validate_id_provenance(call, known_ids={"APT-1051"})
    assert ok is True
    assert err is None


def test_provenance_ignores_non_id_args():
    call = {"name": "book_appointment", "args": {"patient_name": "Test"}}
    ok, _ = validate_id_provenance(call, known_ids=set())
    assert ok is True


def test_extract_ids_finds_clinic_formats():
    ids = extract_ids("đặt lịch APT-1051 cho PAT-023, dịch vụ DV_CLEAN")
    assert {"APT-1051", "PAT-023", "DV_CLEAN"} <= ids


def test_build_schema_lookup_maps_names():
    schemas = [
        {"function": {"name": "a", "parameters": {"type": "object"}}},
        {"function": {"name": "b"}},
    ]
    lookup = build_schema_lookup(schemas)
    assert lookup["a"] == {"type": "object"}
    assert lookup["b"] == {}
