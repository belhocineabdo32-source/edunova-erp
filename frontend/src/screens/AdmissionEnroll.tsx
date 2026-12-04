import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  api,
  GENDERS,
  GUARDIAN_RELATIONSHIPS,
  type AdmissionRequest,
  type Curriculum,
  type Enrollment,
  type FinanceContract,
  type GenderValue,
  type Group,
  type GroupTeacherAssignment,
  type Guardian,
  type GuardianRelationshipValue,
  type LevelRef,
  type ReferenceItem,
  type Student,
  type StudentGuardian,
  type StudentMaterializationPayload,
} from '../api/client'
import { searchStudents, studentDisplayName } from '../api/studentSearch'
import { buildLevelContext, creatableOptions } from '../api/academicContext'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import PageHeader from '../components/PageHeader'
import PlacementSummary from '../components/PlacementSummary'
import {
  DetailItem,
  EmptyState,
  ErrorState,
  GUARDIAN_RELATIONSHIP_LABELS,
  LoadingState,
  StatusBadge,
} from '../components/ui'
import {
  GUARDIAN_LINK_OPTIONAL,
  admissionEnrollmentGuidance,
  enrollmentGroupGuidance,
  failureText,
  loadFailureText,
  studentEnrollmentsPath,
} from '../components/operatorGuidance'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied, permissionRequiredNote } from '../auth/permissionMessages'

// ACT-29 (Enrollment V2) — ENROLL STUDENT: the confirmed admission's handoff
// into the Enrollment BC, on one card.
//
// The point of this screen is what it does NOT ask for. The student, the
// guardian, the subject, the program and the level are already on file by the
// time an admission is CONFIRMED, so they are shown as facts and never
// re-typed. That is not a UX preference — `RequestEnrollmentHandler` refuses a
// handoff whose student, subject, program or level disagrees with the
// admission's own anchors (422), so a form that offered to change them would be
// offering an action the server rejects.
//
// ACT-01 — ADMISSION IS THE SINGLE STUDENT INTAKE, and this screen is where
// that shows most. It used to open with a global student search: the admission
// materialized no student (E-1), so the receptionist had to find, in the whole
// Students dataset, the person whose admission they were already holding. That
// is now the exception and not the path.
//
//   * The normal path carries its own student. Confirming a request
//     materializes the Student, so `admission.student_id` is set by the time
//     this card opens and the card simply reads it — no search, no picking, no
//     chance of enrolling the wrong person of the same name.
//   * A request CONFIRMED before ACT-01 existed may still carry none (OWNER
//     DECISION 3: those stay CONFIRMED and are never backfilled). For those,
//     this card supplies what is missing and materializes the student FROM the
//     admission — `POST /admission-requests/{id}/student`, idempotent, one
//     student, linked back. It fabricates nothing: `missing_intake_data` names
//     what the request owes, the operator answers it, and an unanswered field
//     is left unsent so the server refuses rather than this screen guessing.
//   * The manual search survives as an explicitly exceptional mechanism, for
//     the applicant who was already a student before the admission was raised.
//     It is behind a deliberate click and says what it is for.
//
// Boundaries this screen keeps, each one a ruling rather than a preference:
//   * it creates no enrollment itself — Admission *requests* and the Enrollment
//     BC creates (ADR-033 §8 / ACT-22), so the button posts to the admission,
//     and the student likewise comes from the Student BC through Admission's
//     own route rather than from a `POST /students` typed here;
//   * the enrollment is created with NO group (E-5), so a group is a second,
//     separately authorized step (`enrollments.update`) that this card runs
//     explicitly and reports on its own line — never silently folded into the
//     first call;
//   * it opens no group (G-1) and assigns no teacher (T-2/T-4/T-5);
//   * it creates no contract, no invoice and no payment. `POST
//     /finance/contracts` *is* the invoice issuance (ADR-035 §10) and needs two
//     finance permissions, so Finance is a link the operator takes, never a
//     call this screen makes;
//   * no raw uuid is ever a label (S360-6) and no status is ever a raw token.
interface Outcome {
  admission: AdmissionRequest
  enrollmentId: string | null
  enrollment: Enrollment | null
  groupAssigned: boolean
  groupError: string | null
}

const codeName = (code?: string | null, name?: string | null) =>
  [code, name].filter(Boolean).join(' · ')

// The teaching-assignment role, in words. Three keys because the enum has three
// (`AssignmentRoleValue`); the role is read from the group's own assignments and
// is never set from this screen.
const ASSIGNMENT_ROLE_LABELS: Record<string, string> = {
  PRIMARY: 'primary teacher',
  CO_TEACHER: 'co-teacher',
  SUBSTITUTE: 'substitute',
}

