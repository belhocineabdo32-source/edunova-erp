// ---------------------------------------------------------------------------
// R-2 — Academic selector integrity (contextual Level labels + Subject → Program
// grouping + the deactivated-record rule).
//
// Pure functions, no React, no fetching: every screen that shows a Level or a
// Program composes its labels here so the three defects PA-01 established are
// fixed once rather than seven times.
//
// R-2.1 — "Level 1" is not a label, it is a collision. The live catalogue holds
// six Levels coded ``L1`` and five named ``Level 1`` (Beehive, Family and
// Friends, Imagine, Les Loustics, PRG-B1), so a selector that shows the Level
// alone cannot be answered correctly by the operator. The context is composed
// from the structured chain that already exists — Level → ``curriculum_id`` →
// Curriculum → ``program_id`` → Program — and never from a free-form string
// duplicated into the Level. Two in-repo idioms are reused rather than a new
// convention invented: the ``' · '`` chain from ``Schedule.tsx`` and the
// ``name (code)`` form from ``AcademicCatalog.tsx``.
//
// R-2.2 — the Subject a Program belongs to is read from ``program.subject_id``
// (the authoritative reference added by migration t3c4d5e6f7a8), never from a
// hardcoded name→subject map. Programs whose Subject is not recorded are
// grouped and shown explicitly; silently dropping them is what hid ``PRG-PL1``
// from the Academic Catalog.
//
// R-2.3 — inactive records are excluded from selectors that CREATE something,
// and preserved-and-marked everywhere else. Nothing is hidden globally and no
// record is mutated to make a selector look clean.
// ---------------------------------------------------------------------------

/** The ``' · '`` chain separator (``Schedule.tsx``). */
export const CONTEXT_SEPARATOR = ' · '

/**
 * Marker appended to a deactivated record that must stay visible — the current
 * value of a record being edited, or a historical row in a search filter.
 * ``STATUS_LABELS.INACTIVE`` is the badge form of the same word; this is the
 * inline form for an ``<option>`` label.
 */
export const INACTIVE_MARKER = ' (inactive)'

/** Grouping key for Programs whose Subject is not recorded. */
export const UNASSIGNED_SUBJECT_KEY = '__no_subject__'

/** Label for that group. It states the fact; it does not guess the Subject. */
export const UNASSIGNED_SUBJECT_LABEL = 'No subject recorded'

/**
 * Inline ``<option>`` form of the same fact, for the operational selectors.
 *
 * D1 assigned every Program the product sources explicitly name, so a Program
 * still carrying no Subject is one the owner has *held* pending a ruling — not
 * one that quietly belongs to whichever Subject happens to be selected. Such a
 * Program stays selectable (existing operational work must remain recordable)
 * but is labelled as unassigned, so it is never silently presented as a member
 * of the chosen Subject.
 */
export const UNASSIGNED_SUBJECT_MARKER = ' (no subject recorded)'

export interface LevelLike {
  id: string
  code: string
  name: string
  curriculum_id: string
  is_active?: boolean
}

export interface CurriculumLike {
  id: string
  program_id: string
  code: string
  name: string
}

export interface ProgramLike {
  id: string
  code: string
  name: string
  subject_id?: string | null
  is_active?: boolean
}

export interface SubjectLike {
  id: string
  name: string
  is_active: boolean
  display_order?: number
}

/**
 * The Level's own segment: ``name (code)`` when they differ, else the code.
 * Verbatim the form the Academic Catalog level header already uses, so "L1" and
 * "Level 1" never appear as two different conventions in one product.
 */
export function levelSegment(level: Pick<LevelLike, 'code' | 'name'>): string {
  const code = (level.code ?? '').trim()
  const name = (level.name ?? '').trim()
  if (!name) return code
  if (!code || name === code) return name
  return `${name} (${code})`
}

export interface LevelContext {
  /** "Beehive · Level 1 (L1)" — the Program, then the Level. */
  label: (level: LevelLike) => string
  /** ``label`` plus ``INACTIVE_MARKER`` when the Level is deactivated. */
  optionLabel: (level: LevelLike) => string
  /** The Program a Level belongs to, resolved through its Curriculum. */
  programOf: (level: LevelLike) => ProgramLike | undefined
}

