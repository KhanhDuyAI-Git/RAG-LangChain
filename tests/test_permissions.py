"""Unit tests for the permission card + tool registry — no network."""

import pytest
from fastapi import HTTPException

from api.deps import (
    CUSTOMER_TOOLS,
    RECEPTIONIST_ONLY_TOOLS,
    Role,
    get_permission_card,
)
from ingestion.config import Settings
from tools.registry import build_tools


def test_customer_card_scope():
    card = get_permission_card(x_token=None)
    assert card.role == Role.CUSTOMER
    assert card.stores == ["user_store"]
    assert card.tools == CUSTOMER_TOOLS
    assert len(card.tools) == 5


def test_receptionist_card_expands_scope(monkeypatch):
    monkeypatch.setattr(Settings, "RECEPTIONIST_TOKEN", "secret-token")
    card = get_permission_card(x_token="secret-token")
    assert card.role == Role.RECEPTIONIST
    assert card.stores == ["receptionist_store", "user_store"]
    assert len(card.tools) == 9
    assert set(RECEPTIONIST_ONLY_TOOLS) <= set(card.tools)


def test_invalid_token_rejected(monkeypatch):
    monkeypatch.setattr(Settings, "RECEPTIONIST_TOKEN", "secret-token")
    with pytest.raises(HTTPException) as exc:
        get_permission_card(x_token="wrong-token")
    assert exc.value.status_code == 401


def test_build_tools_customer_gets_five():
    tools, stores = build_tools(get_permission_card(x_token=None))
    assert len(tools) == 5
    assert stores == ["user_store"]
    names = {t.__name__ for t in tools}
    assert "confirm_appointment" not in names
    assert "cancel_appointment" not in names


def test_build_tools_receptionist_gets_nine(monkeypatch):
    monkeypatch.setattr(Settings, "RECEPTIONIST_TOKEN", "secret-token")
    tools, stores = build_tools(get_permission_card(x_token="secret-token"))
    assert len(tools) == 9
    assert stores == ["receptionist_store", "user_store"]
