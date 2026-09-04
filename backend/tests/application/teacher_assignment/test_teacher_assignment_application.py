"""Teacher Assignment Core — application-layer tests (RATIFIED 2026-08-20).

Covers: R1 Teacher<->Subject capability (set/end/overlap/history),
R2/R3 assignment (PRIMARY / CO_TEACHER / SUBSTITUTE, multiple teachers),
R12 single-active-PRIMARY rule, R4 effective-date history (close + new),
R14 tenant isolation (cross-tenant teacher/group/subject -> NOT_FOUND),
role/interval validation, and historical preservation (no rewrite).
"""

from __future__ import annotations

from datetime import date

from app.application.teacher_assignment.commands import (
    AssignGroupTeacherCommand,
    EndGroupTeacherAssignmentCommand,
    EndTeacherSubjectCapabilityCommand,
    SetTeacherSubjectCapabilityCommand,
)
from app.application.teacher_assignment.handlers import (
    AssignGroupTeacherHandler,
    EndGroupTeacherAssignmentHandler,
    EndTeacherSubjectCapabilityHandler,
    ListGroupAssignmentsHandler,
    SetTeacherSubjectCapabilityHandler,
    _ReferenceValidator,
)
from app.application.teacher_assignment.queries import ListGroupAssignmentsQuery
from app.domains.shared.identifier import GroupId
from app.domains.subject.identifiers import SubjectId
from app.domains.teacher_assignment.repositories.assignment_repository import (
    GroupTeacherAssignmentRepository,
    intervals_overlap,
)
from app.domains.teacher_assignment.repositories.capability_repository import (
    TeacherSubjectCapabilityRepository,
)
from app.domains.teacher_assignment.value_objects import AssignmentRole, CapabilityStatus
from app.domains.teachers.identifiers import TeacherId

TENANT_A = "tenant-a"
TENANT_B = "tenant-b"


class _FakeRefRepo:
    def __init__(self) -> None:
        self._rows: dict[str, object] = {}

    def _put(self, obj) -> None:
        self._rows[str(obj.id)] = obj

    def get_by_id(self, ident):
        return self._rows.get(str(ident))


class _FakeAssignmentRepo(GroupTeacherAssignmentRepository):
    def __init__(self) -> None:
        self.rows = []

    def get_by_id(self, assignment_id):
        return next((a for a in self.rows if str(a.id) == str(assignment_id)), None)

    def list_by_tenant(self, tenant_id):
        return [a for a in self.rows if a.tenant_id == tenant_id]

    def list_by_group(self, tenant_id, group_id):
        return [a for a in self.rows if a.tenant_id == tenant_id and a.group_id == group_id]

    def list_by_teacher(self, tenant_id, teacher_id):
        return [a for a in self.rows if a.tenant_id == tenant_id and a.teacher_id == teacher_id]

    def find_overlapping_primary(self, tenant_id, group_id, effective_from, effective_to):
        return [
            a
            for a in self.rows
            if a.tenant_id == tenant_id
            and a.group_id == group_id
            and a.role == AssignmentRole.PRIMARY
            and intervals_overlap(a.effective_from, a.effective_to, effective_from, effective_to)
        ]

    def add(self, assignment):
        self.rows.append(assignment)

    def update(self, assignment):
        pass


class _FakeCapabilityRepo(TeacherSubjectCapabilityRepository):
    def __init__(self) -> None:
        self.rows = []

    def get_by_id(self, capability_id):
        return next((c for c in self.rows if str(c.id) == str(capability_id)), None)

    def list_by_tenant(self, tenant_id):
        return [c for c in self.rows if c.tenant_id == tenant_id]

    def list_by_teacher(self, tenant_id, teacher_id):
        return [c for c in self.rows if c.tenant_id == tenant_id and c.teacher_id == teacher_id]

    def find_overlapping(self, tenant_id, teacher_id, subject_id, effective_from, effective_to):
        return [
            c
            for c in self.rows
            if c.tenant_id == tenant_id
            and c.teacher_id == teacher_id
            and c.subject_id == subject_id
            and intervals_overlap(c.effective_from, c.effective_to, effective_from, effective_to)
        ]

    def add(self, capability):
        self.rows.append(capability)

    def update(self, capability):
        pass


class _FakeUoW:
    def __init__(self) -> None:
        self.commits = 0

    def commit(self) -> None:
        self.commits += 1