/**
 * Build the contextual labeller for a set of Levels.
 *
 * The Curriculum segment is included only for a Program that has more than one
 * Curriculum, because that is exactly when it carries information: within a
 * single-Curriculum Program it would repeat the Program ("Family and Friends ·
 * Family and Friends · Level 1") or add noise ("Edito · Default · A1"), and
 * within a multi-Curriculum Program it is the only thing that separates two
 * Levels that share a code. Deterministic from the data, not from the caller.
 *
 * A Level whose Curriculum or Program cannot be resolved (not loaded, or the
 * caller lacks ``programs.view``) degrades to the Level segment alone — the
 * label loses context but never shows a UUID and never throws.
 */
export function buildLevelContext(
  curricula: readonly CurriculumLike[] | null | undefined,
  programs: readonly ProgramLike[] | null | undefined,
): LevelContext {
  const curriculumById = new Map((curricula ?? []).map((c) => [c.id, c] as const))
  const programById = new Map((programs ?? []).map((p) => [p.id, p] as const))

  const curriculaPerProgram = new Map<string, number>()
  for (const c of curricula ?? []) {
    curriculaPerProgram.set(c.program_id, (curriculaPerProgram.get(c.program_id) ?? 0) + 1)
  }

  const programOf = (level: LevelLike): ProgramLike | undefined => {
    const curriculum = curriculumById.get(level.curriculum_id)
    return curriculum ? programById.get(curriculum.program_id) : undefined
  }

  const label = (level: LevelLike): string => {
    const curriculum = curriculumById.get(level.curriculum_id)
    const program = curriculum ? programById.get(curriculum.program_id) : undefined
    const segments: string[] = []
    if (program) segments.push(program.name)
    if (curriculum && (curriculaPerProgram.get(curriculum.program_id) ?? 0) > 1) {
      segments.push(curriculum.name)
    }
    segments.push(levelSegment(level))
    return segments.filter(Boolean).join(CONTEXT_SEPARATOR)
  }

  return {
    label,
    optionLabel: (level) =>
      level.is_active === false ? `${label(level)}${INACTIVE_MARKER}` : label(level),
    programOf,
  }
}

/**
 * R-2.3 — the options a selector may offer when CREATING something.
 *
 * Active records only, plus ``currentValue`` when it is already stored on the
 * record being edited. That single exception is what makes an edit form safe:
 * dropping the stored value would silently blank a live assignment the moment a
 * Program, Level or Subject is deactivated, so the value is preserved and the
 * caller marks it with ``INACTIVE_MARKER``.
 *
 * Input order is preserved and no record is mutated. Records with no
 * ``is_active`` field at all are treated as offerable, because a type that does
 * not carry lifecycle cannot be judged on it.
 */
export function creatableOptions<T extends { id: string; is_active?: boolean }>(
  items: readonly T[] | null | undefined,
  currentValue?: string | null,
): T[] {
  return (items ?? []).filter(
    (item) => item.is_active !== false || item.id === currentValue,
  )
}

/** True when a stored value is still referenced but no longer offerable. */
export function isRetainedInactive<T extends { id: string; is_active?: boolean }>(
  items: readonly T[] | null | undefined,
  currentValue?: string | null,
): boolean {
  if (!currentValue) return false
  const current = (items ?? []).find((item) => item.id === currentValue)
  return current?.is_active === false
}

export interface SubjectGroup {
  /** Subject id, or ``UNASSIGNED_SUBJECT_KEY`` for the unrecorded group. */
  key: string
  /** ``null`` for the unrecorded group. */
  subject: SubjectLike | null
  label: string
  programs: ProgramLike[]
}

