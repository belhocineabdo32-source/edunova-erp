"""ADR-045 T0 — typed binding foundation tests (schema + payload
validation; extra fields rejected; no execution surface)."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from app.domains.document_engine.exceptions import InvalidBindingError
from app.domains.document_engine.typing.binding import (
    parse_allowed_schema,
    validate_payload,
)

SCHEMA = {
    "student_name": {"type": "str", "required": True, "max_length": 100},
    "group": {"type": "dict", "required": True, "fields": {
        "code": {"type": "str", "required": True},
        "level": {"type": "str", "nullable": True},
    }},
    "amount": {"type": "decimal", "nullable": True},
    "issued_on": {"type": "date", "nullable": True},
    "attendees": {"type": "list", "items": {"type": "str"}},
    "active": {"type": "bool"},
}


def test_valid_payload_passes() -> None:
    payload = {
        "student_name": "Ann",
        "group": {"code": "EN-M3", "level": None},
        "amount": Decimal("1200.00"),
        "issued_on": date(2026, 9, 1),
        "attendees": ["a", "b"],
        "active": True,
    }
    assert validate_payload(payload, SCHEMA) == payload


def test_unknown_field_rejected() -> None:
    with pytest.raises(InvalidBindingError) as ei:
        validate_payload({"student_name": "A", "group": {"code": "G"}, "hack": 1}, SCHEMA)
    assert "Unknown field" in str(ei.value)


def test_type_mismatch_rejected() -> None:
    with pytest.raises(InvalidBindingError) as ei:
        validate_payload({"student_name": 5, "group": {"code": "G"}}, SCHEMA)
    assert "student_name" in str(ei.value)


def test_missing_required_rejected() -> None:
    with pytest.raises(InvalidBindingError) as ei:
        validate_payload({"group": {"code": "G"}}, SCHEMA)
    assert "Required field 'student_name'" in str(ei.value)


def test_nullability_enforced() -> None:
    with pytest.raises(InvalidBindingError):
        validate_payload({"student_name": None, "group": {"code": "G"}}, SCHEMA)


def test_nested_dict_and_list_validated() -> None:
    with pytest.raises(InvalidBindingError):
        validate_payload(
            {"student_name": "A", "group": {"code": "G", "extra": 1}},
            SCHEMA,
        )
    with pytest.raises(InvalidBindingError):
        validate_payload(
            {"student_name": "A", "group": {"code": "G"}, "attendees": [1]},
            SCHEMA,
        )


def test_max_length_enforced() -> None:
    with pytest.raises(InvalidBindingError):
        validate_payload(
            {"student_name": "x" * 101, "group": {"code": "G"}}, SCHEMA,
        )


def test_payload_must_be_object() -> None:
    with pytest.raises(InvalidBindingError):
        validate_payload(["a"], SCHEMA)


class TestParseAllowedSchema:
    def test_valid_schema(self) -> None:
        parsed = parse_allowed_schema(SCHEMA)
        assert parsed["student_name"]["type"] == "str"

    def test_rejects_non_object(self) -> None:
        with pytest.raises(InvalidBindingError):
            parse_allowed_schema([])

    def test_rejects_unsupported_type(self) -> None:
        with pytest.raises(InvalidBindingError):
            parse_allowed_schema({"f": {"type": "lambda"}})

    def test_rejects_list_without_items(self) -> None:
        with pytest.raises(InvalidBindingError):
            parse_allowed_schema({"f": {"type": "list"}})

    def test_rejects_dict_without_fields(self) -> None:
        with pytest.raises(InvalidBindingError):
            parse_allowed_schema({"f": {"type": "dict"}})


def test_datetime_type_accepted() -> None:
    schema = {"at": {"type": "datetime"}}
    assert validate_payload({"at": datetime.now()}, schema) is not None