def _refs(tenant_refs):
    """Build a _ReferenceValidator backed by fake teacher/group/subject repos."""
    teachers, groups, subjects = _FakeRefRepo(), _FakeRefRepo(), _FakeRefRepo()
    for tenant, objs in tenant_refs.get("teachers", {}).items():
        for o in objs:
            o.tenant_id = tenant
            teachers._put(o)
    for tenant, objs in tenant_refs.get("groups", {}).items():
        for o in objs:
            o.tenant_id = tenant
            groups._put(o)
    for tenant, objs in tenant_refs.get("subjects", {}).items():
        for o in objs:
            o.tenant_id = tenant
            subjects._put(o)
    return _ReferenceValidator(teachers, groups, subjects)


def _teacher(rid):
    obj = type("T", (), {"id": TeacherId(rid), "tenant_id": ""})()
    return obj


def _group(gid):
    obj = type("G", (), {"id": GroupId(gid), "tenant_id": ""})()
    return obj


def _subject(sid):
    obj = type("S", (), {"id": SubjectId(sid), "tenant_id": ""})()
    return obj


# ---------------------------------------------------------------- assignment

def _assign_handler(repo, validator):
    return AssignGroupTeacherHandler(repo, _FakeUoW(), validator)


def test_assign_primary_and_list():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "groups": {TENANT_A: [_group("g1")]},
                       "subjects": {TENANT_A: [_subject("s1")]}})
    r = _assign_handler(repo, validator).handle(
        AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                  effective_from=date(2026, 1, 1))
    )
    assert r.is_success, r.error_or_none()
    dto = r.unwrap()
    assert dto.role is AssignmentRole.PRIMARY
    assert dto.effective_to is None  # open
    listed = ListGroupAssignmentsHandler(repo).handle(
        ListGroupAssignmentsQuery(tenant_id=TENANT_A, group_id="g1"))
    assert len(listed.unwrap()) == 1


def test_primary_overlap_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1"), _teacher("t2")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    h = _assign_handler(repo, validator)
    assert h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                              effective_from=date(2026, 1, 1))).is_success
    r = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t2",
                                           effective_from=date(2026, 3, 1)))
    assert r.is_failure
    assert r.error_or_none().code == "CONFLICT"  # R12


def test_sequential_primary_history_preserved():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1"), _teacher("t2")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    h = _assign_handler(repo, validator)
    end = EndGroupTeacherAssignmentHandler(repo, _FakeUoW())
    first = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                               effective_from=date(2026, 1, 1)))
    # teacher change (R4): close the previous interval, then assign the new teacher
    closed = end.handle(EndGroupTeacherAssignmentCommand(
        tenant_id=TENANT_A, assignment_id=str(first.unwrap().id), effective_to=date(2026, 6, 30)))
    assert closed.is_success and closed.unwrap().effective_to == date(2026, 6, 30)
    second = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t2",
                                                effective_from=date(2026, 7, 1)))
    assert second.is_success
    rows = repo.list_by_group(TENANT_A, "g1")
    assert len(rows) == 2  # both intervals preserved (R4/R5)
    assert {a.teacher_id for a in rows} == {"t1", "t2"}
    # the closed (historical) first interval is never rewritten
    assert any(a.teacher_id == "t1" and a.effective_to == date(2026, 6, 30) for a in rows)


def test_multiple_co_teachers_allowed():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1"), _teacher("t2")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    h = _assign_handler(repo, validator)
    assert h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                              effective_from=date(2026, 1, 1))).is_success
    r = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t2",
                                           role="CO_TEACHER", effective_from=date(2026, 1, 1)))
    assert r.is_success  # CO_TEACHER coexists with PRIMARY (R3)


def test_substitute_role_allowed():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1"), _teacher("t3")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    h = _assign_handler(repo, validator)
    assert h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                              effective_from=date(2026, 1, 1))).is_success
    r = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t3",
                                           role="SUBSTITUTE", effective_from=date(2026, 3, 1),
                                           effective_to=date(2026, 6, 30)))
    assert r.is_success and r.unwrap().role is AssignmentRole.SUBSTITUTE


def test_cross_tenant_teacher_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_B: [_teacher("t1")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    r = _assign_handler(repo, validator).handle(
        AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                  effective_from=date(2026, 1, 1)))
    assert r.is_failure and r.error_or_none().code == "NOT_FOUND"  # R14 (no data leak)


