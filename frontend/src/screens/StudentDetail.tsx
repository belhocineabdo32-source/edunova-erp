// EduNova Operational UX (UX-02) — Student 360 workspace shell.
//
// FIND STUDENT → UNDERSTAND STUDENT → ACT IMMEDIATELY.
//
// ACT-14 restructured this screen. It used to be a single 704-line component
// that fetched every section on arrival — identity, enrollments, three name
// maps, sessions, one attendance request per enrollment, one contract request
// per enrollment, assessments and certificates — whether or not the operator
// looked at any of it. S360-2 recorded that fan-out as the defect and the
// tabbed, deep-linkable, lazy-loaded workspace as the DECIDED design.
//
// What this file is now:
//   * the identity header and the situation summary,
//   * the tab bar, and
//   * a Suspense boundary that mounts exactly ONE lazily-imported panel.
//
// The shell itself reads two endpoints:
//   - GET /students/{id}                identity
//   - GET /enrollments?student_id=      the enrollment list every tab needs
//
// Everything else is a tab's own business, fetched when that tab mounts. The
// panels live in ./student360/ and are registered in ./student360/tabs.ts.
//
// The active tab lives in the URL as ``?tab=`` (P-10, "route is state"), so a
// deep link opens the panel it names and a reload stays where the operator was.
// Backend remains authoritative; this UI never invents data or business rules.

