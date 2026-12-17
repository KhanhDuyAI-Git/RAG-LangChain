"""Unit tests for the booking state machine — offline, temp SQLite DB.

Each tools/* module binds DB_PATH at import time, so we monkeypatch the
module attribute to point at a throwaway database built in tmp_path.
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pytest

import tools.book_appointment as book_mod
import tools.cancel_appointment as cancel_mod
import tools.check_availability as avail_mod
import tools.confirm_appointment as confirm_mod

SCHEMA = """
CREATE TABLE patients (
    patient_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE
);
CREATE TABLE services (
    service_id TEXT PRIMARY KEY,
    service_name TEXT NOT NULL,
    duration_minutes INTEGER,
    price_vnd INTEGER
);
CREATE TABLE doctors (
    doctor_id TEXT PRIMARY KEY,
    full_name TEXT
);
CREATE TABLE appointments (
    id TEXT PRIMARY KEY,
    patient_id TEXT,
    doctor_id TEXT,
    service_id TEXT,
    full_name TEXT,
    service_name TEXT,
    start_time TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT DEFAULT (datetime('now'))
);
"""

SEED = """
INSERT INTO services VALUES ('DV_CLEAN', 'Cạo vôi răng', 30, 300000);
INSERT INTO doctors VALUES ('DOC_1', 'BS Test Một'), ('DOC_2', 'BS Test Hai');
INSERT INTO patients VALUES ('PAT-001', 'Nguyen Van Test', '0901234567');
INSERT INTO appointments
    (id, patient_id, doctor_id, service_id, start_time, duration_minutes, status)
VALUES ('APT-0001', 'PAT-001', 'DOC_1', 'DV_CLEAN',
        '2030-01-06 09:00', 30, 'pending');
"""


@pytest.fixture()
def db(tmp_path, monkeypatch):
    """Point every DB-backed tool module at a fresh seeded database."""
    path = tmp_path / "clinic.db"
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA + SEED)
    conn.close()

    for mod in (book_mod, avail_mod, confirm_mod, cancel_mod):
        monkeypatch.setattr(mod, "DB_PATH", path)
    return path


def _next_weekday() -> date:
    d = date.today() + timedelta(days=1)
    while d.isoweekday() == 7:  # Sunday closed
        d += timedelta(days=1)
    return d


def _next_sunday() -> date:
    d = date.today() + timedelta(days=1)
    while d.isoweekday() != 7:
        d += timedelta(days=1)
    return d


def test_book_inserts_pending(db):
    day = _next_weekday()
    result = book_mod.book_appointment(
        patient_name="Test Khach",
        patient_phone="0987654321",
        service_id="DV_CLEAN",
        start_time=f"{day} 09:00",
    )
    assert result["status"] == "booked"
    assert result["appointment_id"] == "APT-0002"

    conn = sqlite3.connect(db)
    status = conn.execute(
        "SELECT status FROM appointments WHERE id = 'APT-0002'"
    ).fetchone()[0]
    conn.close()
    assert status == "pending"


def test_book_rejects_invalid_phone(db):
    result = book_mod.book_appointment(
        patient_name="Test",
        patient_phone="123",
        service_id="DV_CLEAN",
        start_time=f"{_next_weekday()} 09:00",
    )
    assert result["status"] == "invalid"
    assert "phone" in result["reason"]


def test_book_rejects_sunday(db):
    result = book_mod.book_appointment(
        patient_name="Test",
        patient_phone="0987654321",
        service_id="DV_CLEAN",
        start_time=f"{_next_sunday()} 09:00",
    )
    assert result["status"] == "invalid"
    assert "Sunday" in result["reason"]


def test_book_rejects_unknown_service(db):
    result = book_mod.book_appointment(
        patient_name="Test",
        patient_phone="0987654321",
        service_id="DV_NOPE",
        start_time=f"{_next_weekday()} 09:00",
    )
    assert result["status"] == "invalid"
    assert "service" in result["reason"]


def test_confirm_only_pending(db):
    ok = confirm_mod.confirm_appointment("APT-0001")
    assert ok["status"] == "confirmed"

    again = confirm_mod.confirm_appointment("APT-0001")
    assert again["status"] == "invalid"
    assert "not pending" in again["reason"]

    missing = confirm_mod.confirm_appointment("APT-9999")
    assert missing["status"] == "invalid"


def test_cancel_rules(db):
    # confirmed appointment can be cancelled
    confirm_mod.confirm_appointment("APT-0001")
    res = cancel_mod.cancel_appointment("APT-0001")
    assert res["status"] == "cancelled"

    # cancelled cannot be cancelled again
    res2 = cancel_mod.cancel_appointment("APT-0001")
    assert res2["status"] == "invalid"

    # unknown id
    res3 = cancel_mod.cancel_appointment("APT-9999")
    assert res3["status"] == "invalid"
