"""ACT-16 §9 — the facts the authorization requires the seed to prove.

§9 asks for tests and names the first two: the seed executes, and a second
execution creates no duplicates. The rest are read off the clauses they belong
to — one test per fact, named for the fact rather than for the function it
calls:

=======  ========================================  =====================================
§9(1)    the seed executes                         ``test_seed_executes``
§9(2)    a second execution duplicates nothing     ``…_second_execution_creates_no_…``
§7       an interrupted run resumes                ``test_interrupted_run_resumes``
§2       an unproven tenant stops the seed         ``test_refuses_to_seed_when_…``
§2       the demo code cannot be ambiguous         ``test_the_demo_code_cannot_be_…``
§6       every seeded row is the demo tenant's     ``test_every_seeded_row_carries_…``
§6       no other tenant's row was touched         ``test_no_other_tenant_row_is_touched``
§4       the forbidden surfaces stay untouched     ``test_forbidden_surfaces_stay_…``
§8       only reachable states are reached         ``test_only_reachable_states_are_…``
§3       every authorized area has data            ``test_every_authorized_area_has_data``
§3       no document data source was invented      ``test_no_document_data_source_was_…``
§5       the demo has one entry point              ``test_the_demo_has_exactly_one_…``
=======  ========================================  =====================================

**The tests re-read the database.** ``seed_all`` returns its own §6 report and
these tests do assert on it — but never only on it, because a test that trusted
the report would be testing the reporter. Every fact below is also established
by querying rows.

**One test, one seed run.** Each test starts from an empty migrated schema (see
``conftest``) and seeds what it needs, so any test can be run alone and none
depends on another's leftovers. The whole module costs about half a minute.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import scripts.demo
from app.application.document_engine.data_sources.builtin_sources import (
    BUILTIN_SOURCES,
)
from app.domains.admission.value_objects.admission_status import AdmissionStatus
from app.domains.enrollment.value_objects.enrollment_status import EnrollmentStatus
from scripts import seed_demo_data
from scripts.demo.academic import seed_placement_path
from scripts.demo.context import (
    DemoContext,
    DemoTenantNotProven,
    resolve_demo_actor,
)
from scripts.demo.runner import SeedResult, inventory, seed_all, seed_people
from scripts.demo.verify import (
    IMMUTABLE_TABLES,
    Fingerprint,
    _fingerprint,
    census,
    check_data_sources,
    existing_tables,
    tenanted_tables,
)
from tests.scripts.demo.conftest import (
    BACKEND_ROOT,
    DemoBed,
    provision_demo_school,
    provision_other_school,
    provision_preconditions,
    rows_in,
    table_counts,
    tenant_fingerprints,
    truncate_all,
)


def returned_ids(result: SeedResult) -> dict[str, tuple[str, ...]]:
    """Every id the pipeline handed back, keyed by the table it went to.

    ``inventory`` is the pipeline's own mapping, reused rather than retyped: a
    test that maintained a second copy would drift from the thing it checks.
    """
    return inventory(
        result.path,
        result.people,
        result.admission,
        result.enrollments,
        result.staff,
        result.learning,
        result.finance,
        result.documents,
    )


def scalars(session: Session, sql: str, **params: object) -> list:
    return list(session.execute(text(sql), params).scalars())


# ---------------------------------------------------------------------------
# §9(1) — the seed executes
# ---------------------------------------------------------------------------


def test_seed_executes(bed: DemoBed) -> None:
    """§9(1) — the pipeline runs to completion and reports §6 PASS.

    The assertions on the returned sets are §8's compact scenario, item by
    item: multiple academic structures, multiple students, a guardian holding
    more than one of them, an admission pipeline, one completed admission
    handed off to Enrollment, active group-assigned enrollments, a teacher
    assignment, a learning session with attendance, a contract/invoice/payment
    and representative documents.
    """
    result = seed_all(bed.session)

    assert result.tenant_id == bed.tenant_id
    assert result.report.ok, result.report.render()
    assert "§6 tenancy verification: PASS" in result.render()

    assert result.path.subject_id and result.path.program_id
    assert result.path.curriculum_id and result.path.group_id
    assert result.path.level_id != result.path.level_2_id
    assert len(result.people.student_ids) == 3
    assert len(result.people.guardian_ids) == 2
    assert len(result.people.link_ids) == 3
    assert len(result.admission.request_ids) == 7
    assert result.admission.enrollment_id
    assert len(result.enrollments.all_ids) == 3
    assert result.staff.teacher_id and result.staff.assignment_id
    assert result.learning.lesson_ids and result.learning.session_id
    assert len(result.learning.attendance_ids) == 3
    assert result.finance.contract_ids and result.finance.invoice_ids
    assert result.finance.payment_ids
    assert result.documents.template_ids and result.documents.certificate_id
    assert result.documents.official_document_id
    assert result.documents.receipt_document_id

    # Every id it handed back resolves to a row — re-read here rather than
    # taken from the report, which makes the same claim from the same process.
    for table, ids in returned_ids(result).items():
        found = scalars(
            bed.session,
            f"SELECT id FROM {table} WHERE id = ANY(:ids)",
            ids=list(ids),
        )
        assert len(found) == len(ids), f"{table}: {len(ids)} returned, {len(found)} found"


# ---------------------------------------------------------------------------
# §9(2)/§7 — idempotency
# ---------------------------------------------------------------------------


def test_second_execution_creates_no_duplicates(bed: DemoBed) -> None:
    """§9(2)/§7 — "a second execution must not create duplicate demo records".

    Three statements, strongest last: the same ids come back, no table gains a
    row, and no row's content moves. The third is what rules out the subtler
    failure — a second run that "found" its rows but rewrote them, bumping
    ``updated_at`` and a version counter on every aggregate it touched.
    """
    first = seed_all(bed.session)
    before = tenant_fingerprints(bed.session, bed.tenant_id)

    second = seed_all(bed.session)
    after = tenant_fingerprints(bed.session, bed.tenant_id)

    assert returned_ids(second) == returned_ids(first)

    grew = {
        table: (old.count, after[table].count)
        for table, old in before.items()
        if old.count != after[table].count
    }
    assert not grew, f"a second run changed row counts: {grew}"

    changed = sorted(
        table for table, old in before.items() if old.digest != after[table].digest
    )
    assert not changed, f"a second run rewrote rows in: {changed}"

    assert second.report.ok, second.report.render()


# ---------------------------------------------------------------------------
# §7 — resumability
# ---------------------------------------------------------------------------


def test_interrupted_run_resumes(bed: DemoBed, act16_engine: Engine) -> None:
    """§7 — an interrupted run resumes instead of replaying into a conflict.

    A clean run establishes the shape. Then the database is emptied and the
    pipeline is *stopped after two steps* — the academic path and the people —
    and run again from the top. It must adopt what the partial run left behind
    and finish to the same shape, not duplicate it and not fail on the rows
    already there.

    The two runs are compared by per-table row count rather than by digest: the
    second database is a different one, so every id in it is new and the digests
    could not match. What rules out a resumed run that quietly forked is the
    ``path``/``people`` comparison above it — the ids the interrupted attempt
    created are the ids the finished run reports, meaning the resumed steps
    adopted those rows instead of creating a second set.
    """
    seed_all(bed.session)
    expected = {
        table: f.count
        for table, f in tenant_fingerprints(bed.session, bed.tenant_id).items()
    }

    # TRUNCATE needs ACCESS EXCLUSIVE, which the session's open read
    # transaction would block; end it first. The tenant cache is process-global
    # and still holds the emptied database's school id, so a stale hit would
    # provision the preconditions under a tenant that no longer exists.
    bed.session.rollback()
    truncate_all(act16_engine)
    bed.session.expunge_all()
    seed_demo_data._TENANT_CACHE.clear()

    tenant_id = provision_demo_school(bed.session)
    provision_other_school(bed.session)
    provision_preconditions(bed.session)

    ctx = DemoContext(
        session=bed.session,
        tenant_id=tenant_id,
        actor_id=resolve_demo_actor(bed.session),
    )
    interrupted_path = seed_placement_path(ctx)
    interrupted_people = seed_people(ctx)

    resumed = seed_all(bed.session)

    assert resumed.report.ok, resumed.report.render()
    assert resumed.path == interrupted_path
    assert resumed.people == interrupted_people
    assert {
        table: f.count
        for table, f in tenant_fingerprints(bed.session, tenant_id).items()
    } == expected


# ---------------------------------------------------------------------------
# §2 — the destination must be proved
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        pytest.param(None, "No school with code", id="no-school"),
        pytest.param(
            {"name": "EduNova Production"}, "does not match", id="wrong-name"
        ),
        pytest.param(
            {"email": "ops@production.example.test"},
            "does not match",
            id="wrong-email",
        ),
    ],
)
def test_refuses_to_seed_when_the_tenant_is_not_proven(
    clean_session: Session,
    overrides: dict[str, object] | None,
    expected_message: str,
) -> None:
    """§2 — "If the seed cannot prove that the target tenant is the dedicated
    demo tenant: STOP."

    Three reachable ways to fail the proof: no row carries the demo code; a row
    carries it under another name; a row carries it under another email. The
    last two are the dangerous ones — a School row *does* exist, and §2's "never
    write to an arbitrary tenant merely because a School row exists" is exactly
    that case.

    No precondition is provisioned beyond the school itself, because the refusal
    must precede everything: ``resolve_demo_tenant`` is the first statement of
    ``seed_all``, ahead of the actor lookup and the "before" snapshot.

    The counts are re-read on the *same* session that attempted the seed and
    without rolling it back, so an uncommitted write would still be visible to
    this reader and would still fail the assertion.
    """
    if overrides is not None:
        provision_demo_school(clean_session, **overrides)
    before = table_counts(clean_session)

    with pytest.raises(DemoTenantNotProven) as raised:
        seed_all(clean_session)

    assert expected_message in str(raised.value)
    assert "ACT-16 §2" in str(raised.value)
    assert table_counts(clean_session) == before


def test_the_demo_code_cannot_be_ambiguous(clean_session: Session) -> None:
    """§2 — the "ambiguous tenant" refusal is unreachable, by constraint.

    ``resolve_demo_tenant`` refuses when more than one school carries the demo
    code, and that branch cannot be exercised because ``schools.code`` is
    UNIQUE: the database rejects the second row. This test asserts the
    constraint rather than manufacturing the impossible state — the guarantee is
    stronger, and §8 forbids inventing states the system cannot reach.
    """
    provision_demo_school(clean_session)
    with pytest.raises(IntegrityError):
        provision_demo_school(clean_session)
    clean_session.rollback()


# ---------------------------------------------------------------------------
# §6 — tenancy
# ---------------------------------------------------------------------------


def test_every_seeded_row_carries_the_demo_tenant(bed: DemoBed) -> None:
    """§6 — "explicit verification that every seeded row has the expected
    tenant_id".

    Two statements. The first is positive and id-by-id: every id the pipeline
    handed back resolves to a row whose tenancy column *is* the demo tenant.
    The second is global and needs no inventory: across every tenanted table in
    the schema, the only tenant ids present are the demo tenant and the bed's
    second school — a row written under a third, invented tenant id would be
    caught even though no step returned its id.
    """
    result = seed_all(bed.session)
    columns = tenanted_tables(bed.session)

    for table, ids in returned_ids(result).items():
        column = columns[table]
        stray = scalars(
            bed.session,
            f"SELECT id FROM {table} "
            f"WHERE id = ANY(:ids) AND {column} IS DISTINCT FROM :tenant",
            ids=list(ids),
            tenant=bed.tenant_id,
        )
        assert not stray, f"{table}: {len(stray)} row(s) outside the demo tenant"

    known = [bed.tenant_id, bed.other_tenant_id]
    for table, column in columns.items():
        unknown = scalars(
            bed.session,
            f"SELECT DISTINCT {column} FROM {table} "
            f"WHERE {column} IS NOT NULL AND {column} <> ALL(:known)",
            known=known,
        )
        assert not unknown, f"{table}: rows under unknown tenant(s) {unknown}"


def test_no_other_tenant_row_is_touched(bed: DemoBed) -> None:
    """§6 — "no other tenant's row was modified".

    The bed's second school owns rows whose subject code and student-code shape
    are the demo's own, so a probe scoped by code instead of by tenant would
    match them; the count-and-digest comparison would then fail here. The
    baseline is asserted non-empty first, because a comparison of nothing to
    nothing passes for the wrong reason.
    """
    before = tenant_fingerprints(bed.session, bed.other_tenant_id)
    owned = sum(len(ids) for table, ids in bed.other_rows.items() if table in before)
    assert sum(f.count for f in before.values()) >= owned > 0

    result = seed_all(bed.session)

    assert tenant_fingerprints(bed.session, bed.other_tenant_id) == before
    assert result.report.other_tenants_present
    assert bed.other_tenant_id in result.report.other_tenant_ids
    for table, ids in bed.other_rows.items():
        found = scalars(
            bed.session,
            f"SELECT id FROM {table} WHERE id = ANY(:ids)",
            ids=list(ids),
        )
        assert len(found) == len(ids), f"{table}: another tenant's row disappeared"


# ---------------------------------------------------------------------------
# §4 — the forbidden surfaces
# ---------------------------------------------------------------------------


def whole_table(session: Session, table: str) -> Fingerprint:
    """Count and digest an entire table, tenancy ignored.

    §4's surfaces are checked whole rather than by complement: a forbidden write
    *inside* the demo tenant is the interesting failure, and a complement digest
    would be blind to exactly that.
    """
    return _fingerprint(session, table, "TRUE", {})


def test_forbidden_surfaces_stay_untouched(bed: DemoBed) -> None:
    """§4 — the surfaces the act forbids, asserted table by table.

    ``IMMUTABLE_TABLES`` is the package's own list of what §4, §2 and GOV-11 §3
    put out of reach, each entry carrying the clause that forbids it; this test
    reads it rather than keeping a second copy. Every one of them must come out
    of the run with the same count *and* the same content — including
    ``schools``, whose two rows the bed created and the seed must never write to
    (§2 resolves a tenant, it never provisions one), and ``alembic_version``,
    which §5 puts beyond a seeder's reach.

    The demo tenant is then asserted to hold *no* rows at all in the tenanted
    ones. That is not implied by immutability: a table empty before the run and
    empty after it would satisfy the digest comparison whether or not the seed
    was capable of writing to it, whereas this states the §4 outcome directly.

    Every listed table must exist, for the same reason as in the §3 test: the bed
    is at migration head, so a name that does not resolve is a stale name, and a
    forbidden surface whose name has drifted is a surface nothing is guarding.
    """
    present = set(existing_tables(bed.session))
    guarded = sorted(IMMUTABLE_TABLES)
    assert not [t for t in guarded if t not in present], "stale table name in §4's list"

    before = {table: whole_table(bed.session, table) for table in guarded}

    seed_all(bed.session)

    after = {table: whole_table(bed.session, table) for table in guarded}
    changed = sorted(t for t in guarded if before[t] != after[t])
    assert not changed, "\n".join(
        f"{t}: {IMMUTABLE_TABLES[t]} — {before[t]} became {after[t]}" for t in changed
    )

    columns = tenanted_tables(bed.session)
    for table in guarded:
        if table in columns:
            assert rows_in(bed.session, table, bed.tenant_id) == 0, (
                f"{table}: {IMMUTABLE_TABLES[table]}"
            )


# ---------------------------------------------------------------------------
# §8 — realistic, and only reachable
# ---------------------------------------------------------------------------

RESTING_ADMISSION_STATUSES = {
    AdmissionStatus.NEW,
    AdmissionStatus.WAITING,
    AdmissionStatus.CONTACTED,
    AdmissionStatus.DEFERRED,
    AdmissionStatus.DECLINED,
    AdmissionStatus.CANCELLED,
    AdmissionStatus.ENROLLED,
}


def test_only_reachable_states_are_reached(bed: DemoBed) -> None:
    """§8 — "Do not invent invalid or impossible state combinations."

    Four properties, each read from the rows rather than from the step that
    wrote them:

    * the admission requests rest in the states §8 asks to be represented, one
      each, and every one of them is a state the shipped enum declares;
    * every recorded transition is an edge ``AdmissionStatus.can_transition_to``
      allows — the matrix is the authority, so a step that reached a real state
      by an impossible route still fails here;
    * every enrollment is ACTIVE with a non-null ``current_group_id``, which is
      OD-G7's occupancy definition and the reason the group reads as occupied
      without anything enforcing capacity;
    * the ENROLLED request points at the student the People step created —
      ADR-033 E-1: Admission never materializes a student.
    """
    result = seed_all(bed.session)
    session = bed.session

    statuses = scalars(
        session,
        "SELECT status FROM admission_requests WHERE tenant_id = :tenant",
        tenant=bed.tenant_id,
    )
    assert sorted(statuses) == sorted(s.value for s in RESTING_ADMISSION_STATUSES)

    edges = session.execute(
        text(
            "SELECT from_status, to_status FROM admission_request_status_history "
            "WHERE tenant_id = :tenant"
        ),
        {"tenant": bed.tenant_id},
    ).all()
    assert edges, "no transition was recorded, so none can be checked"
    for from_status, to_status in edges:
        assert from_status is not None, f"a history row has no origin: {to_status}"
        assert AdmissionStatus(from_status).can_transition_to(
            AdmissionStatus(to_status)
        ), f"{from_status} -> {to_status} is not an edge the shipped matrix allows"

    enrollments = session.execute(
        text(
            "SELECT status, current_group_id FROM enrollments WHERE tenant_id = :tenant"
        ),
        {"tenant": bed.tenant_id},
    ).all()
    assert len(enrollments) == len(result.enrollments.all_ids)
    for status, group_id in enrollments:
        assert status == EnrollmentStatus.ACTIVE
        assert str(group_id) == result.path.group_id

    enrolled_student = scalars(
        session,
        "SELECT student_id FROM admission_requests "
        "WHERE tenant_id = :tenant AND status = :status",
        tenant=bed.tenant_id,
        status=AdmissionStatus.ENROLLED.value,
    )
    assert [str(s) for s in enrolled_student] == [result.people.applicant_student_id]


# ---------------------------------------------------------------------------
# §3 — the authorized areas, and only those
# ---------------------------------------------------------------------------

# Each authorized area of §3, mapped to the tables that prove the demo actually
# exercises it. Written out per area rather than derived from the seed's own
# inventory, because the point is to check the act's list against the database —
# ``inventory`` would agree with the seed by construction, and it deliberately
# omits the rows no step hands back (status history, contact attempts, placement
# records, group assignments, snapshots, audit events, configs).
AUTHORIZED_AREAS: dict[str, tuple[str, ...]] = {
    "academic": ("subjects", "programs", "curricula", "levels", "groups"),
    "students & guardians": ("students", "guardians", "student_guardians"),
    "admission": (
        "admission_requests",
        "admission_request_status_history",
        "admission_contact_attempts",
        "admission_placement_tests",
        "admission_placement_results",
        "admission_placement_level_overrides",
        "admission_management_decisions",
    ),
    "enrollment": ("enrollments", "enrollment_group_assignments"),
    "teachers": ("teachers", "group_teacher_assignment"),
    "learning & attendance": ("lessons", "learning_sessions", "attendance_records"),
    "finance": ("financial_contracts", "invoices", "payments"),
    "documents & reporting": (
        "templates",
        "template_versions",
        "template_definitions",
        "report_definitions",
        "official_documents",
        "official_document_snapshots",
        "document_generation_requests",
        "certificates",
        "completion_policies",
        "receipt_configs",
        "certificate_configs",
    ),
}


def test_every_authorized_area_has_data(bed: DemoBed) -> None:
    """§3 — every area the act authorizes is actually represented.

    §9's other facts are all negative — nothing forbidden, nothing duplicated,
    nothing outside the tenant. This one is the positive counterpart: an empty
    seed would pass every other test in this module. The census comes from
    ``verify``, so what is asserted is the same demo-tenant scan the report
    prints.

    ``refunds`` is deliberately absent from the list above. §3 authorizes a
    refund record "ONLY if the existing verified finance surface supports a safe
    demo record", which makes it the one conditional row in the act; requiring it
    here would turn a permission into an obligation. Fact 1 confirms the refund
    the seed does produce, by id.

    A table listed here but absent from the census is a failure, not a skip: the
    bed migrates to head, so a name that does not resolve is a wrong name.
    """
    seed_all(bed.session)
    counts = census(bed.session, bed.tenant_id)

    empty: dict[str, list[str]] = {}
    for area, tables in AUTHORIZED_AREAS.items():
        for table in tables:
            assert table in counts, f"{area}: no tenanted table named {table!r}"
            if not counts[table]:
                empty.setdefault(area, []).append(table)
    assert not empty, f"authorized areas with no demo data: {empty}"


def test_no_document_data_source_was_invented(bed: DemoBed) -> None:
    """§3 — "Do NOT invent document types or workflows."

    The T0 data-source catalogue is the one place the demo could smuggle in a
    document capability: it is per-tenant, and the shipped engine materializes it
    on first use from ``BUILTIN_SOURCES``. So the check is membership — every
    ``source_code`` the demo tenant holds must be one the shipped mapping
    declares — and the code set must be non-empty, or the check would pass on a
    tenant that never generated a document at all.

    The last block gives the check teeth: an invented code is inserted directly,
    and ``check_data_sources`` must name it. Without that, a checker that always
    returned ``[]`` would look identical from here. The row is rolled back, so
    the assertion above it stays true of the seeded database.
    """
    result = seed_all(bed.session)
    assert check_data_sources(bed.session, bed.tenant_id) == []

    codes = set(
        scalars(
            bed.session,
            "SELECT source_code FROM document_data_sources WHERE tenant_id = :tenant",
            tenant=bed.tenant_id,
        )
    )
    assert codes, "the demo tenant holds no T0 sources, so nothing was checked"
    assert codes <= set(BUILTIN_SOURCES)
    assert result.report.ok

    bed.session.execute(
        text(
            "INSERT INTO document_data_sources "
            "(id, tenant_id, source_code, result_schema, parameters, "
            "required_capability, retrieval_ref, is_active, created_at, updated_at) "
            "VALUES (:id, :tenant, 'INVENTED_SOURCE', '{}', '[]', "
            "'documents.read', 'invented.rows', true, now(), now())"
        ),
        {"id": str(uuid.uuid4()), "tenant": bed.tenant_id},
    )
    assert any(
        "INVENTED_SOURCE" in violation
        for violation in check_data_sources(bed.session, bed.tenant_id)
    )
    bed.session.rollback()


# ---------------------------------------------------------------------------
# §5 — one initialization path
# ---------------------------------------------------------------------------


def test_the_demo_has_exactly_one_entry_point() -> None:
    """§5 — "Do NOT create a parallel database initialization architecture."

    The other facts in this module are about rows; this one is about the shape of
    the package, because that is the shape §5 constrains and nothing at runtime
    would notice it changing. ``scripts/seed_demo_data.py`` is the single
    operator-facing command: no module of ``scripts.demo`` is runnable on its own
    (no ``__main__.py``, no ``if __name__ == "__main__"`` block), and the only
    two files that mention ``seed_all`` are the one that defines it and the one
    that calls it.

    A second entry point would not fail any other test here — it would simply
    mean the act's "exactly one demo initialization path" had quietly stopped
    being true.
    """
    package = Path(scripts.demo.__file__).parent
    assert not (package / "__main__.py").exists()

    modules = sorted(package.glob("*.py"))
    assert len(modules) >= 12, f"only {len(modules)} modules found in {package}"
    for module in modules:
        source = module.read_text(encoding="utf-8")
        assert "__main__" not in source, f"{module.name} is runnable on its own"

    callers = sorted(
        path.relative_to(BACKEND_ROOT).as_posix()
        for path in (BACKEND_ROOT / "scripts").rglob("*.py")
        if "seed_all(" in path.read_text(encoding="utf-8")
    )
    assert callers == ["scripts/demo/runner.py", "scripts/seed_demo_data.py"]
