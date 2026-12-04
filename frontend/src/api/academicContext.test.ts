// @vitest-environment node
//
// R-2 — ACADEMIC SELECTOR INTEGRITY: the shared module every repaired selector
// composes its labels and its option lists from.
//
// This file carries the R-2 test requirements that are decidable without a DOM:
//
//   A. Level labels contain sufficient academic context.
//   B. (frontend half) Program exposes its authoritative Subject relationship —
//      grouping and filtering are driven by `program.subject_id`, never by name.
//   E. New operational selectors exclude inactive records.
//   F. Existing inactive records remain representable for historical/edit
//      contexts where required.
//   G. No unrelated selector behavior regresses — input order is preserved and
//      no caller's array is mutated.
//
// C (tenant isolation) and D (existing Programs intact) are backend properties
// and are proven in backend/tests/{api/business/test_programs_api.py,
// application/program/test_program_application.py,
// infrastructure/program/test_program_subject_reference_migration.py}.
//
// The fixture is the shape of the live catalogue, not a convenient one: five
// Levels coded `L1` and named `Level 1`, sitting under four different Programs,
// one of which has two Curricula. That collision is the defect PA-01 recorded,
// so the labels are asserted as exact strings — a substring assertion would
// pass on the very ambiguity this module exists to remove.
import { describe, expect, it } from 'vitest'
import {
  CONTEXT_SEPARATOR,
  INACTIVE_MARKER,
  UNASSIGNED_SUBJECT_KEY,
  UNASSIGNED_SUBJECT_LABEL,
  buildLevelContext,
  creatableOptions,
  groupProgramsBySubject,
  isRetainedInactive,
  levelSegment,
  programsForSubject,
} from './academicContext'

const SUBJECTS = [
  { id: 'sub-eng', name: 'English', is_active: true, display_order: 1 },
  { id: 'sub-fra', name: 'French', is_active: true, display_order: 2 },
  // Deactivated, and still the recorded Subject of nothing — the historical
  // token `eng` the live database carries beside `English`.
  { id: 'sub-old', name: 'eng', is_active: false, display_order: 3 },
]

const PROGRAMS = [
  { id: 'prg-bh', code: 'PRG-BH', name: 'Beehive', subject_id: 'sub-eng', is_active: true },
  { id: 'prg-fnf', code: 'PRG-FNF', name: 'Family and Friends', subject_id: 'sub-eng', is_active: true },
  { id: 'prg-ll', code: 'PRG-LL', name: 'Les Loustics', subject_id: 'sub-fra', is_active: true },
  // No Subject is recorded for this one and none is invented, and it is
  // deactivated while live Groups still sit under it.
  { id: 'prg-b1', code: 'PRG-B1', name: 'B1', subject_id: null, is_active: false },
]

const CURRICULA = [
  { id: 'cur-bh', code: 'BH', name: 'Beehive', program_id: 'prg-bh' },
  { id: 'cur-fnf', code: 'FNF', name: 'Family and Friends', program_id: 'prg-fnf' },
  { id: 'cur-ll', code: 'LL', name: 'Les Loustics', program_id: 'prg-ll' },
  // Two Curricula under one Program: the only case where naming the Curriculum
  // carries information.
  { id: 'cur-b1-am', code: 'B1-AM', name: 'Morning', program_id: 'prg-b1' },
  { id: 'cur-b1-pm', code: 'B1-PM', name: 'Evening', program_id: 'prg-b1' },
]

const LEVELS = [
  { id: 'lvl-bh-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-bh', is_active: true },
  { id: 'lvl-fnf-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-fnf', is_active: true },
  { id: 'lvl-ll-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-ll', is_active: true },
  { id: 'lvl-b1-am-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-b1-am', is_active: true },
  { id: 'lvl-b1-pm-1', code: 'L1', name: 'Level 1', curriculum_id: 'cur-b1-pm', is_active: false },
  // A Level whose Curriculum is not in the loaded set — what a caller without
  // `curriculum.view` sees for every Level.
  { id: 'lvl-orphan', code: 'L9', name: 'Level 9', curriculum_id: 'cur-absent', is_active: true },
]

const ids = <T extends { id: string }>(items: readonly T[]) => items.map((i) => i.id)
const frozen = JSON.stringify({ SUBJECTS, PROGRAMS, CURRICULA, LEVELS })

