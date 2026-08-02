from __future__ import annotations

import pytest

from app.domains.shared.exceptions import ValidationError
from app.domains.shared.identifier import (
    AdmissionRequestId,
    AssessmentId,
    AttendanceId,
    BillingAccountId,
    CashSessionId,
    EnrollmentId,
    GroupId,
    LessonId,
    PaymentRequestId,
    PermissionId,
    PersonId,
    ProgramId,
    RoleId,
    ScheduleId,
    UserId,
    WorkflowDefinitionId,
    WorkflowExecutionId,
)


class TestIdentifier:
    def test_equality(self):
        id1 = EnrollmentId("abc-123")
        id2 = EnrollmentId("abc-123")
        assert id1 == id2

    def test_inequality(self):
        id1 = EnrollmentId("abc-123")
        id2 = EnrollmentId("xyz-789")
        assert id1 != id2

    def test_hash_equal_for_same_value(self):
        id1 = EnrollmentId("abc-123")
        id2 = EnrollmentId("abc-123")
        assert hash(id1) == hash(id2)

    def test_hash_different_for_different_value(self):
        id1 = EnrollmentId("abc-123")
        id2 = EnrollmentId("xyz-789")
        assert hash(id1) != hash(id2)

    def test_str_returns_value(self):
        ident = EnrollmentId("abc-123")
        assert str(ident) == "abc-123"

    def test_repr_contains_class_name_and_value(self):
        ident = EnrollmentId("abc-123")
        assert repr(ident) == "EnrollmentId('abc-123')"

    def test_type_isolation(self):
        person_id = PersonId("same-value")
        user_id = UserId("same-value")
        assert person_id != user_id
        assert hash(person_id) != hash(user_id)

    def test_equality_with_unrelated_type_returns_not_implemented(self):
        ident = EnrollmentId("abc")
        result = ident.__eq__("abc")
        assert result is NotImplemented

    def test_can_use_in_set(self):
        ids = {EnrollmentId("a"), EnrollmentId("b"), EnrollmentId("a")}
        assert len(ids) == 2

    def test_can_use_as_dict_key(self):
        d = {EnrollmentId("k1"): "v1", EnrollmentId("k2"): "v2"}
        assert d[EnrollmentId("k1")] == "v1"
        assert d[EnrollmentId("k2")] == "v2"


class TestValidation:
    def test_rejects_empty_string(self):
        with pytest.raises(ValidationError, match="EnrollmentId"):
            EnrollmentId("")

    def test_rejects_whitespace_only(self):
        with pytest.raises(ValidationError, match="EnrollmentId"):
            EnrollmentId("   ")

    def test_rejects_none(self):
        with pytest.raises(ValidationError, match="EnrollmentId"):
            EnrollmentId(None)  # type: ignore[arg-type]

    def test_accepts_non_empty(self):
        ident = EnrollmentId("abc-123")
        assert ident.value == "abc-123"


class TestPersonId:
    def test_creates(self):
        ident = PersonId("person-1")
        assert str(ident) == "person-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            PersonId("")


class TestUserId:
    def test_creates(self):
        ident = UserId("user-1")
        assert str(ident) == "user-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            UserId("")


class TestRoleId:
    def test_creates(self):
        ident = RoleId("role-1")
        assert str(ident) == "role-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            RoleId("")


class TestPermissionId:
    def test_creates(self):
        ident = PermissionId("perm-1")
        assert str(ident) == "perm-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            PermissionId("")


class TestProgramId:
    def test_creates(self):
        ident = ProgramId("prog-1")
        assert str(ident) == "prog-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            ProgramId("")


class TestAdmissionRequestId:
    def test_creates(self):
        ident = AdmissionRequestId("ar-1")
        assert str(ident) == "ar-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            AdmissionRequestId("")


class TestEnrollmentId:
    def test_creates(self):
        ident = EnrollmentId("enr-1")
        assert str(ident) == "enr-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            EnrollmentId("")


class TestGroupId:
    def test_creates(self):
        ident = GroupId("grp-1")
        assert str(ident) == "grp-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            GroupId("")


class TestAssessmentId:
    def test_creates(self):
        ident = AssessmentId("asm-1")
        assert str(ident) == "asm-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            AssessmentId("")


class TestLessonId:
    def test_creates(self):
        ident = LessonId("lsn-1")
        assert str(ident) == "lsn-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            LessonId("")


class TestAttendanceId:
    def test_creates(self):
        ident = AttendanceId("att-1")
        assert str(ident) == "att-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            AttendanceId("")


class TestBillingAccountId:
    def test_creates(self):
        ident = BillingAccountId("ba-1")
        assert str(ident) == "ba-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            BillingAccountId("")


class TestCashSessionId:
    def test_creates(self):
        ident = CashSessionId("cs-1")
        assert str(ident) == "cs-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            CashSessionId("")


class TestPaymentRequestId:
    def test_creates(self):
        ident = PaymentRequestId("pr-1")
        assert str(ident) == "pr-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            PaymentRequestId("")


class TestScheduleId:
    def test_creates(self):
        ident = ScheduleId("sched-1")
        assert str(ident) == "sched-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            ScheduleId("")


class TestWorkflowDefinitionId:
    def test_creates(self):
        ident = WorkflowDefinitionId("wd-1")
        assert str(ident) == "wd-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            WorkflowDefinitionId("")


class TestWorkflowExecutionId:
    def test_creates(self):
        ident = WorkflowExecutionId("we-1")
        assert str(ident) == "we-1"

    def test_rejects_empty(self):
        with pytest.raises(ValidationError):
            WorkflowExecutionId("")