export default function AdmissionEnroll() {
  const { admissionId } = useParams<{ admissionId: string }>()
  const { user } = useAuth()
  const has = (code: string) => user?.permissions?.includes(code) ?? false

  const canView = has('admission.view')
  const canEnroll = has('admission.enroll')
  // The server requires this in addition to `admission.enroll` whenever the
  // request carries no enrollment yet (`_require_enrollment_creation`), which is
  // exactly this path — so the card says so instead of failing at the click.
  const canCreateEnrollment = has('enrollments.create')
  // REPAIR-04 — read for WORDING ONLY. This screen offers neither the decision
  // nor the follow-up controls; both live on the admission page. The two claims
  // decide whether the "what to do next" sentence may name them, so that the
  // desk is never sent to a control its role does not have. Nothing here is
  // gated on them, and no request depends on them.
  const canDecide = has('admission.decide')
  const canNote = has('admission.create')
  const canViewEnrollments = has('enrollments.view')
  const canAssignGroup = has('enrollments.update')
  const canViewStudents = has('students.view')
  // REPAIR-04, wording only: whether the "register them on the Students page"
  // sentence may be printed. This card registers nobody either way.
  const canCreateStudent = has('students.create')
  // ACT-01 — materializing the admission's own student needs both codes the
  // route gates on: `admission.create`, because supplying intake data is
  // reception recording its own, AND `students.create`, because the call ends
  // in a `students` row written by the Student BC. Both are checked here for
  // the same reason the CTA blocker exists — so the desk reads the refusal
  // before the click rather than decoding a 403 after it.
  const canMaterializeStudent = has('admission.create') && canCreateStudent
  // Wording only, likewise: linking a guardian happens on the student's own
  // Guardians tab and needs this claim, so the sentence naming it is printed
  // only where that tab would actually let the operator do it.
  const canUpdateStudent = has('students.update')
  const canViewSubjects = has('subjects.view')
  const canViewPrograms = has('programs.view')
  // `curriculum.view` (singular) is the only code `/api/v1/curricula` enforces
  // and the only one the identity seed grants. Gating on the plural phrase would
  // shut this read for every principal, which is how the screen reached PA-01
  // with the curriculum permanently hidden.
  const canViewCurricula = has('curriculum.view')
  const canViewLevels = has('levels.view')
  const canViewGroups = has('groups.view')
  const canViewTeachers = has('teachers.view')
  const canViewContract = has('finance.contract_view')
  // Both, because the one command issues the contract AND its first invoice.
  const canHandoffFinance = has('finance.contract_create') && has('finance.invoice_create')

  const [admission, setAdmission] = useState<AdmissionRequest | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadError, setLoadError] = useState<string | null>(null)

  const [subjects, setSubjects] = useState<ReferenceItem[]>([])
  const [programs, setPrograms] = useState<ReferenceItem[]>([])
  const [curricula, setCurricula] = useState<Curriculum[]>([])
  const [levels, setLevels] = useState<LevelRef[]>([])

  const [student, setStudent] = useState<Student | null>(null)
  const [guardian, setGuardian] = useState<Guardian | null>(null)
  const [guardianStudents, setGuardianStudents] = useState<StudentGuardian[] | null>(null)
  const [studentGuardians, setStudentGuardians] = useState<StudentGuardian[] | null>(null)
  // The two inputs an admission may legitimately not carry.
  const [pickedStudent, setPickedStudent] = useState<Student | null>(null)
  const [pickedSubjectId, setPickedSubjectId] = useState('')
  const [studentTerm, setStudentTerm] = useState('')
  const [studentHits, setStudentHits] = useState<Student[] | null>(null)
  const [studentScan, setStudentScan] = useState<{ scanned: number; truncated: boolean } | null>(null)
  const [searching, setSearching] = useState(false)
  // ACT-01 — the operator's own answers for a request confirmed before the
  // intake required them, and the deliberate click that reveals the manual
  // link. Both start empty: an empty select is an unanswered question, never a
  // value, and it is never sent.
  const [supplyGender, setSupplyGender] = useState<GenderValue | ''>('')
  const [supplyRelationship, setSupplyRelationship] = useState<GuardianRelationshipValue | ''>('')
  const [materializing, setMaterializing] = useState(false)
  const [linkExisting, setLinkExisting] = useState(false)

  const [groups, setGroups] = useState<Group[] | null>(null)
  const [groupId, setGroupId] = useState('')
  const [groupTeachers, setGroupTeachers] = useState<GroupTeacherAssignment[] | null>(null)
  const [teacherNames, setTeacherNames] = useState<Map<string, string>>(new Map())

  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [outcome, setOutcome] = useState<Outcome | null>(null)
  const [contract, setContract] = useState<FinanceContract | null>(null)

  const load = async () => {
    if (!admissionId || !canView) { setLoading(false); return }
    setLoading(true)
    const r = await api.getAdmission(admissionId)
    setLoading(false)
    if (!r.ok || !r.data) {
      // REPAIR-04 §7 — a dropped connection, a missing request and a refusal
      // are three different problems, and the operator does something different
      // about each. The category comes from the status the client already
      // returns, never from reading the message.
      setLoadError(loadFailureText(r.status, r.error, 'this admission'))
      return
    }
    setLoadError(null)
    setAdmission(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [admissionId, canView])

  // Reference lists, each behind its own permission: a desk that cannot read
  // programs still enrols, it just sees an honest placeholder where the name
  // would be (P-06) rather than a uuid standing in as a label.
  useEffect(() => {
    const load = async () => {
      const [s, p, c, l] = await Promise.all([
        canViewSubjects ? api.get<ReferenceItem[]>('/api/v1/subjects') : api.noop<ReferenceItem[]>(),
        canViewPrograms ? api.get<ReferenceItem[]>('/api/v1/programs') : api.noop<ReferenceItem[]>(),
        canViewCurricula ? api.get<Curriculum[]>('/api/v1/curricula') : api.noop<Curriculum[]>(),
        canViewLevels ? api.get<LevelRef[]>('/api/v1/levels') : api.noop<LevelRef[]>(),
      ])
      if (s.ok && Array.isArray(s.data)) setSubjects(s.data)
      if (p.ok && Array.isArray(p.data)) setPrograms(p.data)
      if (c.ok && Array.isArray(c.data)) setCurricula(c.data)
      if (l.ok && Array.isArray(l.data)) setLevels(l.data)
    }
    void load()
  }, [canViewSubjects, canViewPrograms, canViewCurricula, canViewLevels])
  // The student the admission produced. ACT-01 makes that the normal case:
  // confirming a request materializes the Student through the Student BC's own
  // surface, so by the time this card opens `student_id` is set and this read
  // is the whole "who is being enrolled" question. Nothing is created by this
  // effect — where the id is absent, the Student section offers the admission's
  // own materialization route rather than a second registration form.
  useEffect(() => {
    const id = admission?.student_id
    if (!id || !canViewStudents) { setStudent(null); return }
    void api.get<Student>(`/api/v1/students/${id}`).then((r) => {
      setStudent(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
  }, [admission?.student_id, canViewStudents])

  // Guardian context, from the two places it legitimately lives — and they are
  // never merged. `admission.guardian_id` is the identity link the request
  // carries (ADR-037 §18.6); `GET /students/{id}/guardians` is the student's own
  // set. §18.2 gives the link no ranking, so neither list has a "primary".
  useEffect(() => {
    const id = admission?.guardian_id
    if (!id || !canViewStudents) { setGuardian(null); setGuardianStudents(null); return }
    void api.get<Guardian>(`/api/v1/guardians/${id}`).then((r) => {
      setGuardian(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
    // 1..N, read rather than assumed: the count on the card is this array's
    // length, so a guardian with one student says one.
    void api.get<StudentGuardian[]>(`/api/v1/guardians/${id}/students`).then((r) => {
      setGuardianStudents(r.ok && Array.isArray(r.data) ? r.data : null)
    })
  }, [admission?.guardian_id, canViewStudents])

  useEffect(() => {
    const id = admission?.student_id
    if (!id || !canViewStudents) { setStudentGuardians(null); return }
    void api.get<StudentGuardian[]>(`/api/v1/students/${id}/guardians`).then((r) => {
      setStudentGuardians(r.ok && Array.isArray(r.data) ? r.data : null)
    })
  }, [admission?.student_id, canViewStudents])

  const subjectId = admission?.subject_id || pickedSubjectId || ''

  // ACT-29 — compatible groups, narrowed server-side on the three columns the
  // group already carries. "Compatible" means the academic path matches and
  // nothing else: capacity is not a filter (G-7 leaves enforcement undecided)
  // and neither is a schedule, which this screen does not own.
  useEffect(() => {
    if (!canViewGroups || !admission || !subjectId) { setGroups(null); return }
    void api.get<Group[]>('/api/v1/groups', {
      subject_id: subjectId,
      program_id: admission.program_id,
      level_id: admission.level_id,
      limit: 100,
    }).then((r) => {
      setGroups(r.ok && Array.isArray(r.data) ? r.data : [])
    })
  }, [canViewGroups, admission, subjectId])
  // T-2/T-4/T-5 — the teacher is NOT part of the group contract and is not
  // invented here: it is read from the Teacher-assignment BC for the chosen
  // group, and where there is none the card says there is none.
  useEffect(() => {
    if (!groupId || !canViewGroups) { setGroupTeachers(null); return }
    void api.listGroupTeachers(groupId).then((r) => {
      setGroupTeachers(r.ok && Array.isArray(r.data) ? r.data : [])
    })
  }, [groupId, canViewGroups])

  // Names only, behind `teachers.view` — the teacher list carries a salary
  // (T-8/GD-6) and nothing but the label is kept.
  useEffect(() => {
    if (!canViewTeachers) { setTeacherNames(new Map()); return }
    void api.listTeachers({ page_size: 100 }).then((r) => {
      const items = r.ok && Array.isArray(r.data?.items) ? r.data.items : []
      setTeacherNames(new Map(items.map((t) => [t.id, codeName(t.employee_code, `${t.first_name} ${t.last_name}`)])))
    })
  }, [canViewTeachers])

  // F-2/F-3 — read whether Finance already has a contract for what was just
  // created. A read, and only a read: this screen never issues one.
  useEffect(() => {
    const id = outcome?.enrollmentId
    if (!id || !canViewContract) { setContract(null); return }
    void api.getContractByEnrollment(id).then((r) => {
      setContract(r.ok && r.data && typeof r.data.id === 'string' ? r.data : null)
    })
  }, [outcome?.enrollmentId, canViewContract])

  const programLabel = (id?: string | null) => {
    if (!id) return '—'
    const p = programs.find((x) => x.id === id)
    const named = codeName(p?.code, p?.name)
    return named || (canViewPrograms ? '—' : `— ${permissionRequiredNote('programs.view')}`)
  }
  // R-2.1 — one form for a level on this screen, and it names the program the
  // level belongs to. The academic-path grid already prints the admission's own
  // program beside it, so the two agreeing is the point: a recommended or group
  // level from a *different* program is now visible instead of reading as the
  // same "L1 · Level 1" as everything else.
  const levelContext = useMemo(() => buildLevelContext(curricula, programs), [curricula, programs])
  const levelLabel = (id?: string | null) => {
    if (!id) return '—'
    const l = levels.find((x) => x.id === id)
    const named = l ? levelContext.optionLabel(l) : ''
    return named || (canViewLevels ? '—' : `— ${permissionRequiredNote('levels.view')}`)
  }
  const subjectLabel = (id?: string | null) => {
    if (!id) return '—'
    const s = subjects.find((x) => x.id === id)
    const named = codeName(s?.code, s?.name)
    return named || (canViewSubjects ? '—' : `— ${permissionRequiredNote('subjects.view')}`)
  }
  // The curriculum is not on the admission: it is the level's own parent, so it
  // is derived from the level rather than asked for again.
  const curriculum = useMemo(() => {
    const level = levels.find((l) => l.id === admission?.level_id)
    if (!level) return null
    return curricula.find((c) => c.id === level.curriculum_id) ?? null
  }, [levels, curricula, admission?.level_id])
  const applicantName = admission
    ? [admission.first_name, admission.last_name].filter(Boolean).join(' ') || 'this applicant'
    : 'this applicant'
  const applicantNameAr = admission
    ? [admission.first_name_ar, admission.last_name_ar].filter(Boolean).join(' ')
    : ''
  const studentNameAr = student
    ? [student.first_name_ar, student.last_name_ar].filter(Boolean).join(' ')
    : ''

  // The operator searches and the operator selects — nothing here matches, and
  // nothing runs on keystroke (the ACT-26 rule, applied to students).
  const runStudentSearch = async () => {
    const term = studentTerm.trim()
    if (!term) { setError('Type a name, code, phone or email to search for the student.'); return }
    setSearching(true); setError(null)
    try {
      const found = await searchStudents(api, term)
      setStudentHits(found.matches)
      setStudentScan({ scanned: found.scanned, truncated: found.truncated })
    } catch (e) {
      setStudentHits(null)
      setError(e instanceof Error ? e.message : 'The student search failed')
    }
    setSearching(false)
  }

  const effectiveStudentId = admission?.student_id || pickedStudent?.id || ''
  // ACT-01 — what this request still owes before it can produce its student,
  // read from the server rather than worked out here. The list is derived from
  // the record on every read, so it cannot go stale, and it is the ONLY thing
  // this screen consults about missing intake data: guessing locally is how a
  // default gets invented.
  const missingIntake = admission?.missing_intake_data ?? []
  const needsGender = missingIntake.includes('gender')
  const needsRelationship = missingIntake.includes('guardian_relationship')
  // In the operator's words. The tokens are the API's, and neither is printed.
  const missingIntakeWords = [
    needsGender ? 'the student’s gender' : '',
    needsRelationship ? 'the guardian’s relationship to the applicant' : '',
  ].filter(Boolean).join(' and ')
  // The contact reception typed on the request, as one string. Free text, and
  // named as such — it is not a guardian link and cannot become one from here.
  const guardianContact = [admission?.guardian_name, admission?.guardian_phone]
    .filter(Boolean)
    .join(' · ')
  // REPAIR-04 — what is still needed, phrased as the thing to do rather than as
  // a list of domain nouns ("student and subject"). Both clauses name a control
  // this card actually renders: the student action in the Student section, the
  // subject list in the Enrollment section. Neither is named when the operator
  // cannot reach it — the two branches below cover that.
  //
  // ACT-01 changed the first clause from "select the student" to creating it:
  // the student comes from this admission, so the operator is sent to the
  // button that produces it, not to a search across every student on file.
  const missing: string[] = []
  if (!effectiveStudentId) {
    missing.push(
      canMaterializeStudent
        ? (missingIntakeWords
            ? `supply ${missingIntakeWords} and create the student in the Student section above`
            : 'create the student from this admission in the Student section above')
        : 'have someone with admission and student access create the student from this admission',
    )
  }
  if (!subjectId) {
    missing.push(canViewSubjects ? 'choose the subject below' : 'have someone with subject access choose the subject')
  }

  // ACT-01 — the admission produces its own student. One POST to the ADMISSION
  // (`/admission-requests/{id}/student`): this screen writes no `students` row
  // and holds no student form, exactly as it creates no enrollment itself. The
  // route is idempotent, so a double click, a refresh or a retry after a slow
  // response still leaves exactly one student and one guardian link.
  //
  // Nothing is defaulted on the way out. A field the request still owes is sent
  // only when the operator answered it; leaving it blank sends nothing and the
  // server refuses by name, which is the whole point of OWNER DECISION 1 and 2.
  // The guards below are the same refusal said earlier, in words, so the desk
  // does not have to lose a round trip to learn it.
  const materializeStudent = async () => {
    if (!admissionId) return
    const body: StudentMaterializationPayload = {}
    if (needsGender) {
      if (supplyGender === '') {
        setError(
          'Select the student’s gender — male or female. It is required to create the student and is never assumed on your behalf.',
        )
        return
      }
      body.gender = supplyGender
    }
    if (needsRelationship) {
      if (supplyRelationship === '') {
        setError(
          'Select how this guardian is related to the applicant — father, mother or other. The link is not written without it.',
        )
        return
      }
      body.guardian_relationship = supplyRelationship
    }
    setMaterializing(true); setError(null)
    const r = await api.materializeAdmissionStudent(admissionId, body)
    setMaterializing(false)
    if (!r.ok || !r.data) {
      // The server's own refusal, in the operator's terms. A 400 here names the
      // fields it is still short of — it is not a failure of this screen and is
      // not retried for them.
      setError(failureText(r.status, r.error, 'the student'))
      return
    }
    // The request now carries its student, so the section above stops being a
    // form and becomes the reading it is in the normal flow.
    setAdmission(r.data)
    setLinkExisting(false)
    setStudentHits(null)
  }

  // ACT-22 — the button asks Admission; the Enrollment BC creates. Then, if a
  // group was chosen, a SECOND authorized command assigns it (E-5), reported on
  // its own line: an enrollment that exists without its group is a real state,
  // not a failure to hide.
  const createEnrollment = async () => {
    if (!admissionId || !admission) return
    const body: { student_id?: string; subject_id?: string } = {}
    // Sent only when the admission carries none. A value that disagrees with a
    // captured one is refused by the server, so the card never offers to.
    if (!admission.student_id && pickedStudent) body.student_id = pickedStudent.id
    if (!admission.subject_id && pickedSubjectId) body.subject_id = pickedSubjectId
    setBusy(true); setError(null)
    const r = await api.requestAdmissionEnrollment(admissionId, body)
    if (!r.ok || !r.data) {
      setBusy(false)
      setError(failureText(r.status, r.error, 'the enrollment'))
      return
    }
    const enrollmentId = r.data.enrollment_id ?? null
    let enrollment: Enrollment | null = null
    if (enrollmentId && canViewEnrollments) {
      const e = await api.get<Enrollment>(`/api/v1/enrollments/${enrollmentId}`)
      if (e.ok && e.data) enrollment = e.data
    }
    let groupAssigned = false
    let groupError: string | null = null
    if (enrollmentId && groupId) {
      if (!canAssignGroup) {
        groupError = `The enrollment was created without a group. ${permissionDenied('enrollments.update')}`
      } else {
        const g = await api.post<Enrollment>(
          `/api/v1/enrollments/${enrollmentId}/assign-group`,
          { group_id: groupId },
        )
        if (g.ok && g.data) {
          groupAssigned = true
          enrollment = g.data
        } else {
          // The enrollment itself exists — only the group did not attach. Said
          // in that order, because the operator's next move depends on it.
          groupError = `The enrollment was created, but the group was not assigned. ${failureText(
            g.status,
            g.error,
            'the group assignment',
          )}`
        }
      }
    }
    setBusy(false)
    setOutcome({ admission: r.data, enrollmentId, enrollment, groupAssigned, groupError })
    setAdmission(r.data)
  }

  const groupById = (id: string) => (groups ?? []).find((g) => g.id === id) ?? null
  const groupLabel = (id: string) => {
    const g = groupById(id)
    return g ? codeName(g.code, g.name) : 'the chosen group'
  }

  // Why the button cannot be pressed, said before it is pressed. The second
  // clause is the server's own rule (`_require_enrollment_creation`): with no
  // enrollment on the request yet, the handoff needs the enrollment claim on
  // top of the admission one, so the desk reads that here instead of decoding
  // a 403.
  const ctaBlocker = !canEnroll
    ? permissionDenied('admission.enroll')
    : !canCreateEnrollment
      ? `Creating the enrollment is part of this action. ${permissionDenied('enrollments.create')}`
      : missing.length > 0
        ? `Before enrolling, ${missing.join(' and ')}.`
        : null

  if (!admissionId) return <ErrorState message="Missing admission reference" />
  if (!canView) {
    return <EmptyState title="No access" hint={permissionDenied('admission.view', { contact: true })} />
  }
  if (loading) return <LoadingState label="Opening the admission…" />
  if (loadError) return <ErrorState message={loadError} />
  if (!admission) return <ErrorState message="This admission could not be loaded" />

  const done = outcome !== null
  const alreadyEnrolled = !done && admission.status === 'ENROLLED'
  const notConfirmed = !done && admission.status !== 'CONFIRMED' && !alreadyEnrolled
  // REPAIR-04 — the state/why/next for whichever of those the request is in,
  // read off the same source-state tables the admission page gates its controls
  // on. `next` is null wherever the workflow offers nothing this operator can
  // reach, and nothing is printed in its place.
  const guidance = admissionEnrollmentGuidance(admission.status, { canDecide, canNote })

  // PILOT-HARDENING-F1 — the next step when the enrollment was created with no
  // group, from the same helper EnrollmentForm uses: one business condition, one
  // explanation, whichever screen the operator finished on. The helper owns the
  // switch, so this is null when a group WAS assigned (the existing "Assigned to
  // …" note stands, unchanged) and null when the group command itself failed
  // (the existing ErrorState stands, unchanged).
  const groupGuidance = outcome && !outcome.groupError
    ? enrollmentGroupGuidance(outcome.groupAssigned, { canAssignGroup })
    : null

  // FRONTEND V2 §24 PHASE 4 — the three lists on this card render through the
  // shared <DataTable> instead of three hand-rolled tables. They are rebuilt on
  // each render deliberately: the "use" cells read and write this screen's own
  // state, and the labels resolve against the reference maps this render loaded.
  // None of them sorts, filters or paginates client-side — the student hits are
  // the server's search result and the groups are the server's compatibility
  // read (§21). Each list also keeps its own empty branch outside the table:
  // DataTable's generic empty state cannot say what those sentences say (how far
  // the scan reached, or that a group-less enrollment is still legitimate).
  const studentHitColumns: Column<Student>[] = [
    { key: 'student', header: 'Student', cell: (s) => studentDisplayName(s) },
    { key: 'code', header: 'Code', className: 'col-nowrap', cell: (s) => s.student_code },
    { key: 'guardian', header: 'Guardian on record', cell: (s) => s.guardian_name ?? '—' },
    {
      key: 'use',
      header: 'Use',
      align: 'end',
      cell: (s) => (
        <button
          className="btn btn-secondary btn-sm"
          onClick={() => { setPickedStudent(s); setStudentHits(null) }}
        >
          Use this student
        </button>
      ),
    },
  ]

  const studentGuardianColumns: Column<StudentGuardian>[] = [
    {
      key: 'guardian',
      header: 'Guardian',
      cell: (row) => (
        <Link to={`/guardians/${row.guardian_id}`}>{row.guardian?.full_name ?? 'Guardian'}</Link>
      ),
    },
    {
      key: 'relationship',
      header: 'Relationship',
      cell: (row) => GUARDIAN_RELATIONSHIP_LABELS[row.relationship] ?? row.relationship,
    },
    {
      key: 'phone',
      header: 'Phone',
      className: 'col-nowrap',
      cell: (row) => row.guardian?.phone ?? '—',
    },
  ]

  const groupColumns: Column<Group>[] = [
    { key: 'group', header: 'Group', cell: (g) => codeName(g.code, g.name) },
    { key: 'level', header: 'Level', cell: (g) => levelLabel(g.level_id) },
    { key: 'subject', header: 'Subject', cell: (g) => subjectLabel(g.subject_id) },
    {
      key: 'capacity',
      header: 'Declared capacity',
      align: 'end',
      className: 'col-nowrap',
      cell: (g) =>
        g.min_capacity != null && g.max_capacity != null
          ? `${g.min_capacity}–${g.max_capacity}`
          : '—',
    },
    { key: 'status', header: 'Status', cell: (g) => <StatusBadge status={g.status} /> },
    {
      key: 'use',
      header: 'Use',
      align: 'end',
      cell: (g) =>
        g.id === groupId ? (
          <button className="btn btn-secondary btn-sm" onClick={() => setGroupId('')}>
            Selected — clear
          </button>
        ) : (
          <button className="btn btn-secondary btn-sm" onClick={() => setGroupId(g.id)}>
            Use this group
          </button>
        ),
    },
  ]

  return (
    <div>
      {/* Traceability, both ways and by name: where this came from, never a
          uuid (S360-6). ACT-05 keeps the forward half on the request itself.
          The trail is the third crumb rather than a back arrow, so the operator
          can step back to the request or all the way out to the queue. */}
      <PageHeader
        breadcrumb={[
          { label: 'Admissions', to: '/admissions' },
          { label: 'Request', to: `/admissions/${admissionId}` },
          { label: 'Enroll student' },
        ]}
        title="Enroll student"
        subtitle="Everything the admission already settled is read here, not asked again. Pick a group if one fits, create the enrollment, and hand off to Finance deliberately — this card makes no finance call."
        meta={
          <span className="text-muted">
            From the confirmed admission of <strong>{applicantName}</strong>
            {applicantNameAr ? <> (<span lang="ar" dir="rtl">{applicantNameAr}</span>)</> : null}
            {' · '}
            <StatusBadge status={admission.status} />
          </span>
        }
      />
      {error ? <ErrorState message={error} /> : null}
      {/* ADR-033 §19.4 — CONFIRMED is the one state the handoff accepts, and
          ENROLLED is terminal. Both are said in the operator's terms, with the
          human label rather than the token. */}
      {alreadyEnrolled ? (
        <div className="card">
          <h3>Already enrolled</h3>
          <p className="text-muted">
            {applicantName} has been enrolled from this admission. Enrolling is final —
            there is no second enrollment from the same admission.
          </p>
          <div className="toolbar">
            {admission.enrollment_id && canViewEnrollments ? (
              <Link className="btn btn-primary" to={`/enrollments?enrollment_id=${admission.enrollment_id}`}>
                Open the enrollment
              </Link>
            ) : null}
            {admission.student_id ? (
              <Link className="btn btn-secondary" to={`/students/${admission.student_id}`}>
                Open the student
              </Link>
            ) : null}
          </div>
        </div>
      ) : null}
      {notConfirmed ? (
        <div className="card">
          {/* REPAIR-04 — this card used to tell every unconfirmed request to
              "confirm it first". Four of the eight non-confirmed states cannot
              be confirmed at all (§19.4 gives CONTACT_SCHEDULED and DEFERRED no
              edge to CONFIRMED, and DECLINED/CANCELLED no edge at all), so for
              half of them the screen was naming an action the server refuses.
              The heading, the reason and the next step now come from the source
              tables, and the next step is simply absent where there is none. */}
          <h3>{guidance.state}</h3>
          <p className="text-muted">{guidance.why}</p>
          {guidance.next ? (
            <p className="text-muted" role="note">{guidance.next}</p>
          ) : null}
          <Link className="btn btn-secondary" to={`/admissions/${admissionId}`}>
            Back to the admission
          </Link>
        </div>
      ) : null}
      {!done && !alreadyEnrolled && !notConfirmed ? (
        <div className="card">
          {/* ---------------------------------------------------------------
              Student — shown, not asked for. */}
          <h3>Student</h3>
          {admission.student_id ? (
            <div className="detail-grid">
              <DetailItem
                label="Name"
                value={
                  student ? (
                    <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link>
                  ) : canViewStudents ? (
                    <Link to={`/students/${admission.student_id}`}>{applicantName}</Link>
                  ) : (
                    applicantName
                  )
                }
              />
              {studentNameAr || applicantNameAr ? (
                <DetailItem
                  label="الاسم بالعربية"
                  value={<span lang="ar" dir="rtl">{studentNameAr || applicantNameAr}</span>}
                />
              ) : null}
              <DetailItem label="Student code" value={student?.student_code ?? (canViewStudents ? '—' : `— ${permissionRequiredNote('students.view', 'code')}`)} />
              <DetailItem label="Status" value={<StatusBadge status={student?.status} />} />
            </div>
          ) : (
            <>
              {/* ACT-01 — Admission is the single student intake, so this is
                  where the student is MADE, from this request. It replaces a
                  paragraph that sent the operator to the Students page to
                  register the applicant a second time, by hand, and then back
                  here to find them again in a global search.

                  A CONFIRMED request without a student is now the pre-ACT-01
                  case only, and OWNER DECISION 3 rules exactly what may be done
                  with it: it stays CONFIRMED, nothing is backfilled or inferred,
                  the operator supplies what is missing, and the student is
                  materialized from that. Every word below is written for that
                  reading — "not yet", never "wrong". */}
              <p className="text-muted" role="note" data-testid="student-not-materialized">
                This admission has not produced its student yet. Creating it here is the normal
                step: it uses this request&apos;s own applicant and guardian, and links the new
                student back to this admission — so the enrollment below is for exactly this
                person, with nobody to look up.
              </p>
              {missingIntakeWords ? (
                /* OWNER DECISION 3 — "the UI/API must clearly identify which
                   required information is missing". The list is the server's,
                   said in words, and the reason it is missing is said too: an
                   operator who is told only "invalid" is an operator about to
                   invent a value. */
                <p className="text-muted" role="note" data-testid="missing-intake-data">
                  This admission was confirmed before {missingIntakeWords} was required, so it is
                  still needed. Nothing has been filled in on your behalf and nothing has been
                  changed on the old record.
                </p>
              ) : null}
              {!pickedStudent && canMaterializeStudent ? (
                <div className="form-block" data-testid="materialize-student">
                  {needsGender ? (
                    <div className="field">
                      <label className="label" htmlFor="materialize-gender">
                        Gender <span aria-hidden="true">*</span>
                      </label>
                      <select
                        id="materialize-gender"
                        className="select"
                        required
                        aria-required="true"
                        value={supplyGender}
                        onChange={(e) => setSupplyGender(e.target.value as GenderValue | '')}
                      >
                        <option value="">Select gender</option>
                        {GENDERS.map((g) => (
                          <option key={g} value={g}>{g === 'MALE' ? 'Male' : 'Female'}</option>
                        ))}
                      </select>
                      <p className="text-muted">
                        Required to create the student, and never assumed on your behalf.
                      </p>
                    </div>
                  ) : null}
                  {needsRelationship ? (
                    <div className="field">
                      <label className="label" htmlFor="materialize-relationship">
                        Guardian relationship <span aria-hidden="true">*</span>
                      </label>
                      <select
                        id="materialize-relationship"
                        className="select"
                        required
                        aria-required="true"
                        value={supplyRelationship}
                        onChange={(e) =>
                          setSupplyRelationship(e.target.value as GuardianRelationshipValue | '')
                        }
                      >
                        <option value="">Select the relationship</option>
                        {GUARDIAN_RELATIONSHIPS.map((r) => (
                          <option key={r} value={r}>{GUARDIAN_RELATIONSHIP_LABELS[r] ?? r}</option>
                        ))}
                      </select>
                      <p className="text-muted">
                        How {guardian?.full_name ?? 'the guardian on this request'} is related to{' '}
                        {applicantName}. The link is recorded with this exact relationship and is
                        not written without it.
                      </p>
                    </div>
                  ) : null}
                  <div className="form-actions">
                    <button
                      className="btn btn-primary"
                      disabled={materializing}
                      onClick={() => void materializeStudent()}
                    >
                      {materializing ? 'Creating the student…' : 'Create the student'}
                    </button>
                    <span className="text-muted">
                      Creates one student from this admission and links it back. Pressing it twice,
                      or retrying after a slow response, still leaves exactly one student.
                    </span>
                  </div>
                </div>
              ) : !pickedStudent ? (
                <p className="text-muted">
                  {permissionDenied(['admission.create', 'students.create'])} Creating the student
                  from this admission needs both.
                </p>
              ) : null}
              {pickedStudent ? (
                <>
                  <div className="detail-grid">
                    <DetailItem
                      label="Selected student"
                      value={<Link to={`/students/${pickedStudent.id}`}>{studentDisplayName(pickedStudent)}</Link>}
                    />
                    <DetailItem label="Student code" value={pickedStudent.student_code} />
                  </div>
                  <button className="btn btn-secondary" onClick={() => setPickedStudent(null)}>
                    Choose a different student
                  </button>
                </>
              ) : canViewStudents ? (
                /* The exception, and marked as one. ACT-01 makes Admission the
                   single student intake, so searching the whole Students
                   dataset is no longer how a receptionist reaches the student
                   they are enrolling — it is how a person who was ALREADY a
                   student before this admission was raised gets attached to it.
                   That case is real and the architecture still carries it
                   (`request-enrollment` accepts a `student_id` when the request
                   holds none), so the search stays. It simply stops being the
                   first thing on the card, and it costs a deliberate click that
                   says what it is for.

                   Nothing here creates a student: the search reads, the button
                   selects, and the selection is sent with the enrollment. */
                <div className="form-block" data-testid="exceptional-student-link">
                  {!linkExisting ? (
                    <>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => setLinkExisting(true)}
                      >
                        Link an existing student instead
                      </button>
                      <p className="text-muted">
                        Exceptional — only for an applicant who was already registered as a student
                        before this admission was raised. Otherwise create the student above, so the
                        record comes from this admission and carries its answers.
                      </p>
                    </>
                  ) : (
                    <>
                      {/* The search is a server search, so it reads as one: a
                          labelled search bar whose only act is to ask the
                          backend. The label keeps its exact wording — it is what
                          the operator was told to type into — and the id comes
                          from FilterField's useId, which nothing outside this
                          card referenced. */}
                      <FilterBar
                        label="Student search"
                        onSubmit={() => void runStudentSearch()}
                        actions={
                          <button
                            type="button"
                            className="btn btn-secondary"
                            disabled={searching}
                            onClick={() => void runStudentSearch()}
                          >
                            {searching ? 'Searching…' : 'Search students'}
                          </button>
                        }
                      >
                        <FilterField label="Find the student (name, code, phone or email)" wide>
                          {(id) => (
                            <input
                              id={id}
                              className="input"
                              value={studentTerm}
                              onChange={(e) => setStudentTerm(e.target.value)}
                            />
                          )}
                        </FilterField>
                      </FilterBar>
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => {
                          setLinkExisting(false)
                          setStudentHits(null)
                          setStudentScan(null)
                          setStudentTerm('')
                        }}
                      >
                        Cancel — create the student from this admission instead
                      </button>
                    </>
                  )}
                </div>
              ) : null}
              {studentHits && !pickedStudent ? (
                studentHits.length === 0 ? (
                  <p className="text-muted">
                    No student matched. {studentScan?.truncated
                      ? `The first ${studentScan.scanned} students were scanned, so a match may lie beyond them — narrow the term.`
                      : `All ${studentScan?.scanned ?? 0} students were scanned.`}
                  </p>
                ) : (
                  <DataTable
                    rows={studentHits}
                    rowKey={(s) => s.id}
                    columns={studentHitColumns}
                    caption="Students matching the search"
                  />
                )
              ) : null}
            </>
          )}
          {/* ---------------------------------------------------------------
              Guardian — context, and only context. ADR-037 §18: 1..N students
              per guardian, read rather than assumed; no billing, no payer, no
              discount and no family anything (§16.2 blockers 2-4). */}
          <h3 className="card-section">Guardian</h3>
          {guardian ? (
            <div className="detail-grid">
              <DetailItem
                label="Guardian"
                value={
                  <>
                    <Link to={`/guardians/${guardian.id}`}>{guardian.full_name}</Link>
                    {guardianStudents ? (
                      <span className="text-muted">
                        {' · '}
                        {guardianStudents.length === 1 ? '1 student' : `${guardianStudents.length} students`}
                      </span>
                    ) : null}
                  </>
                }
              />
              {guardian.full_name_ar ? (
                <DetailItem
                  label="الاسم بالعربية"
                  value={<span lang="ar" dir="rtl">{guardian.full_name_ar}</span>}
                />
              ) : null}
              <DetailItem label="Phone" value={guardian.phone ?? '—'} />
            </div>
          ) : admission.guardian_id && !canViewStudents ? (
            <p className="text-muted">
              A guardian is linked to this applicant. {permissionDenied('students.view')}
            </p>
          ) : (
            /* REPAIR-04 — the old sentence explained that reception's typed
               contact "is contact text and not a guardian record", which is a
               domain distinction the desk cannot act on, and it named no next
               step. What the operator needs to know is that nothing is blocked
               (a guardian is optional to enrol) and where a guardian is added if
               they want one. That place is the STUDENT's Guardians tab — there
               is no route that attaches a guardian to an existing admission, so
               this text must not imply one. */
            <p className="text-muted">
              {guardianContact
                ? `No guardian is linked to this applicant. Reception recorded “${guardianContact}” as the contact for this request.`
                : 'No guardian is linked to this applicant.'}
              {' '}{GUARDIAN_LINK_OPTIONAL}
              {effectiveStudentId && canUpdateStudent
                ? ' A guardian is added on the student’s Guardians tab.'
                : ''}
            </p>
          )}
          {studentGuardians && studentGuardians.length > 0 ? (
            <>
              <p className="text-muted" role="note">
                The student&apos;s own guardians, as recorded. There is no primary among them —
                the relationship is a fact, not a rank.
              </p>
              <DataTable
                rows={studentGuardians}
                rowKey={(row) => row.id}
                columns={studentGuardianColumns}
                caption="Guardians recorded for this student"
              />
            </>
          ) : null}
          {/* ---------------------------------------------------------------
              Academic path — read, not re-chosen. Cascading in the order the
              catalogue itself reads (subject → program → curriculum → level),
              with the curriculum derived from the level rather than asked for.
              `RequestEnrollmentHandler` refuses a handoff whose subject,
              program or level disagrees with the admission's, so offering to
              edit them here would offer an action the server rejects. */}
          <h3 className="card-section">Academic path</h3>
          <div className="detail-grid">
            <DetailItem
              label="Subject / language"
              value={admission.subject_id ? subjectLabel(admission.subject_id) : subjectLabel(pickedSubjectId) }
            />
            <DetailItem label="Program" value={programLabel(admission.program_id)} />
            <DetailItem
              label="Curriculum"
              value={
                curriculum
                  ? codeName(curriculum.code, curriculum.name)
                  : canViewCurricula && canViewLevels
                    ? '—'
                    : `— ${permissionRequiredNote(['curriculum.view', 'levels.view'])}`
              }
            />
            <DetailItem label="Level" value={levelLabel(admission.level_id)} />
          </div>
          <p className="text-muted" role="note">
            Carried over from the admission. Changing the path is a decision on the admission
            itself, not on this card: the enrollment is created against exactly these, and a
            different subject, program or level is refused.
          </p>
          {!admission.subject_id ? (
            canViewSubjects ? (
              <div className="field">
                <label className="label" htmlFor="enroll-subject">
                  Subject / language
                </label>
                <select
                  id="enroll-subject"
                  className="input"
                  value={pickedSubjectId}
                  onChange={(e) => setPickedSubjectId(e.target.value)}
                >
                  <option value="">Choose the subject</option>
                  {/* R-2.3: the subject is chosen for a NEW enrollment, so a
                      deactivated subject is not offered. */}
                  {creatableOptions(subjects).map((s) => (
                    <option key={s.id} value={s.id}>{codeName(s.code, s.name)}</option>
                  ))}
                </select>
                <p className="text-muted">
                  This admission carries no subject and an enrollment cannot exist without one,
                  so it is chosen once, here.
                </p>
              </div>
            ) : (
              <p className="text-muted">
                This admission carries no subject. {permissionDenied('subjects.view')} Choosing one needs it.
              </p>
            )
          ) : null}
          {/* ---------------------------------------------------------------
              Placement — read-only, and the same reading the admission shows.
              ADR-033 §20.6: an override is recorded BESIDE the recommendation,
              never over it, so both lines stay visible. Nothing is re-run. */}
          <h3 className="card-section">Placement</h3>
          <PlacementSummary
            admissionId={admissionId}
            levels={levels}
            canViewLevels={canViewLevels}
            enrollmentLevelId={admission.level_id}
            curricula={curricula}
            programs={programs}
          />
          {/* ---------------------------------------------------------------
              Group — optional, and a second command. E-5 creates the enrollment
              with no group; `assign-group` needs `enrollments.update`. No group
              is created here (G-1) and none is chosen for the operator. */}
          <h3 className="card-section">Group</h3>
          <p className="text-muted" role="note">
            Optional. The enrollment is created without a group, and assigning one is a
            separate step this card runs straight after — reported on its own line, so a
            group that could not be assigned is visible rather than assumed. Groups are
            never created here.
          </p>
          {!canViewGroups ? (
            <p className="text-muted">{permissionDenied('groups.view')}</p>
          ) : !subjectId ? (
            <p className="text-muted">
              The compatible groups appear once the subject is known.
            </p>
          ) : groups === null ? (
            <LoadingState label="Reading the compatible groups…" />
          ) : groups.length === 0 ? (
            <p className="text-muted">
              No group carries this subject, program and level yet. The enrollment can still be
              created — it simply starts without a group, and one is assigned later from the
              group screens.
            </p>
          ) : (
            <>
              <DataTable
                rows={groups}
                rowKey={(g) => g.id}
                columns={groupColumns}
                caption="Groups compatible with this admission"
              />
              <p className="text-muted">
                Only groups whose subject, program and level match this admission are listed.
                The capacity shown is the range the group declares, not a live count of free
                seats.
              </p>
            </>
          )}
          {groupId ? (
            <div className="form-block">
              <div className="detail-grid">
                <DetailItem
                  label="Selected group"
                  value={<Link to={`/groups/${groupId}`}>{groupLabel(groupId)}</Link>}
                />
                <DetailItem
                  label="Teacher"
                  value={
                    !canViewGroups ? (
                      `— ${permissionRequiredNote('groups.view', 'teachers')}`
                    ) : groupTeachers === null ? (
                      'Reading…'
                    ) : groupTeachers.length === 0 ? (
                      <span className="text-muted">No teacher is assigned to this group yet</span>
                    ) : (
                      <>
                        {groupTeachers.map((a, i) => (
                          <span key={a.id}>
                            {i > 0 ? ', ' : ''}
                            {teacherNames.get(a.teacher_id)
                              ?? (canViewTeachers ? 'Teacher' : permissionRequiredNote('teachers.view'))}
                            {' ('}
                            {ASSIGNMENT_ROLE_LABELS[a.role] ?? a.role}
                            {')'}
                          </span>
                        ))}
                      </>
                    )
                  }
                />
              </div>
              <p className="text-muted" role="note">
                The teacher is read from the group&apos;s own assignments and is never assigned
                by enrolling. The schedule and the roster live on the group, so open it rather
                than repeating it here.
              </p>
            </div>
          ) : null}
          {/* ---------------------------------------------------------------
              The one action. It posts to the ADMISSION (ACT-22): Admission
              requests, the Enrollment BC creates. It sits in the card's action
              footer, separated from the readings above, with the reason it is
              refused printed beside it rather than hidden behind the disabled
              state (§22: the gate is UX, the backend is authoritative). */}
          <div className="form-actions">
            <button
              className="btn btn-primary"
              disabled={busy || ctaBlocker !== null}
              onClick={() => void createEnrollment()}
            >
              {busy ? 'Creating the enrollment…' : 'Create Enrollment'}
            </button>
            <span className="text-muted">
              {ctaBlocker
                ?? (groupId
                  ? `Creates the enrollment for ${applicantName}, then assigns ${groupLabel(groupId)}. No invoice and no payment are created.`
                  : `Creates the enrollment for ${applicantName}, with no group yet. No invoice and no payment are created.`)}
            </span>
          </div>
        </div>
      ) : null}
      {/* -------------------------------------------------------------------
          What happened, and where it goes next. Every onward step is a link the
          operator takes deliberately: this screen makes no finance call. */}
      {done && outcome ? (
        <div className="card">
          <h3>Enrollment created</h3>
          <div className="detail-grid">
            <DetailItem
              label="Enrollment"
              value={
                outcome.enrollment?.enrollment_number
                  ?? (canViewEnrollments ? 'Created' : `Created — ${permissionRequiredNote('enrollments.view', 'number')}`)
              }
            />
            <DetailItem label="Student" value={
              student ? (
                <Link to={`/students/${student.id}`}>{studentDisplayName(student)}</Link>
              ) : pickedStudent ? (
                <Link to={`/students/${pickedStudent.id}`}>{studentDisplayName(pickedStudent)}</Link>
              ) : (
                applicantName
              )
            } />
            <DetailItem label="Level" value={levelLabel(outcome.enrollment?.level_id ?? admission.level_id)} />
            <DetailItem
              label="Enrollment status"
              value={
                outcome.enrollment?.status
                  ? <StatusBadge status={outcome.enrollment.status} />
                  : <span className="text-muted">—</span>
              }
            />
          </div>
          {/* E-5 — the group is its own command, so its outcome is its own
              sentence. Silence here would let a group-less enrollment pass as
              a grouped one. */}
          {outcome.groupError ? (
            <ErrorState message={outcome.groupError} />
          ) : groupGuidance ? (
            /* PILOT-HARDENING-F1 — the group-less outcome, now with the way
               forward named. This sentence used to send the operator to "the
               group screens", which is not where Assign group lives: it is on
               the student's own Enrollments tab. Guidance only — nothing here
               assigns a group or activates the enrollment. */
            <div role="note">
              <p className="text-muted" style={{ margin: 0 }}>{groupGuidance.why}</p>
              {canAssignGroup ? (
                <>
                  {groupGuidance.next ? (
                    <p className="text-muted" style={{ marginTop: 4 }}>{groupGuidance.next}</p>
                  ) : null}
                  {effectiveStudentId ? (
                    <Link
                      className="btn btn-primary"
                      style={{ marginTop: 8 }}
                      to={studentEnrollmentsPath(effectiveStudentId)}
                    >
                      Assign group / continue enrollment
                    </Link>
                  ) : null}
                </>
              ) : (
                /* No claim, no promise: the Assign group control does not exist
                   on the destination tab for this principal, so the panel says
                   which permission is missing in the app's own language and
                   offers no workaround. Granting it is governance (F2), not
                   something this card may imply. */
                <p className="text-muted" style={{ marginTop: 4 }}>
                  {permissionDenied('enrollments.update')} Assigning a group is done on the
                  student&apos;s Enrollments tab by a colleague who has it.
                </p>
              )}
            </div>
          ) : (
            <p className="text-muted" role="note">
              {`Assigned to ${groupLabel(groupId)}.`}
            </p>
          )}
          <div className="toolbar">
            {outcome.enrollmentId && canViewEnrollments ? (
              <Link className="btn btn-primary" to={`/enrollments?enrollment_id=${outcome.enrollmentId}`}>
                Open the enrollment
              </Link>
            ) : null}
            {effectiveStudentId ? (
              <Link className="btn btn-secondary" to={`/students/${effectiveStudentId}`}>
                Open the student
              </Link>
            ) : null}
            <Link className="btn btn-secondary" to={`/admissions/${admissionId}`}>
              Back to the admission
            </Link>
          </div>
          {/* -----------------------------------------------------------------
              Finance — a handoff, never a call. `POST /finance/contracts` IS the
              invoice issuance (ADR-035 §10) and takes an amount this screen has
              no authority to decide: pricing ownership (GD-3/GD-4), billing
              cadence (GD-1) and any discount (GD-12) are undecided, so Finance
              names the figures on its own screen. */}
          <h4 className="card-section">Finance</h4>
          {contract ? (
            <p className="text-muted">
              A study contract already exists for this enrollment.{' '}
              <Link to={`/finance/contracts/${contract.id}`}>Open it</Link>.
            </p>
          ) : outcome.enrollmentId && canHandoffFinance ? (
            <>
              <p className="text-muted">
                Enrolling created no contract, no invoice and no payment. Issuing the study
                contract is Finance&apos;s own act, with Finance&apos;s own figures.
              </p>
              <Link
                className="btn btn-secondary"
                to={`/finance/contracts/new?enrollment_id=${outcome.enrollmentId}`}
              >
                Hand off to Finance
              </Link>
            </>
          ) : (
            <p className="text-muted">
              Enrolling created no contract, no invoice and no payment.{' '}
              {permissionDenied(['finance.contract_create', 'finance.invoice_create'])} The one
              command issues the contract and its first invoice together.
            </p>
          )}
        </div>
      ) : null}
    </div>
  )
}