describe('R-2 A — a Level label carries enough academic context to be answered', () => {
  const ctx = buildLevelContext(CURRICULA, PROGRAMS)

  it('names the Program, so five Levels that share a code and a name read apart', () => {
    expect(ctx.label(LEVELS[0])).toBe('Beehive · Level 1 (L1)')
    expect(ctx.label(LEVELS[1])).toBe('Family and Friends · Level 1 (L1)')
    expect(ctx.label(LEVELS[2])).toBe('Les Loustics · Level 1 (L1)')
  })

  it('adds the Curriculum only for a Program that has more than one', () => {
    // `prg-b1` has two, and they are the only thing separating these Levels.
    expect(ctx.label(LEVELS[3])).toBe('B1 · Morning · Level 1 (L1)')
    expect(ctx.label(LEVELS[4])).toBe('B1 · Evening · Level 1 (L1)')
    // `prg-bh` has one, so naming it would repeat the Program.
    expect(ctx.label(LEVELS[0])).not.toContain('Beehive · Beehive')
  })

  it('leaves no two Levels in the catalogue sharing a label', () => {
    const labels = LEVELS.map((l) => ctx.label(l))
    expect(new Set(labels).size).toBe(LEVELS.length)
    // The defect, stated as the assertion that used to fail: the Level's own
    // segment is identical for five of the six.
    expect(new Set(LEVELS.map(levelSegment)).size).toBe(2)
  })

  it('degrades a segment at a time and never to an id', () => {
    // Curriculum not loaded → Level alone. Program not loaded → Level alone.
    expect(ctx.label(LEVELS[5])).toBe('Level 9 (L9)')
    expect(buildLevelContext(CURRICULA, null).label(LEVELS[0])).toBe('Level 1 (L1)')
    expect(buildLevelContext(null, PROGRAMS).label(LEVELS[0])).toBe('Level 1 (L1)')
    expect(buildLevelContext(null, null).label(LEVELS[0])).toBe('Level 1 (L1)')
    for (const l of LEVELS) {
      expect(ctx.label(l)).not.toContain(l.id)
      expect(ctx.label(l)).not.toContain(l.curriculum_id)
    }
  })

  it('resolves the Program a Level belongs to, or nothing at all', () => {
    expect(ctx.programOf(LEVELS[1])?.id).toBe('prg-fnf')
    expect(ctx.programOf(LEVELS[5])).toBeUndefined()
  })
})

describe('R-2 A — the Level segment reuses the catalogue’s own form', () => {
  it('is `name (code)` when both are recorded and differ', () => {
    expect(levelSegment({ code: 'L1', name: 'Level 1' })).toBe('Level 1 (L1)')
  })

  it('collapses rather than printing a bracket with nothing in it', () => {
    expect(levelSegment({ code: 'L1', name: '' })).toBe('L1')
    expect(levelSegment({ code: '', name: 'Level 1' })).toBe('Level 1')
    expect(levelSegment({ code: 'A1', name: 'A1' })).toBe('A1')
    expect(levelSegment({ code: '  L1  ', name: '  Level 1  ' })).toBe('Level 1 (L1)')
  })
})

describe('R-2 E — a selector that CREATES something offers active records only', () => {
  it('drops the deactivated Program, Level and Subject', () => {
    expect(ids(creatableOptions(PROGRAMS))).toEqual(['prg-bh', 'prg-fnf', 'prg-ll'])
    expect(ids(creatableOptions(LEVELS)))
      .toEqual(['lvl-bh-1', 'lvl-fnf-1', 'lvl-ll-1', 'lvl-b1-am-1', 'lvl-orphan'])
    expect(ids(creatableOptions(SUBJECTS))).toEqual(['sub-eng', 'sub-fra'])
  })

  it('treats a record that carries no lifecycle at all as offerable', () => {
    // Curricula have no `is_active` in the API contract; a type that does not
    // carry lifecycle cannot be judged on it.
    expect(ids(creatableOptions(CURRICULA))).toEqual(ids(CURRICULA))
  })

  it('offers nothing when there is nothing loaded', () => {
    expect(creatableOptions(null)).toEqual([])
    expect(creatableOptions(undefined)).toEqual([])
    expect(creatableOptions([])).toEqual([])
  })
})

