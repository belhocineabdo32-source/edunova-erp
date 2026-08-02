from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.domains.shared.audit_info import AuditInfo
from app.domains.shared.identifier import UserId


class TestAuditInfoCreation:
    def test_creates_with_required_fields(self):
        now = datetime.now(timezone.utc)
        audit = AuditInfo(created_at=now)
        assert audit.created_at == now
        assert audit.updated_at is None
        assert audit.created_by is None
        assert audit.updated_by is None
        assert audit.deleted_at is None
        assert audit.deleted_by is None

    def test_creates_with_all_fields(self):
        now = datetime.now(timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(
            created_at=now,
            updated_at=now,
            created_by=uid,
            updated_by=uid,
            deleted_at=now,
            deleted_by=uid,
        )
        assert audit.created_at == now
        assert audit.updated_at == now
        assert audit.created_by == uid
        assert audit.updated_by == uid
        assert audit.deleted_at == now
        assert audit.deleted_by == uid

    def test_creates_with_user_id_only(self):
        now = datetime.now(timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now, created_by=uid)
        assert audit.created_by == uid


class TestAuditInfoEquality:
    def test_equal_with_same_values(self):
        now = datetime.now(timezone.utc)
        a = AuditInfo(created_at=now)
        b = AuditInfo(created_at=now)
        assert a == b
        assert hash(a) == hash(b)

    def test_not_equal_with_different_values(self):
        a = AuditInfo(created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
        b = AuditInfo(created_at=datetime(2024, 6, 1, tzinfo=timezone.utc))
        assert a != b

    def test_not_equal_with_user_id(self):
        now = datetime.now(timezone.utc)
        a = AuditInfo(created_at=now)
        b = AuditInfo(created_at=now, created_by=UserId("user-1"))
        assert a != b

    def test_equal_with_all_fields(self):
        now = datetime.now(timezone.utc)
        uid = UserId("user-1")
        a = AuditInfo(
            created_at=now, created_by=uid, updated_at=now, updated_by=uid
        )
        b = AuditInfo(
            created_at=now, created_by=uid, updated_at=now, updated_by=uid
        )
        assert a == b
        assert hash(a) == hash(b)


class TestAuditInfoImmutability:
    def test_cannot_mutate_created_at(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        with pytest.raises(Exception):
            audit.created_at = datetime(2025, 1, 1, tzinfo=timezone.utc)  # type: ignore[misc]

    def test_cannot_mutate_created_by(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        with pytest.raises(Exception):
            audit.created_by = UserId("other")  # type: ignore[misc]

    def test_cannot_mutate_updated_at(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        with pytest.raises(Exception):
            audit.updated_at = datetime.now(timezone.utc)  # type: ignore[misc]

    def test_cannot_mutate_deleted_at(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        with pytest.raises(Exception):
            audit.deleted_at = datetime.now(timezone.utc)  # type: ignore[misc]

    def test_is_frozen_dataclass(self):
        import dataclasses
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        assert dataclasses.is_dataclass(audit)
        with pytest.raises(dataclasses.FrozenInstanceError):
            audit.created_at = datetime.now(timezone.utc)


class TestAuditInfoTouch:
    def test_touch_updates_updated_at_and_by(self):
        now = datetime.now(timezone.utc)
        later = datetime(2025, 6, 1, tzinfo=timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now)

        touched = audit.touch(updated_at=later, by=uid)

        assert touched.created_at == now
        assert touched.updated_at == later
        assert touched.updated_by == uid
        assert touched.deleted_at is None

    def test_touch_preserves_original(self):
        now = datetime.now(timezone.utc)
        audit = AuditInfo(created_at=now)
        later = datetime(2025, 6, 1, tzinfo=timezone.utc)

        audit.touch(updated_at=later, by=UserId("user-1"))

        assert audit.updated_at is None
        assert audit.updated_by is None

    def test_touch_without_user(self):
        now = datetime.now(timezone.utc)
        later = datetime(2025, 6, 1, tzinfo=timezone.utc)
        audit = AuditInfo(created_at=now)

        touched = audit.touch(updated_at=later)

        assert touched.updated_at == later
        assert touched.updated_by is None

    def test_touch_multiple_times(self):
        now = datetime.now(timezone.utc)
        t1 = datetime(2025, 1, 1, tzinfo=timezone.utc)
        t2 = datetime(2025, 6, 1, tzinfo=timezone.utc)
        uid1 = UserId("user-1")
        uid2 = UserId("user-2")

        audit = AuditInfo(created_at=now)
        audit = audit.touch(updated_at=t1, by=uid1)
        audit = audit.touch(updated_at=t2, by=uid2)

        assert audit.created_at == now
        assert audit.updated_at == t2
        assert audit.updated_by == uid2


class TestAuditInfoMarkDeleted:
    def test_mark_deleted_sets_deleted_fields(self):
        now = datetime.now(timezone.utc)
        delete_time = datetime(2025, 6, 1, tzinfo=timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now)

        deleted = audit.mark_deleted(deleted_at=delete_time, by=uid)

        assert deleted.deleted_at == delete_time
        assert deleted.deleted_by == uid
        assert deleted.created_at == now

    def test_mark_deleted_updates_updated_fields(self):
        now = datetime.now(timezone.utc)
        delete_time = datetime(2025, 6, 1, tzinfo=timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now)

        deleted = audit.mark_deleted(deleted_at=delete_time, by=uid)

        assert deleted.updated_at == delete_time
        assert deleted.updated_by == uid

    def test_mark_deleted_preserves_original(self):
        now = datetime.now(timezone.utc)
        audit = AuditInfo(created_at=now)
        delete_time = datetime(2025, 6, 1, tzinfo=timezone.utc)

        audit.mark_deleted(deleted_at=delete_time, by=UserId("user-1"))

        assert audit.deleted_at is None
        assert audit.deleted_by is None


class TestAuditInfoValueSemantics:
    def test_can_use_in_set(self):
        now = datetime.now(timezone.utc)
        a = AuditInfo(created_at=now)
        b = AuditInfo(created_at=now)
        s = {a, b}
        assert len(s) == 1

    def test_can_use_as_dict_key(self):
        now = datetime.now(timezone.utc)
        a = AuditInfo(created_at=now)
        b = AuditInfo(created_at=now)
        d = {a: "first"}
        assert d[b] == "first"

    def test_can_use_in_dict_with_different_values(self):
        now = datetime.now(timezone.utc)
        earlier = datetime(2024, 1, 1, tzinfo=timezone.utc)
        a = AuditInfo(created_at=now)
        b = AuditInfo(created_at=earlier)
        d = {a: "now", b: "earlier"}
        assert len(d) == 2

    def test_repr_contains_fields(self):
        audit = AuditInfo(
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc)
        )
        r = repr(audit)
        assert "AuditInfo" in r
        assert "created_at" in r

    def test_str_contains_fields(self):
        audit = AuditInfo(
            created_at=datetime(2024, 1, 1, tzinfo=timezone.utc)
        )
        s = str(audit)
        assert "AuditInfo" in s


class TestAuditInfoUserId:
    def test_with_valid_user_id(self):
        now = datetime.now(timezone.utc)
        uid = UserId("8a7b6c5d-4e3f-2a1b-9c8d-7e6f5a4b3c2d")
        audit = AuditInfo(created_at=now, created_by=uid)
        assert isinstance(audit.created_by, UserId)
        assert str(audit.created_by) == "8a7b6c5d-4e3f-2a1b-9c8d-7e6f5a4b3c2d"

    def test_with_none_user_id(self):
        now = datetime.now(timezone.utc)
        audit = AuditInfo(created_at=now, created_by=None)
        assert audit.created_by is None

    def test_touch_with_user_id(self):
        now = datetime.now(timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now)
        touched = audit.touch(updated_at=now, by=uid)
        assert touched.updated_by == uid

    def test_mark_deleted_with_user_id(self):
        now = datetime.now(timezone.utc)
        uid = UserId("user-1")
        audit = AuditInfo(created_at=now)
        deleted = audit.mark_deleted(deleted_at=now, by=uid)
        assert deleted.deleted_by == uid
        assert deleted.updated_by == uid


class TestAuditInfoOptionalFields:
    def test_updated_at_defaults_to_none(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        assert audit.updated_at is None

    def test_deleted_at_defaults_to_none(self):
        audit = AuditInfo(created_at=datetime.now(timezone.utc))
        assert audit.deleted_at is None

    def test_touch_without_updated_by(self):
        now = datetime.now(timezone.utc)
        later = datetime(2025, 6, 1, tzinfo=timezone.utc)
        audit = AuditInfo(created_at=now)
        touched = audit.touch(updated_at=later)
        assert touched.updated_by is None

    def test_mark_deleted_without_deleted_by(self):
        now = datetime.now(timezone.utc)
        delete_time = datetime(2025, 6, 1, tzinfo=timezone.utc)
        audit = AuditInfo(created_at=now)
        deleted = audit.mark_deleted(deleted_at=delete_time)
        assert deleted.deleted_by is None


class TestAuditInfoNoTimeGeneration:
    def test_does_not_call_datetime_now(self):
        import inspect
        source = inspect.getsource(AuditInfo)
        assert ".now(" not in source

    def test_does_not_call_utcnow(self):
        import inspect
        source = inspect.getsource(AuditInfo)
        assert "utcnow" not in source