import { Suspense, useCallback, useEffect, useState } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { api, type Enrollment, type Student } from '../api/client'
import { KpiCard, KpiGrid } from '../components/KpiCard'
import PageHeader from '../components/PageHeader'
import { TabPanel, Tabs } from '../components/Tabs'
import { DetailItem, EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { studentDisplayName } from '../api/studentSearch'
import { findTab, resolveTabId, visibleTabs } from './student360/tabs'
import { loadFailureText } from '../components/operatorGuidance'

// X-DP-06 item 1 (2026-12-04) — the header states the guardian's absence
// plainly. An em dash reads as "loading" or "unknown"; "Not registered" says
// what is true: this student has no free-text guardian on record. The
// structured guardian link lives in the Guardians tab and is neither ranked
// nor called "primary" here.
function registeredOr(value: string | null | undefined): string {
  return value && value.trim() ? value : 'Not registered'
}

export default function StudentDetail() {
  const { studentId } = useParams<{ studentId: string }>()
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()

  const permissions = user?.permissions ?? []
  const canViewStudents = permissions.includes('students.view')
  const canUpdate = permissions.includes('students.update')
  const canViewEnrollments = permissions.includes('enrollments.view')
  const canEnroll = permissions.includes('enrollments.create')
  const canAdmissionCreate = permissions.includes('admission.create')
  const canAssessmentCreate = permissions.includes('assessment.create')

  const [student, setStudent] = useState<Student | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [enrollmentsError, setEnrollmentsError] = useState<string | null>(null)

  const activeTabId = resolveTabId(searchParams.get('tab'), permissions)
  const tabs = visibleTabs(permissions)
  const activeTab = findTab(activeTabId)
  const activeTabPermitted = activeTab ? permissions.includes(activeTab.permission) : false

  const loadEnrollments = useCallback(async (): Promise<Enrollment[]> => {
    if (!studentId || !canViewEnrollments) return []
    const e = await api.get<Enrollment[]>('/api/v1/enrollments', { student_id: studentId })
    if (!e.ok) {
      setEnrollmentsError(loadFailureText(e.status, e.error, 'the enrollments for this student'))
      return []
    }
    setEnrollmentsError(null)
    return e.data ?? []
  }, [studentId, canViewEnrollments])

  useEffect(() => {
    if (!studentId || !canViewStudents) return
    let cancelled = false
    const load = async () => {
      setLoading(true)
      setError(null)
      const s = await api.get<Student>(`/api/v1/students/${studentId}`)
      if (cancelled) return
      if (!s.ok || !s.data) {
        setError(loadFailureText(s.status, s.error, 'this student'))
        setLoading(false)
        return
      }
      setStudent(s.data)
      setLoading(false)
      const list = await loadEnrollments()
      if (!cancelled) setEnrollments(list)
    }
    void load()
    return () => { cancelled = true }
  }, [studentId, canViewStudents, loadEnrollments])

  const onEnrollmentsChanged = useCallback(async () => {
    setEnrollments(await loadEnrollments())
  }, [loadEnrollments])

  const selectTab = (id: string) => {
    const next = new URLSearchParams(searchParams)
    next.set('tab', id)
    // Replace rather than push: flipping between panels of one workspace is not
    // navigation, and Back should return to the list the operator came from.
    setSearchParams(next, { replace: true })
    setNotice(null)
  }

  if (!canViewStudents) {
    return <EmptyState title="No access" hint={permissionDenied('students.view', { contact: true })} />
  }
  if (error) return <ErrorState message={error} />
  if (loading || !student) return <LoadingState label="Loading student…" />

  const enrollmentList = enrollments ?? []
  const activeEnrollmentCount = enrollmentList.filter((en) => en.status === 'ACTIVE').length
  const enrolledGroups = Array.from(
    new Set(enrollmentList.map((en) => en.group_id ?? en.current_group_id).filter(Boolean) as string[]),
  )

  return (
    <div className="student-360">
      {/* FRONTEND V2 §8 — the identity header. The trail's last crumb is
          "Student" and NOT the student's name: the name is the <h1>, and a crumb
          that repeated it would print it twice on the page. The four actions are
          the only ones this workspace owns; each stays gated at the call site so
          the UX gate is readable here and the backend stays authoritative (§22). */}
      <PageHeader
        breadcrumb={[{ label: 'Students', to: '/students' }, { label: 'Student' }]}
        title={studentDisplayName(student)}
        subtitle="One student, read section by section. Each section loads when it is opened, so nothing is fetched on the chance it might be looked at."
        actions={
          <>
            {canEnroll ? (
              <Link className="btn btn-primary" to={`/students/${student.id}/enroll`}>+ Enroll Student</Link>
            ) : null}
            {canAdmissionCreate ? (
              <Link className="btn btn-secondary" to={`/admissions/new?studentId=${student.id}`}>+ New Admission</Link>
            ) : null}
            {canAssessmentCreate ? (
              <Link className="btn btn-secondary" to={`/assessments/new?studentId=${student.id}`}>+ New Assessment</Link>
            ) : null}
            {canUpdate ? (
              <Link className="btn btn-secondary" to={`/students/${student.id}/edit`}>Edit</Link>
            ) : null}
          </>
        }
      />

      {notice ? <div className="alert alert-success" role="status">{notice}</div> : null}

      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Code" value={student.student_code} />
          <DetailItem label="Status" value={<StatusBadge status={student.status} />} />
          <DetailItem label="Email" value={student.email} />
          <DetailItem label="Phone" value={student.phone} />
          <DetailItem label="Guardian" value={registeredOr(student.guardian_name)} />
          <DetailItem label="Guardian phone" value={registeredOr(student.guardian_phone)} />
          <DetailItem label="الاسم بالعربية" value={student.first_name_ar} />
          <DetailItem label="اللقب بالعربية" value={student.last_name_ar} />
        </div>
      </div>

      {/* SITUATION SUMMARY — only what the shell's own two requests support.
          The attendance and assessment counts that used to sit here are gone on
          purpose: each one cost a full section fetch on every visit, which is
          the fan-out this act removes. The counts now live where their data
          does, one tab click away. Both numbers below are counted from the
          enrollment list already in hand — neither is a second request and
          neither is an estimate (§5, §21). */}
      <KpiGrid>
        <KpiCard
          label="Enrollments"
          value={enrollments === null ? '…' : enrollmentList.length}
          hint={`${activeEnrollmentCount} active`}
        />
        <KpiCard
          label="Groups"
          value={enrolledGroups.length}
          hint={enrolledGroups.length === 0 ? 'not assigned' : 'assigned'}
        />
      </KpiGrid>

      {enrollmentsError ? <ErrorState message={enrollmentsError} /> : null}

      {tabs.length === 0 ? (
        <EmptyState
          title="No sections available"
          hint="This student's enrollments, attendance, finance, assessments and certificates each need their own view permission."
        />
      ) : (
        <>
          {/* §24 PHASE 2/4 — the shared <Tabs>, which this screen's own markup
              was generalised into: same DOM, same ids, plus the ARIA keyboard
              pattern. The selection stays URL state (?tab=), so a deep link and
              a reload still open the panel they name (§23). */}
          <Tabs
            tabs={tabs.map((tab) => ({ id: tab.id, label: tab.label }))}
            activeId={activeTabId}
            onSelect={selectTab}
            label="Student sections"
            panelId="student-360-panel"
            idPrefix="student-360-tab"
          />

          <TabPanel id="student-360-panel" labelledBy={`student-360-tab-${activeTabId}`}>
            {enrollments === null ? (
              <LoadingState label="Loading student context…" />
            ) : !activeTab ? (
              <EmptyState title="Unknown section" hint="Choose a section above." />
            ) : !activeTabPermitted ? (
              // Deep-linked to a panel this principal cannot use. Say what is
              // missing in operator language rather than naming the claim, and
              // rather than silently showing a different tab.
              <EmptyState
                title={`${activeTab.label} is not available`}
                hint={permissionDenied(activeTab.permission, { contact: true })}
              />
            ) : (
              <Suspense fallback={<LoadingState label={`Loading ${activeTab.label.toLowerCase()}…`} />}>
                <activeTab.Component
                  studentId={studentId ?? ''}
                  student={student}
                  enrollments={enrollmentList}
                  onNotice={setNotice}
                  onEnrollmentsChanged={onEnrollmentsChanged}
                />
              </Suspense>
            )}
          </TabPanel>
        </>
      )}
    </div>
  )
}