describe('R-2 F — a stored inactive value stays representable', () => {
  it('keeps the current value of the record being EDITED, in place', () => {
    // Without this exception, opening a class that sits under a deactivated
    // Program and saving it would blank `program_id` without anyone choosing to.
    expect(ids(creatableOptions(PROGRAMS, 'prg-b1')))
      .toEqual(['prg-bh', 'prg-fnf', 'prg-ll', 'prg-b1'])
    expect(ids(creatableOptions(LEVELS, 'lvl-b1-pm-1'))).toEqual([
      'lvl-bh-1', 'lvl-fnf-1', 'lvl-ll-1', 'lvl-b1-am-1', 'lvl-b1-pm-1', 'lvl-orphan',
    ])
    expect(ids(creatableOptions(SUBJECTS, 'sub-old'))).toEqual(['sub-eng', 'sub-fra', 'sub-old'])
  })

  it('makes the exception for that one value and no other', () => {
    expect(ids(creatableOptions(PROGRAMS, 'prg-bh'))).toEqual(['prg-bh', 'prg-fnf', 'prg-ll'])
    expect(ids(creatableOptions(PROGRAMS, 'prg-absent'))).toEqual(['prg-bh', 'prg-fnf', 'prg-ll'])
    expect(ids(creatableOptions(PROGRAMS, null))).toEqual(['prg-bh', 'prg-fnf', 'prg-ll'])
    expect(ids(creatableOptions(PROGRAMS, ''))).toEqual(['prg-bh', 'prg-fnf', 'prg-ll'])
  })

  it('reports the retained value so the caller can say so in words', () => {
    expect(isRetainedInactive(PROGRAMS, 'prg-b1')).toBe(true)
    expect(isRetainedInactive(PROGRAMS, 'prg-bh')).toBe(false)
    expect(isRetainedInactive(PROGRAMS, 'prg-absent')).toBe(false)
    expect(isRetainedInactive(PROGRAMS, null)).toBe(false)
    expect(isRetainedInactive(PROGRAMS, undefined)).toBe(false)
    expect(isRetainedInactive(null, 'prg-b1')).toBe(false)
    // A record with no lifecycle field is not "inactive" either.
    expect(isRetainedInactive(CURRICULA, 'cur-bh')).toBe(false)
  })

  it('marks the retained Level instead of hiding what it is', () => {
    const ctx = buildLevelContext(CURRICULA, PROGRAMS)
    expect(ctx.optionLabel(LEVELS[4])).toBe('B1 · Evening · Level 1 (L1) (inactive)')
    expect(ctx.optionLabel(LEVELS[3])).toBe('B1 · Morning · Level 1 (L1)')
    expect(ctx.optionLabel(LEVELS[5])).toBe('Level 9 (L9)')
    // The marker is appended to the label, never substituted for it.
    expect(ctx.optionLabel(LEVELS[4])).toContain(ctx.label(LEVELS[4]))
  })
})

describe('R-2 B — Subject → Program is read from `subject_id` and nowhere else', () => {
  const active = SUBJECTS.filter((s) => s.is_active)

  it('groups every Program under the Subject it references', () => {
    const groups = groupProgramsBySubject(PROGRAMS, active)
    expect(groups.map((g) => g.key)).toEqual(['sub-eng', 'sub-fra', UNASSIGNED_SUBJECT_KEY])
    expect(groups.map((g) => g.label)).toEqual(['English', 'French', UNASSIGNED_SUBJECT_LABEL])
    expect(ids(groups[0].programs)).toEqual(['prg-bh', 'prg-fnf'])
    expect(ids(groups[1].programs)).toEqual(['prg-ll'])
  })

  it('puts a Program with no recorded Subject in a trailing, named group', () => {
    const groups = groupProgramsBySubject(PROGRAMS, active)
    const last = groups[groups.length - 1]
    expect(last.key).toBe(UNASSIGNED_SUBJECT_KEY)
    expect(last.subject).toBeNull()
    expect(ids(last.programs)).toEqual(['prg-b1'])
    // Dropping it is what hid a live Program from the Academic Catalog.
    expect(groups.flatMap((g) => ids(g.programs)).sort()).toEqual(ids(PROGRAMS).slice().sort())
  })

  it('lands a Program on an unseen Subject there too, rather than losing it', () => {
    // `sub-old` is deactivated and filtered upstream; the Program still shows.
    const orphan = [{ id: 'prg-x', code: 'PRG-X', name: 'X', subject_id: 'sub-old', is_active: true }]
    const groups = groupProgramsBySubject(orphan, active)
    expect(ids(groups[groups.length - 1].programs)).toEqual(['prg-x'])
  })

  it('omits the unrecorded group when nothing is unrecorded, but keeps empty Subjects', () => {
    const groups = groupProgramsBySubject([PROGRAMS[0]], active)
    expect(groups.map((g) => g.key)).toEqual(['sub-eng', 'sub-fra'])
    expect(groups[1].programs).toEqual([])
    expect(groupProgramsBySubject([], active).map((g) => g.key)).toEqual(['sub-eng', 'sub-fra'])
    expect(groupProgramsBySubject(null, null)).toEqual([])
  })

  it('orders Subjects by display_order, then by name — never by insertion', () => {
    const shuffled = [
      { id: 's-c', name: 'Chinese', is_active: true, display_order: 5 },
      { id: 's-a', name: 'Arabic', is_active: true, display_order: 5 },
      { id: 's-z', name: 'Zulu', is_active: true, display_order: 1 },
    ]
    expect(groupProgramsBySubject([], shuffled).map((g) => g.key)).toEqual(['s-z', 's-a', 's-c'])
  })
})