def test_cross_tenant_group_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "groups": {TENANT_B: [_group("g1")]}})
    r = _assign_handler(repo, validator).handle(
        AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                  effective_from=date(2026, 1, 1)))
    assert r.is_failure and r.error_or_none().code == "NOT_FOUND"


def test_invalid_role_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    r = _assign_handler(repo, validator).handle(
        AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                  role="HEAD", effective_from=date(2026, 1, 1)))
    assert r.is_failure and r.error_or_none().code == "VALIDATION"


def test_invalid_interval_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    r = _assign_handler(repo, validator).handle(
        AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                  effective_from=date(2026, 6, 1),
                                  effective_to=date(2026, 1, 1)))
    assert r.is_failure and r.error_or_none().code == "VALIDATION"


def test_end_already_closed_rejected():
    repo = _FakeAssignmentRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "groups": {TENANT_A: [_group("g1")]}})
    h = _assign_handler(repo, validator)
    end = EndGroupTeacherAssignmentHandler(repo, _FakeUoW())
    first = h.handle(AssignGroupTeacherCommand(tenant_id=TENANT_A, group_id="g1", teacher_id="t1",
                                               effective_from=date(2026, 1, 1)))
    assert end.handle(EndGroupTeacherAssignmentCommand(
        tenant_id=TENANT_A, assignment_id=str(first.unwrap().id),
        effective_to=date(2026, 3, 1))).is_success
    r = end.handle(EndGroupTeacherAssignmentCommand(
        tenant_id=TENANT_A, assignment_id=str(first.unwrap().id),
        effective_to=date(2026, 4, 1)))
    assert r.is_failure and r.error_or_none().code == "VALIDATION"


# ---------------------------------------------------------------- capability

def _cap_handler(repo, validator):
    return SetTeacherSubjectCapabilityHandler(repo, _FakeUoW(), validator)


def test_set_capability_success():
    repo = _FakeCapabilityRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "subjects": {TENANT_A: [_subject("s1")]}})
    r = _cap_handler(repo, validator).handle(
        SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1", subject_id="s1",
                                           effective_from=date(2026, 1, 1), verified_by="admin"))
    assert r.is_success and r.unwrap().status is CapabilityStatus.ACTIVE
    assert r.unwrap().verified_by == "admin"


def test_capability_overlap_rejected():
    repo = _FakeCapabilityRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "subjects": {TENANT_A: [_subject("s1")]}})
    h = _cap_handler(repo, validator)
    assert h.handle(SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1",
                                                       subject_id="s1",
                                                       effective_from=date(2026, 1, 1))).is_success
    r = h.handle(SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1",
                                                    subject_id="s1",
                                                    effective_from=date(2026, 3, 1)))
    assert r.is_failure and r.error_or_none().code == "CONFLICT"


def test_capability_history_preserved():
    repo = _FakeCapabilityRepo()
    validator = _refs({"teachers": {TENANT_A: [_teacher("t1")]},
                       "subjects": {TENANT_A: [_subject("s1")]}})
    h = _cap_handler(repo, validator)
    end = EndTeacherSubjectCapabilityHandler(repo, _FakeUoW())
    first = h.handle(SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1",
                                                        subject_id="s1",
                                                        effective_from=date(2025, 1, 1)))
    assert end.handle(EndTeacherSubjectCapabilityCommand(
        tenant_id=TENANT_A, capability_id=str(first.unwrap().id),
        effective_to=date(2025, 12, 31))).is_success
    second = h.handle(SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1",
                                                         subject_id="s1",
                                                         effective_from=date(2026, 1, 1)))
    assert second.is_success
    assert len(repo.list_by_teacher(TENANT_A, "t1")) == 2  # historical, no overwrite


def test_capability_cross_tenant_teacher_rejected():
    repo = _FakeCapabilityRepo()
    validator = _refs({"teachers": {TENANT_B: [_teacher("t1")]},
                       "subjects": {TENANT_A: [_subject("s1")]}})
    r = _cap_handler(repo, validator).handle(
        SetTeacherSubjectCapabilityCommand(tenant_id=TENANT_A, teacher_id="t1", subject_id="s1",
                                           effective_from=date(2026, 1, 1)))
    assert r.is_failure and r.error_or_none().code == "NOT_FOUND"
