"""BCMP-009 (Subjects BC) — domain tests (ADR-036 §4/§5).

Covers: the ratified catalog (Subject — 1:1 with the production
``subjects`` table; NO course/curriculum/subject-category vocabulary),
the ratified lifecycle (``is_active`` boolean ONLY — created active,
deactivate = soft-terminal replacement for delete per ADR-036 R-1,
reactivate restores), the frozen v1 event catalog (SubjectCreated /
SubjectUpdated / SubjectDeactivated / SubjectActivated — tenant_id on
every event), tenant-by-construction, and version increments.
"""

from __future__ import annotations


from app.domains.subject.entities.subject import Subject
from app.domains.subject.events.subject_activated import SubjectActivated
from app.domains.subject.events.subject_created import SubjectCreated
from app.domains.subject.events.subject_deactivated import SubjectDeactivated
from app.domains.subject.events.subject_updated import SubjectUpdated
from app.domains.subject.identifiers import SubjectId

TENANT = "school-1"


def _subject(**kw) -> Subject:
    base = {
        "tenant_id": TENANT,
        "code": "MATH",
        "name": "Mathematics",
    }
    base.update(kw)
    return Subject.create(**base)


class TestSubjectCreate:
    def test_create_lands_active_with_display_fields(self) -> None:
        subject = _subject(
            description="Algebra & geometry",
            display_order=3,
            color="#ff0000",
            icon="math-icon",
        )
        assert subject.id is not None
        assert isinstance(subject.id, SubjectId)
        assert subject.tenant_id == TENANT
        assert subject.code == "MATH"
        assert subject.name == "Mathematics"
        assert subject.description == "Algebra & geometry"
        assert subject.display_order == 3
        assert subject.color == "#ff0000"
        assert subject.icon == "math-icon"
        # Legacy schema default: created subjects land is_active=true
        assert subject.is_active is True
        assert subject.version == 1

    def test_create_publishes_subject_created_with_tenant(self) -> None:
        subject = _subject()
        events = subject.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, SubjectCreated)
        assert event.tenant_id == TENANT
        assert event.subject_id == str(subject.id)
        assert event.code == "MATH"
        assert event.name == "Mathematics"
        assert event.is_active is True


class TestSubjectUpdate:
    def test_update_changes_fields_and_emits_event(self) -> None:
        subject = _subject()
        subject.pull_events()  # drain SubjectCreated
        subject.update(
            name="Pure Mathematics",
            display_order=5,
            color="#00ff00",
        )
        assert subject.name == "Pure Mathematics"
        assert subject.display_order == 5
        assert subject.color == "#00ff00"
        assert subject.is_active is True  # update never touches is_active
        assert subject.version == 2
        events = subject.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, SubjectUpdated)
        assert event.tenant_id == TENANT
        assert event.subject_id == str(subject.id)
        assert event.name == "Pure Mathematics"
        assert event.is_active is True

    def test_update_changes_description(self) -> None:
        subject = _subject()
        subject.update(description="New description")
        assert subject.description == "New description"


class TestSubjectDeactivate:
    def test_deactivate_is_soft_terminal(self) -> None:
        subject = _subject()
        subject.pull_events()  # drain SubjectCreated
        subject.deactivate()
        assert subject.is_active is False
        assert subject.version == 2
        events = subject.pull_events()
        assert len(events) == 1
        event = events[0]
        assert isinstance(event, SubjectDeactivated)
        assert event.tenant_id == TENANT
        assert event.subject_id == str(subject.id)

    def test_activate_restores(self) -> None:
        subject = _subject()
        subject.pull_events()  # drain SubjectCreated
        subject.deactivate()
        subject.activate()
        assert subject.is_active is True
        assert subject.version == 3
        events = subject.pull_events()
        assert [type(e) for e in events] == [
            SubjectDeactivated,
            SubjectActivated,
        ]

    def test_deactivate_then_activate_event_catalog(self) -> None:
        subject = _subject()
        subject.pull_events()  # drain SubjectCreated
        subject.deactivate()
        subject.activate()
        pulled = subject.pull_events()
        assert [type(e) for e in pulled] == [SubjectDeactivated, SubjectActivated]
        # Re-pull is empty — events are drained once.
        assert subject.pull_events() == []


class TestTenantByConstruction:
    def test_tenant_is_invariant(self) -> None:
        subject = _subject(tenant_id="school-a")
        assert subject.tenant_id == "school-a"
        pulled = subject.pull_events()
        assert pulled[0].tenant_id == "school-a"
        assert pulled[0].is_active is True