describe('R-2 B — choosing a Subject narrows Programs through subject_id', () => {
  it('offers only the Programs whose recorded Subject is the chosen one, under the strict policy', () => {
    // A — matching Programs are visible. B — a Program belonging to another
    // Subject is excluded. C — a Program with no recorded Subject is excluded:
    // the registration path refuses to submit without a Subject, so such a
    // Program could never form a valid Subject→Program pair there.
    expect(ids(programsForSubject(PROGRAMS, 'sub-eng', 'exclude'))).toEqual(['prg-bh', 'prg-fnf'])
    expect(ids(programsForSubject(PROGRAMS, 'sub-fra', 'exclude'))).toEqual(['prg-ll'])
    expect(ids(programsForSubject(PROGRAMS, 'sub-old', 'exclude'))).toEqual([])
  })

  it('keeps a Program whose Subject is not recorded under the default policy', () => {
    // The Enrolment and Group selectors record work against Programs that carry
    // no Subject in the live catalogue. Hiding them there would make existing
    // operational work impossible to record, so on those screens "not recorded"
    // stays distinct from "belongs to another Subject".
    expect(ids(programsForSubject(PROGRAMS, 'sub-eng'))).toEqual(['prg-bh', 'prg-fnf', 'prg-b1'])
    expect(ids(programsForSubject(PROGRAMS, 'sub-fra'))).toEqual(['prg-ll', 'prg-b1'])
    expect(ids(programsForSubject(PROGRAMS, 'sub-old'))).toEqual(['prg-b1'])
    expect(ids(programsForSubject(PROGRAMS, 'sub-eng', 'include'))).toEqual(['prg-bh', 'prg-fnf', 'prg-b1'])
  })

  it('returns the list unchanged when no Subject has been chosen, under either policy', () => {
    // D — narrowing is what choosing a Subject does; with none chosen there is
    // nothing to narrow by, so the policy cannot matter.
    expect(ids(programsForSubject(PROGRAMS, undefined))).toEqual(ids(PROGRAMS))
    expect(ids(programsForSubject(PROGRAMS, null))).toEqual(ids(PROGRAMS))
    expect(ids(programsForSubject(PROGRAMS, ''))).toEqual(ids(PROGRAMS))
    expect(ids(programsForSubject(PROGRAMS, undefined, 'exclude'))).toEqual(ids(PROGRAMS))
    expect(ids(programsForSubject(PROGRAMS, null, 'exclude'))).toEqual(ids(PROGRAMS))
    expect(ids(programsForSubject(PROGRAMS, '', 'exclude'))).toEqual(ids(PROGRAMS))
    expect(programsForSubject(null, 'sub-eng')).toEqual([])
    expect(programsForSubject(null, 'sub-eng', 'exclude')).toEqual([])
  })

  it('never infers the relationship from a name', () => {
    // `Les Loustics` is a French program by name and by reference; the reference
    // is what decides, so renaming it to look English changes nothing.
    const renamed = [{ ...PROGRAMS[2], name: 'English Beginners' }]
    expect(ids(programsForSubject(renamed, 'sub-eng'))).toEqual([])
    expect(ids(programsForSubject(renamed, 'sub-fra'))).toEqual(['prg-ll'])
    expect(ids(programsForSubject(renamed, 'sub-eng', 'exclude'))).toEqual([])
    expect(ids(programsForSubject(renamed, 'sub-fra', 'exclude'))).toEqual(['prg-ll'])
  })
})

describe('R-2 G — nothing else about a selector changes', () => {
  it('preserves input order everywhere and returns a fresh array each time', () => {
    expect(ids(creatableOptions(PROGRAMS, 'prg-b1'))).toEqual(ids(PROGRAMS))
    expect(creatableOptions(PROGRAMS)).not.toBe(PROGRAMS)
    expect(programsForSubject(PROGRAMS)).not.toBe(PROGRAMS)
  })

  it('mutates none of the caller’s data', () => {
    const ctx = buildLevelContext(CURRICULA, PROGRAMS)
    LEVELS.forEach((l) => { ctx.optionLabel(l); ctx.programOf(l) })
    creatableOptions(PROGRAMS, 'prg-b1')
    groupProgramsBySubject(PROGRAMS, SUBJECTS)
    programsForSubject(PROGRAMS, 'sub-eng')
    isRetainedInactive(PROGRAMS, 'prg-b1')
    expect(JSON.stringify({ SUBJECTS, PROGRAMS, CURRICULA, LEVELS })).toBe(frozen)
  })

  it('keeps the two in-repo idioms it composes from, exactly', () => {
    // `' · '` is Schedule.tsx's chain separator; changing either constant would
    // silently re-word every repaired selector at once.
    expect(CONTEXT_SEPARATOR).toBe(' · ')
    expect(INACTIVE_MARKER).toBe(' (inactive)')
    expect(UNASSIGNED_SUBJECT_KEY).toBe('__no_subject__')
    expect(UNASSIGNED_SUBJECT_LABEL).toBe('No subject recorded')
  })
})
