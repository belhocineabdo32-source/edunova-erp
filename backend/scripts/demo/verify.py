"""ACT-16 §6 — tenancy verification, asked of the database rather than the code.

§6 requires "explicit verification that every seeded row has the expected
``tenant_id``, no other tenant's row was modified, no existing non-demo
tenant row was modified". This module answers that from ``information_schema``
instead of from a hand-written list of tables, so the answer cannot drift away
from the schema: every table carrying a tenancy column is checked, including
the ones no seed step names.

**Two checks, and together they close.**

1. *Positive* — every id a seed step returned is loaded and its tenancy column
   compared with the proven demo tenant. That is the literal §6 reading, and it
   fails loudly on an absent row as well as on a wrong tenant.

2. *Negative* — a fingerprint (row count plus an order-independent digest of
   every column of every row) of the **complement** of the demo tenant, taken
   before the seed and again after. Any row created, modified or deleted
   outside the demo tenant changes it.

The second check is what makes the pair complete rather than a spot check. The
seed writes rows no inventory names — status history, audit events, document
snapshots, group assignments — and (2) covers them by construction: a row is
either inside the demo tenant or in the complement, and the complement did not
move. A row that landed with a NULL tenancy column is in the complement too
(``IS DISTINCT FROM``), so "forgot to scope it" is caught rather than missed.

**A third check, beyond §6.** ``IMMUTABLE_TABLES`` fingerprints entire tables
the seed must not write a single row to — the tenant registry itself (§2: the
seed never provisions its own destination), the role and permission catalogues
(§4: "no new role/permission"), and the surfaces §3 does not authorize. §6 does
not ask for this; §4 does, and a digest is the cheapest way to make a forbidden
write impossible to overlook.

**A fourth, for one table that legitimately grows.** The Document Engine
provisions its built-in T0 data-source catalogue per tenant on first use, so
``document_data_sources`` cannot be held immutable without calling the shipped
engine's own behaviour a violation. What §3 actually forbids there is inventing
a source, so ``check_data_sources`` asserts every row's ``source_code`` is one
``BUILTIN_SOURCES`` declares — a membership test, which is the invariant that
survives the engine provisioning as many rows as it likes.

**What this cannot prove.** The digest is a *within-run* comparison: it means
something only between a ``snapshot`` taken before the seed and one taken after
against the same database. And a database holding exactly one school has no
other tenant to protect — there, check (2) degrades to the still-useful "the
seed created nothing outside the demo tenant", and the report says so rather
than dressing it up as cross-tenant isolation.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.application.document_engine.data_sources.builtin_sources import (
    BUILTIN_SOURCES,
)

# The tenancy column, in resolution order. ``tenant_id`` is the ADR-027 name
# every bounded context uses; ``school_id`` is the legacy column on the tables
# that predate it (``users`` carries only that one). A table having both is
# scoped by ``tenant_id``, which is the column the certified repositories filter
# on.
TENANCY_COLUMNS = ("tenant_id", "school_id")

# Tables the seed must not write a single row to, each with the clause that
# forbids it. Whole-table digests, not complement digests: a forbidden write
# inside the demo tenant is exactly the interesting failure.
IMMUTABLE_TABLES: Mapping[str, str] = {
    # §2 — the seed resolves its destination and never provisions one.
    "schools": "§2 the demo tenant is resolved, never created",
    # §4 — "no new role/permission".
    "identity_roles": "§4 no new role",
    "identity_role_permissions": "§4 no new permission",
    "permissions": "§4 no new permission (legacy RBAC)",
    "roles": "§4 no new role (legacy RBAC)",
    "role_permissions": "§4 no new permission (legacy RBAC)",
    "user_roles": "§4 no new role assignment (legacy RBAC)",
    # The seed is the system, not a session: it never authenticates.
    "identity_sessions": "the seed never logs anyone in",
    # §5 — "do NOT create a parallel database initialization architecture".
    "alembic_version": "§5 the seed never migrates the schema",
    # GOV-11 §3 — teacher↔subject capability stays unseeded.
    "teacher_subject_capability": "GOV-11 §3 capability is not a demo surface",
    # §3 lists the seedable areas; assessment is not one of them.
    "assessments": "§3 assessment is not an authorized demo area",
    "assessment_results": "§3 assessment is not an authorized demo area",
    "assessment_notes": "§3 assessment is not an authorized demo area",
    # §3 — the demo teaches in a Group; the legacy Class surface stays empty.
    "classes": "§3 the demo cohort is a Group, not a Class",
    # A2 catalogue content is not demo data: it is reference data with its own
    # loaders, and §3 does not authorize seeding it.
    "book_source_books": "§3 book catalogue is reference data",
    "book_products": "§3 book catalogue is reference data",
    "book_packages": "§3 book catalogue is reference data",
    "book_package_items": "§3 book catalogue is reference data",
}

# ``document_data_sources`` is deliberately *not* immutable above. The shipped
# engine provisions the built-in T0 catalogue per tenant on first use
# (``provision_builtin_sources`` — idempotent, content taken from
# ``BUILTIN_SOURCES``), so the demo tenant acquires those rows the same way any
# tenant does the first time it generates a document. What §3 forbids is
# *inventing* a source, so that is what gets checked: every row in the demo
# tenant must carry a code the built-in catalogue declares.
_DATA_SOURCE_TABLE = "document_data_sources"

_SAFE_IDENTIFIER = re.compile(r"^[a-z_][a-z0-9_]*$")

class TenancyViolation(RuntimeError):
    """A seeded row broke §6. Raised so a caller cannot ignore the report."""


@dataclass(frozen=True)
class Fingerprint:
    """How many rows a predicate selects, and what they contain.

    ``digest`` is order-independent: every row is hashed on its full text
    representation and the hashes are hashed in sorted order, so the value
    depends on content alone — not on insertion order, not on the plan the
    planner happened to pick.
    """

    count: int
    digest: str


@dataclass(frozen=True)
class Snapshot:
    """The state the seed must not disturb, as of one moment.

    ``foreign`` fingerprints the complement of the demo tenant per tenanted
    table; ``immutable`` fingerprints whole tables from ``IMMUTABLE_TABLES``.
    ``null_rows`` and ``other_tenant_ids`` exist so the report can say what the
    complement actually contains instead of implying it is another school's
    data: a global catalogue row with no tenancy value is in the complement too.
    """

    tenant_id: str
    foreign: Mapping[str, Fingerprint]
    immutable: Mapping[str, Fingerprint]
    null_rows: int = 0
    other_tenant_ids: tuple[str, ...] = ()

    @property
    def foreign_rows(self) -> int:
        return sum(f.count for f in self.foreign.values())

    @property
    def other_tenants_present(self) -> bool:
        """Whether a second tenant exists for check (2) to protect.

        False in a single-school database. The check still runs — it then
        proves the seed created nothing outside the demo tenant — but the
        report must not claim cross-tenant isolation it never observed.
        """
        return bool(self.other_tenant_ids)



@dataclass(frozen=True)
class Report:
    """The §6 verdict, printable and raisable."""

    tenant_id: str
    tenanted_tables: Mapping[str, str]
    untenanted_tables: tuple[str, ...]
    census: Mapping[str, int]
    rows_checked: int
    foreign_rows: int
    null_rows: int
    other_tenant_ids: tuple[str, ...]
    violations: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.violations

    @property
    def other_tenants_present(self) -> bool:
        return bool(self.other_tenant_ids)

    def raise_if_violated(self) -> None:
        if self.violations:
            raise TenancyViolation(
                "ACT-16 §6 verification failed:\n  - "
                + "\n  - ".join(self.violations)
            )


    def render(self) -> str:
        """A short, honest paragraph — including what was *not* proven."""
        seeded = sum(self.census.values())
        unchecked = tuple(
            t for t in self.untenanted_tables if t not in IMMUTABLE_TABLES
        )
        lines = [
            f"§6 tenancy verification: {'PASS' if self.ok else 'FAIL'}",
            f"  demo tenant       : {self.tenant_id}",
            f"  tenanted tables   : {len(self.tenanted_tables)} scanned",
            (
                f"  demo-tenant rows  : {seeded} across "
                f"{sum(1 for n in self.census.values() if n)} tables"
            ),
            (
                f"  returned ids      : {self.rows_checked} loaded and confirmed "
                "in the demo tenant"
            ),
            f"  immutable tables  : {len(IMMUTABLE_TABLES)} digest-checked",
            (
                f"  untenanted tables : {len(self.untenanted_tables)} have no "
                f"tenancy column; "
                f"{len(self.untenanted_tables) - len(unchecked)} of them are "
                "digest-checked above, leaving "
                + (
                    f"{', '.join(unchecked)} unverifiable by tenancy (the seed "
                    "writes the demo teacher's principal there; its tenant link "
                    "lands in identity_role_assignments, which IS tenanted and "
                    "IS checked)"
                    if unchecked
                    else "none unverified"
                )
            ),
        ]


        if self.other_tenants_present:
            lines.append(
                f"  other tenants     : {len(self.other_tenant_ids)} other "
                f"school(s); {self.foreign_rows} rows outside the demo tenant, "
                "unchanged (count + digest)"
            )
        else:
            lines.append(
                "  other tenants     : none in this database — the complement "
                f"check ({self.foreign_rows} rows, of which {self.null_rows} "
                "global with no tenancy value) proves the seed wrote nothing "
                "outside the demo tenant, not that a second school was protected"
            )

        for violation in self.violations:
            lines.append(f"  VIOLATION         : {violation}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# The schema, read from the catalogue
# ---------------------------------------------------------------------------


def _safe(identifier: str) -> str:
    """Guard a catalogue-sourced name before it reaches a SQL string.

    Table names here come from ``information_schema``, never from a caller, so
    this cannot fail in practice — which is exactly why it is cheap to keep:
    the interpolation below is then defensible on inspection rather than on
    trust.
    """
    if not _SAFE_IDENTIFIER.match(identifier):
        raise ValueError(f"Refusing to interpolate identifier {identifier!r}")
    return identifier


def tenanted_tables(session: Session) -> dict[str, str]:
    """Every table that scopes by tenant, mapped to the column it scopes by."""
    rows = session.execute(
        text(
            """
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public' AND column_name = ANY(:columns)
            """
        ),
        {"columns": list(TENANCY_COLUMNS)},
    ).all()
    found: dict[str, str] = {}
    for table, column in rows:
        current = found.get(table)
        if current is None or TENANCY_COLUMNS.index(column) < TENANCY_COLUMNS.index(
            current
        ):
            found[table] = column
    return dict(sorted(found.items()))


def untenanted_tables(session: Session) -> tuple[str, ...]:
    """Tables with no tenancy column — named so the coverage claim is exact.

    These are global by design: the schema registry (``alembic_version``), the
    tenant registry (``schools``), the permission catalogue, and the Identity
    tables that hold a principal rather than a tenant's row (ADR-027 §4 puts
    the tenant link in ``identity_role_assignments``, which *is* tenanted and
    therefore *is* checked).
    """
    rows = session.execute(
        text(
            """
            SELECT t.table_name
            FROM information_schema.tables t
            WHERE t.table_schema = 'public' AND t.table_type = 'BASE TABLE'
              AND NOT EXISTS (
                    SELECT 1 FROM information_schema.columns c
                    WHERE c.table_schema = 'public'
                      AND c.table_name = t.table_name
                      AND c.column_name = ANY(:columns))
            ORDER BY 1
            """
        ),
        {"columns": list(TENANCY_COLUMNS)},
    ).scalars()
    return tuple(rows)


# ---------------------------------------------------------------------------
# Fingerprints
# ---------------------------------------------------------------------------


def _fingerprint(
    session: Session, table: str, predicate: str, params: dict[str, object]
) -> Fingerprint:
    """Count and digest the rows of ``table`` that satisfy ``predicate``.

    ``row::text`` renders every column, so an UPDATE to any of them — including
    ``updated_at`` and a version counter — moves the digest. Deletes and inserts
    move the count as well.
    """
    row = session.execute(
        text(
            f"SELECT count(*) AS n, "
            f"coalesce(md5(string_agg(md5(t::text), '' ORDER BY md5(t::text))), '') "
            f"AS digest FROM {_safe(table)} t WHERE {predicate}"
        ),
        params,
    ).one()
    return Fingerprint(count=int(row.n), digest=str(row.digest))


def snapshot(session: Session, tenant_id: str) -> Snapshot:
    """Fingerprint everything the seed is forbidden to change.

    Call once before the first write and once after the last one. Between the
    two, ``check_isolation`` and ``check_immutable`` turn the pair into §6's
    "no other tenant's row was modified".
    """
    foreign: dict[str, Fingerprint] = {}
    null_rows = 0
    for table, column in tenanted_tables(session).items():
        foreign[table] = _fingerprint(
            session,
            table,
            f"t.{_safe(column)} IS DISTINCT FROM :tenant",
            {"tenant": tenant_id},
        )
        null_rows += int(
            session.execute(
                text(
                    f"SELECT count(*) FROM {_safe(table)} t "
                    f"WHERE t.{_safe(column)} IS NULL"
                )
            ).scalar_one()
        )
    present = set(existing_tables(session))
    immutable = {
        table: _fingerprint(session, table, "TRUE", {})
        for table in IMMUTABLE_TABLES
        if table in present
    }
    return Snapshot(
        tenant_id=tenant_id,
        foreign=foreign,
        immutable=immutable,
        null_rows=null_rows,
        other_tenant_ids=other_tenant_ids(session, tenant_id),
    )


def other_tenant_ids(session: Session, tenant_id: str) -> tuple[str, ...]:
    """The other tenants in this database, from the registry that defines them.

    ADR-027 makes tenant id and school id the same value, 1:1, so the schools
    table *is* the tenant list. Reading it beats deriving "another tenant" from
    stray tenancy values, which would count a global catalogue row (tenancy
    NULL) as a school.
    """
    rows = session.execute(
        text("SELECT id FROM schools WHERE id IS DISTINCT FROM :tenant ORDER BY 1"),
        {"tenant": tenant_id},
    ).scalars()
    return tuple(str(row) for row in rows)



def existing_tables(session: Session) -> tuple[str, ...]:
    """Base tables actually present, so a not-yet-migrated table is skipped
    rather than mistaken for a violation."""
    rows = session.execute(
        text(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
        )
    ).scalars()
    return tuple(rows)


def census(session: Session, tenant_id: str) -> dict[str, int]:
    """Demo-tenant row counts per table — what the seed actually left behind."""
    counts: dict[str, int] = {}
    for table, column in tenanted_tables(session).items():
        counts[table] = int(
            session.execute(
                text(
                    f"SELECT count(*) FROM {_safe(table)} t "
                    f"WHERE t.{_safe(column)} = :tenant"
                ),
                {"tenant": tenant_id},
            ).scalar_one()
        )
    return counts


# ---------------------------------------------------------------------------
# The three checks
# ---------------------------------------------------------------------------


def check_rows(
    session: Session,
    tenant_id: str,
    inventory: Mapping[str, Sequence[str]],
) -> list[str]:
    """§6a — every id the seed returned is in the demo tenant.

    ``inventory`` maps a table name to the ids a seed step said it put there.
    An id that resolves to no row is a violation too: a seed that reports an id
    it did not persist is not verifiable, whatever the tenancy says.
    """
    columns = tenanted_tables(session)
    violations: list[str] = []
    for table, ids in sorted(inventory.items()):
        column = columns.get(table)
        if column is None:
            violations.append(
                f"{table}: the inventory names a table with no tenancy column, "
                "so its rows cannot be attributed to the demo tenant"
            )
            continue
        for row_id in ids:
            found = session.execute(
                text(
                    f"SELECT t.{_safe(column)} AS tenant "
                    f"FROM {_safe(table)} t WHERE t.id = :id"
                ),
                {"id": row_id},
            ).scalar_one_or_none()
            if found is None:
                violations.append(
                    f"{table}.id={row_id}: the seed returned this id but no such "
                    "row exists"
                )
            elif str(found) != tenant_id:
                violations.append(
                    f"{table}.id={row_id}: {column}={found!r}, expected "
                    f"{tenant_id!r}"
                )
    return violations


def check_isolation(before: Snapshot, after: Snapshot) -> list[str]:
    """§6b/§6c — nothing outside the demo tenant was created, changed or removed.

    Compares the complement fingerprints. A table that appeared between the two
    snapshots is reported rather than ignored: the seed must not create tables
    either (§5).
    """
    if before.tenant_id != after.tenant_id:
        return [
            (
                f"snapshots describe different tenants ({before.tenant_id!r} then "
                f"{after.tenant_id!r}) and cannot be compared"
            )
        ]

    violations: list[str] = []
    for table in sorted(set(before.foreign) | set(after.foreign)):
        old = before.foreign.get(table)
        new = after.foreign.get(table)
        if old is None:
            violations.append(f"{table}: table did not exist before the seed ran")
        elif new is None:
            violations.append(f"{table}: table disappeared while the seed ran")
        elif old.count != new.count:
            violations.append(
                f"{table}: rows outside the demo tenant went from {old.count} to "
                f"{new.count}"
            )
        elif old.digest != new.digest:
            violations.append(
                f"{table}: {old.count} row(s) outside the demo tenant were "
                "modified in place"
            )
    return violations


def check_immutable(before: Snapshot, after: Snapshot) -> list[str]:
    """§2/§4 — the tables the seed must not write at all did not move."""
    violations: list[str] = []
    for table, reason in IMMUTABLE_TABLES.items():
        old = before.immutable.get(table)
        new = after.immutable.get(table)
        if old is None or new is None:
            continue  # not present in this database; nothing to protect
        if old.count != new.count:
            violations.append(
                f"{table}: {old.count} -> {new.count} rows, but {reason}"
            )
        elif old.digest != new.digest:
            violations.append(f"{table}: rows were modified, but {reason}")
    return violations


def check_data_sources(session: Session, tenant_id: str) -> list[str]:
    """§3 — "do NOT invent document types": every T0 source is code-declared.

    The shipped engine provisions this catalogue itself, per tenant, from
    ``BUILTIN_SOURCES``; a row whose ``source_code`` is not in that mapping did
    not come from the shipped code and is exactly what §3 forbids. Checked as a
    membership test rather than as immutability, because the provisioning is the
    engine's normal first-use behaviour, not a seed write.
    """
    if _DATA_SOURCE_TABLE not in existing_tables(session):
        return []
    codes = {
        str(row.source_code)
        for row in session.execute(
            text(
                f"SELECT source_code FROM {_safe(_DATA_SOURCE_TABLE)} "
                "WHERE tenant_id = :tenant_id"
            ),
            {"tenant_id": tenant_id},
        )
    }
    invented = sorted(codes - set(BUILTIN_SOURCES))
    if not invented:
        return []
    return [
        (
            f"{_DATA_SOURCE_TABLE}: {invented} are not built-in sources, but §3 "
            "forbids inventing document data sources"
        )
    ]


def verify(
    session: Session,
    tenant_id: str,
    inventory: Mapping[str, Sequence[str]],
    before: Snapshot,
) -> Report:
    """Run all four checks and return the verdict.

    ``before`` must be the snapshot taken before the first write; the "after"
    snapshot is taken here, so a caller cannot accidentally compare a snapshot
    with itself.
    """
    after = snapshot(session, tenant_id)
    violations = (
        check_rows(session, tenant_id, inventory)
        + check_isolation(before, after)
        + check_immutable(before, after)
        + check_data_sources(session, tenant_id)
    )
    return Report(
        tenant_id=tenant_id,
        tenanted_tables=tenanted_tables(session),
        untenanted_tables=untenanted_tables(session),
        census={t: n for t, n in census(session, tenant_id).items() if n},
        rows_checked=sum(len(ids) for ids in inventory.values()),
        foreign_rows=after.foreign_rows,
        null_rows=after.null_rows,
        other_tenant_ids=after.other_tenant_ids,
        violations=tuple(violations),
    )

