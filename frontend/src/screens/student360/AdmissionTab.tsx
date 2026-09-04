import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AdmissionRequest } from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../../components/ui'
import { admissionEnrollmentSummary, loadFailureText } from '../../components/operatorGuidance'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied, permissionRequiredNote } from '../../auth/permissionMessages'
import type { Student360TabProps } from './tabs'

// ACT-29 (Enrollment V2) — Student 360 Admission panel.
//
// This is the missing link in the chain the workspace already showed the tail
// of: Student → **Admission** → Enrollment → Group → Schedule → Attendance →
// Assessments → Finance. Before this panel a student's admission history was
// only reachable by searching the Admissions list for their name, and the
// forward link that ADR-033 §19.5 stores (`admission_requests.enrollment_id`)
// was invisible from the student's side.
//
// One read, no new endpoint and no new permission:
//   GET /admission-requests?student_id={id}      admission.view
// The identity filter is the one ACT-29 added to `ListAdmissionRequestsQuery`;
// without it this panel would have had to page the whole list and match names,
// which is exactly the guesswork §19.5 stores an id to avoid.
//
// **Nothing here duplicates the Admission screen.** No placement reading, no
// contact history, no decision control: the panel names the request, says where
// it stands in words, and hands off. The academic path is deliberately absent
// too — an admission carries program/level as ids, and resolving them to names
// would mean two more reference reads for data the admission screen already
// shows properly one click away.
//
// The enrollment side of the chain costs no request at all: the shell already
// holds this student's enrollments, so a request that reached ENROLLED is
// matched against them by id and named by its enrollment number. If the
// enrollment is not in that list (it needs `enrollments.view`), the panel says
// so rather than inventing a link.
export default function AdmissionTab({ studentId, enrollments }: Student360TabProps) {
  const { user } = useAuth()
  const permissions = user?.permissions ?? []
  const canEnroll = permissions.includes('admission.enroll')
  const canViewEnrollments = permissions.includes('enrollments.view')
  // REPAIR-04, wording only: whether the "what next" sentence may name the
  // decision or the follow-up controls on the admission page. This panel offers
  // neither and gates nothing on them.
  const canDecide = permissions.includes('admission.decide')
  const canNote = permissions.includes('admission.create')

  const [requests, setRequests] = useState<AdmissionRequest[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!studentId) return
    void api
      .get<AdmissionRequest[]>('/api/v1/admission-requests', { student_id: studentId })
      .then((r) => {
        if (!r.ok || !Array.isArray(r.data)) {
          setError(loadFailureText(r.status, r.error, 'the admission history for this student'))
          setRequests([])
          return
        }
        setError(null)
        setRequests(r.data)
      })
  }, [studentId])

  if (requests === null) return <LoadingState label="Loading admission history…" />

  // FRONTEND V2 §8/§24 PHASE 4 — the panel's one list, on the shared table.
  // Rebuilt per render because every cell closes over this render's data: the
  // forward link is resolved against the shell's enrollment list, and the CTA
  // against the claims this principal holds.
  const columns: Column<AdmissionRequest>[] = [
    {
      key: 'applicant',
      header: 'Applicant',
      cell: (req) => {
        const arabic = [req.first_name_ar, req.last_name_ar].filter(Boolean).join(' ')
        return (
          <>
            <Link to={`/admissions/${req.id}`}>
              {`${req.first_name} ${req.last_name}`.trim()}
            </Link>
            {arabic ? (
              <div lang="ar" dir="rtl" className="text-muted text-sm">
                {arabic}
              </div>
            ) : null}
          </>
        )
      },
    },
    { key: 'stage', header: 'Stage', cell: (req) => <StatusBadge status={req.status} /> },
    {
      key: 'enrollment',
      header: 'Enrollment',
      cell: (req) => {
        // The forward link, resolved from data the shell already has.
        const enrollment = req.enrollment_id
          ? enrollments.find((en) => en.id === req.enrollment_id) ?? null
          : null
        if (enrollment) {
          return (
            <Link to={`/students/${studentId}?tab=enrollments`}>
              {enrollment.enrollment_number ?? 'View enrollment'}
            </Link>
          )
        }
        // Traceability exists; reading the enrollment does not.
        if (req.enrollment_id) {
          return canViewEnrollments
            ? 'Enrolled — the enrollment is not in this student’s list'
            : `Enrolled — ${permissionRequiredNote('enrollments.view', 'number')}`
        }
        return 'Not enrolled'
      },
    },
    {
      key: 'next',
      header: 'Next',
      // The only act offered from here, and only where the admission workflow
      // already allows it: CONFIRMED is the one stage that may be enrolled. The
      // card it opens creates the enrollment; this panel never does, and no
      // stage is ever advanced from here.
      //
      // REPAIR-04 — the fallback used to read "Enrolling becomes available once
      // the request is confirmed" for every other stage, including the two that
      // cannot be confirmed and the two that are closed. It now says where the
      // request actually stands and what the desk does about it, and says
      // nothing where there is nothing to do.
      cell: (req) =>
        req.status === 'CONFIRMED' && canEnroll ? (
          <Link className="btn btn-primary btn-sm" to={`/admissions/${req.id}/enroll`}>
            Create Enrollment
          </Link>
        ) : (
          <span className="text-muted text-sm">
            {req.status === 'CONFIRMED'
              ? permissionDenied('admission.enroll')
              : req.status === 'ENROLLED'
                ? 'Already enrolled'
                : admissionEnrollmentSummary(req.status, { canDecide, canNote })}
          </span>
        ),
    },
  ]

  return (
    <div>
      {error ? <ErrorState message={error} /> : null}

      <h3>Admission</h3>
      <p className="text-muted">
        Every admission request recorded against this student, and where each one ended.
        A confirmed request is the shortest way to enroll: it carries the academic path and
        the placement decision across, so nothing is entered twice.
      </p>

      {requests.length === 0 ? (
        <EmptyState
          title="No admission request"
          hint="This student was registered directly, or their request is recorded under a different student. Enrolling does not require one."
        />
      ) : (
        <DataTable
          rows={requests}
          rowKey={(req) => req.id}
          columns={columns}
          caption="Admission requests recorded for this student"
        />
      )}
    </div>
  )
}
