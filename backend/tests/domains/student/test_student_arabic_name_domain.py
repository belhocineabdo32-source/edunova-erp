"""GO — EXECUTE — Student Arabic Name Fields (2026-08-20) — domain tests.

Verifies the two independent, NULLABLE Arabic identity attributes behave
per the act: they are stored independently of the Latin first_name/
last_name, accept Unicode, default to None when absent, and are NOT
derived / transliterated from the Latin names.
"""
from __future__ import annotations

from app.domains.student.entities.student import Gender, Student

AR_FIRST = "محمد"
AR_LAST = "بن احمد"


def _create(**kw) -> Student:
    return Student.create(
        tenant_id=kw.pop("tenant_id", "school-a"),
        student_code=kw.pop("student_code", "STU-0001"),
        first_name=kw.pop("first_name", "Ada"),
        last_name=kw.pop("last_name", "Lovelace"),
        gender=kw.pop("gender", Gender.FEMALE),
        **kw,
    )


class TestArabicNameFields:
    def test_create_with_arabic_names(self) -> None:
        s = _create(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        assert s.first_name_ar == AR_FIRST
        assert s.last_name_ar == AR_LAST

    def test_arabic_accepts_unicode(self) -> None:
        s = _create(first_name_ar="محمّد", last_name_ar="عَلِيّ")
        assert s.first_name_ar == "محمّد"
        assert s.last_name_ar == "عَلِيّ"

    def test_missing_arabic_defaults_none(self) -> None:
        s = _create()
        assert s.first_name_ar is None
        assert s.last_name_ar is None

    def test_latin_and_arabic_coexist_independently(self) -> None:
        s = _create(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        # Latin names unchanged; Arabic independent.
        assert s.first_name == "Ada"
        assert s.last_name == "Lovelace"
        assert s.first_name_ar == AR_FIRST
        assert s.last_name_ar == AR_LAST

    def test_create_event_carries_arabic(self) -> None:
        s = _create(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        created = s.pull_events()[0]
        assert created.first_name_ar == AR_FIRST
        assert created.last_name_ar == AR_LAST


class TestArabicNameUpdate:
    def test_update_arabic_names(self) -> None:
        s = _create()
        s.pull_events()
        s.update(first_name_ar=AR_FIRST, last_name_ar=AR_LAST)
        assert s.first_name_ar == AR_FIRST
        assert s.last_name_ar == AR_LAST
        assert s.version == 2
        upd = s.pull_events()[0]
        assert upd.first_name_ar == AR_FIRST
        assert upd.last_name_ar == AR_LAST

    def test_update_latin_only_keeps_arabic_none(self) -> None:
        s = _create()
        s.pull_events()
        s.update(first_name="Augusta")
        assert s.first_name == "Augusta"
        # Arabic NOT auto-generated from the Latin name.
        assert s.first_name_ar is None
        assert s.last_name_ar is None