/**
 * R-2.2 — group Programs under the Subject each one references.
 *
 * Driven entirely by ``program.subject_id``. Two properties matter more than the
 * grouping itself:
 *
 * * a Program whose Subject is not recorded lands in the trailing
 *   ``UNASSIGNED_SUBJECT_KEY`` group instead of vanishing — the old hardcoded
 *   name→subject map dropped every Program it did not happen to name, which is
 *   how ``PRG-PL1`` became invisible in the Academic Catalog; and
 * * a Program pointing at a Subject the caller cannot see (not loaded, or
 *   deactivated and filtered upstream) also lands there rather than being lost.
 *
 * Subjects with no Programs are returned as empty groups so the caller decides
 * whether an empty Subject is worth showing. The unrecorded group is omitted
 * when it is empty.
 */
export function groupProgramsBySubject(
  programs: readonly ProgramLike[] | null | undefined,
  subjects: readonly SubjectLike[] | null | undefined,
): SubjectGroup[] {
  const known = new Map<string, SubjectGroup>()
  const ordered = [...(subjects ?? [])].sort(
    (a, b) => (a.display_order ?? 0) - (b.display_order ?? 0) || a.name.localeCompare(b.name),
  )
  for (const subject of ordered) {
    known.set(subject.id, {
      key: subject.id,
      subject,
      label: subject.name,
      programs: [],
    })
  }
  const unassigned: SubjectGroup = {
    key: UNASSIGNED_SUBJECT_KEY,
    subject: null,
    label: UNASSIGNED_SUBJECT_LABEL,
    programs: [],
  }
  for (const program of programs ?? []) {
    const group = program.subject_id ? known.get(program.subject_id) : undefined
    ;(group ?? unassigned).programs.push(program)
  }
  const groups = [...known.values()]
  if (unassigned.programs.length > 0) groups.push(unassigned)
  return groups
}

/**
 * How a Program with no recorded Subject is treated once a Subject is chosen.
 *
 * ``'include'`` keeps it offerable — "not recorded" is not "belongs to a
 * different Subject". Since act D1 assigned every Program the product sources
 * explicitly name (Family and Friends / Beehive / Grammar Friends to EN; Les
 * Loustics / Édito / Imagine to FR), the Programs still unrecorded are ones the
 * owner deliberately *held* for want of an authoritative mapping — ``PRG-PL1``
 * (active, with a live group and enrollments), ``PRG-B1`` and ``eng`` (both
 * inactive). On the Enrolment and Group selectors those must stay reachable or
 * existing operational work becomes impossible to record; they are labelled
 * with ``UNASSIGNED_SUBJECT_MARKER`` so reachability is never mistaken for
 * membership of the chosen Subject.
 *
 * ``'exclude'`` enforces the strict R-2 registration contract: the selector
 * contains *only* Programs whose ``subject_id`` equals the chosen Subject. The
 * Admission and Registration screens require a Subject before they will submit,
 * so an unassigned Program offered there could never be part of a valid
 * Subject→Program pair.
 */
export type UnassignedProgramPolicy = 'include' | 'exclude'

/**
 * R-2 — the Programs offerable once a Subject has been chosen.
 *
 * Kept as its own function because the rule must be stated per screen rather
 * than guessed at each call site. The relationship is always read from
 * ``program.subject_id``; a Program that authoritatively belongs to *another*
 * Subject is removed under either policy, and neither policy ever consults a
 * name or a code.
 *
 * ``unassigned`` defaults to ``'include'``, which is the behaviour the
 * Enrolment and Group selectors depend on. Registration-path selectors pass
 * ``'exclude'``.
 *
 * With no Subject chosen the list is returned unchanged under both policies:
 * narrowing is what choosing a Subject does, so there is nothing to narrow by.
 */
export function programsForSubject<T extends ProgramLike>(
  programs: readonly T[] | null | undefined,
  subjectId?: string | null,
  unassigned: UnassignedProgramPolicy = 'include',
): T[] {
  const all = [...(programs ?? [])]
  if (!subjectId) return all
  if (unassigned === 'exclude') return all.filter((p) => p.subject_id === subjectId)
  return all.filter((p) => !p.subject_id || p.subject_id === subjectId)
}


