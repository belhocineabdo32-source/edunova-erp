# Classes — Discovery Open Questions

| | |
|---|---|
| **Program** | BCMP-012 Phase 0 (READ ONLY) |
| **Date** | 2026-08-06 |
| **Purpose** | Questions the business must answer before/at the ADR phase. No design implied. |

---

## Open questions (ranked)

| # | Question | Why it matters | Evidence |
|---|---|---|---|
| OQ-1 | **Is a Class ever referenced by future business records (roster/students-in-class, timetables, rooms)?** — today nothing references it, but the field's role as a *bounding container* suggests consumers may appear. | If yes, the delete verdict must be **guarded** (the standard R-3 close-guard) and `is_active` becomes the soft-terminal. If no consumers will ever exist, the catalog may even be a dead zone. | E-2, E-10 |
| OQ-2 | **What is the *business difference* between a Class and a Group?** — both are school/program-scoped containers; Class has no level, Group has level+subject+status machine; Class has capacity single, Group min/max. | Prevents accidental merge (D-1 Option C) and tells the ADR which vocabulary is authoritative. | E-10 |
| OQ-3 | **Why does Class have no `level_id` while Group does?** — a Level belongs to a Program; Classes carry only program. | Determines whether the modern catalog must add a level anchor (business need) or keep parity (absence is correct). | E-10 |
| OQ-4 | **Is `capacity` an administrative bound or a physical headcount limit?** | If physical, a future consumer (roster) must enforce it; if administrative, keep as-is. No enforcement exists today. | E-1, E-5 |
| OQ-5 | **Should deactivation be allowed to silently coexist with delete?** — the legacy surface offers both paths. The program's pattern is "delete rejected"; the business must ratify that Class deactivation (is_active=false) is the only terminal. | R-1 decision input. | E-3, E-4 |
| OQ-6 | **Who operates classes operationally?** — only School Admin today (Teacher none). Is there a future operator role (e.g., "class manager")? | Permission family sizing (3 vs more codes) is an ADR input. | E-6 |
| OQ-7 | **What happens to a Class at the end of its academic year?** — no rule today; the year-close guard (ADR-038 R-3) keeps the year open while class rows exist. Should the modern surface *require* classes to be closed/archived before a year closes? | This is the one place where Class interacts with a certified context's lifecycle. | E-11 |
| OQ-8 | **Is `display_order` a real school need or an artifact?** — nothing orders by it today (list returns no explicit order; legacy repo has no order_by for it). | If unused, keep parity; if needed, the modern list must order by it explicitly (business-visible). | E-4 (list has no order), E-1 |
| OQ-9 | **Rooms/timetables/shifts: are these future business concepts or out-of-scope forever?** — room exists only as free text on learning_sessions. | If in-scope, the ADR must NOT invent them (D1), but note them as future-adjacent; if out, record the boundary forever. | E-10 |
| OQ-10 | **Why 0 rows in production dev?** — the table is schema-only today. Was Classes ever operated, and by whom? | Context for risk: 0 rows makes any migration trivially safe but also means the surface is entirely speculative. | E-1 |

---

## Non-questions (resolved by evidence; no business input required)

- Does the unique constraint exist? — **Yes**, `uq_class_code_per_school` (E-1).
- Does anything reference classes? — **No** (E-2).
- Is there a status enum? — **No**, boolean only (E-1).
- Does Class have version/tenant? — **No** (E-1).
- Are there tests? — **No** (E-7).
- Were the source files modified during BCMP-001…011? — **No** (E-9).

---

## Escalation (when to escalate to the Board)

Escalate only if the ADR phase discovers that any OQ answer contradicts a
certified decision (e.g., a consumer appears with cross-BC ownership) — per
BCMP Constitution §5 (no redesign, no ADR modification) and the read-only
gate rules.