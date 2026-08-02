from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest

from app.domains.shared.id_generator import IIdGenerator, UuidIdGenerator
from app.domains.shared.identifier import (
    AssessmentId,
    AttendanceId,
    BillingAccountId,
    CashSessionId,
    EnrollmentId,
    GroupId,
    Identifier,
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


class TestUuidIdGenerator:
    def test_returns_correct_type(self):
        generator = UuidIdGenerator()
        result = generator.new_id(EnrollmentId)
        assert isinstance(result, EnrollmentId)

    def test_returns_valid_uuid_format(self):
        generator = UuidIdGenerator()
        result = generator.new_id(EnrollmentId)
        UUID(str(result), version=4)

    def test_generated_value_is_not_empty(self):
        generator = UuidIdGenerator()
        result = generator.new_id(EnrollmentId)
        assert len(str(result)) == 36

    def test_uniqueness(self):
        generator = UuidIdGenerator()
        ids = {generator.new_id(EnrollmentId) for _ in range(100)}
        assert len(ids) == 100

    def test_multiple_subtypes(self):
        generator = UuidIdGenerator()
        enrollment_id = generator.new_id(EnrollmentId)
        person_id = generator.new_id(PersonId)
        group_id = generator.new_id(GroupId)
        assert isinstance(enrollment_id, EnrollmentId)
        assert isinstance(person_id, PersonId)
        assert isinstance(group_id, GroupId)
        assert enrollment_id != person_id
        assert enrollment_id != group_id

    @pytest.mark.parametrize(
        "id_type",
        [
            PersonId,
            UserId,
            RoleId,
            PermissionId,
            ProgramId,
            EnrollmentId,
            GroupId,
            AssessmentId,
            LessonId,
            AttendanceId,
            BillingAccountId,
            CashSessionId,
            PaymentRequestId,
            ScheduleId,
            WorkflowDefinitionId,
            WorkflowExecutionId,
        ],
    )
    def test_all_identifier_types(self, id_type: type[Identifier]) -> None:
        generator = UuidIdGenerator()
        result = generator.new_id(id_type)
        assert isinstance(result, id_type)
        UUID(str(result), version=4)

    def test_invalid_type_raises_type_error(self):
        generator = UuidIdGenerator()
        with pytest.raises(TypeError, match="Identifier"):
            generator.new_id(str)  # type: ignore[arg-type]

    def test_concurrent_generation(self):
        generator = UuidIdGenerator()
        num_threads = 10
        ids_per_thread = 50

        def generate_ids() -> set[EnrollmentId]:
            return {generator.new_id(EnrollmentId) for _ in range(ids_per_thread)}

        with ThreadPoolExecutor(max_workers=num_threads) as pool:
            futures = [pool.submit(generate_ids) for _ in range(num_threads)]

        all_ids: set[EnrollmentId] = set()
        for f in futures:
            all_ids |= f.result()

        assert len(all_ids) == num_threads * ids_per_thread

    def test_implements_interface(self):
        generator = UuidIdGenerator()
        assert isinstance(generator, IIdGenerator)
