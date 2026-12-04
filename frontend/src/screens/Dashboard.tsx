import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { api, type AdmissionRequest, type Enrollment, type FinanceContract, type Lesson } from '../api/client'
import PageHeader from '../components/PageHeader'
import { KpiCard, KpiGrid } from '../components/KpiCard'
import DataTable from '../components/DataTable'
import ActivityList, { type ActivityItem } from '../components/ActivityList'
import { LoadingState, StatusBadge } from '../components/ui'

// D2 — Operational Dashboard (not decorative).
// Every card answers "What needs to happen today?" from existing contracts only:
// - GET /admission-requests       -> NEW admissions
// - GET /enrollments              -> PENDING/WAITING enrollments
// - GET /finance/contracts        -> outstanding (invoices embedded)
// - GET /lessons?status=SCHEDULED -> today's classes (client date filter, limit 100)
// Sections load independently; failures never take down the page. Nothing invented.
//
// FRONTEND V2 (§3, §5, §24 PHASE 3): this screen is the reference dashboard's
// KPI-row + main-column + activity-cards layout, rendered with the PHASE 2
// primitives. The request set, the permission gates, the client date filter and
// every navigation target are byte-for-byte the ones above — §5 forbids adding a
// KPI that no endpoint answers, so there is still no attendance-rate card, no
// revenue trend and no "vs last month" delta anywhere on this page.

const NEEDS_ENROLLMENT_STATUSES = ['PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT'] as const
const LESSONS_LIMIT = 100
const TODAY_TABLE_LIMIT = 8
const ACTIVITY_LIMIT = 5
const todayKey = new Date().toDateString()
const isToday = (iso?: string | null): boolean => (iso ? new Date(iso).toDateString() === todayKey : false)
const hhmm = (iso?: string | null): string =>
  iso ? new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—'

export default function Dashboard() {
  const { user, isAuthenticated } = useAuth()
  const [admissions, setAdmissions] = useState<AdmissionRequest[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [contracts, setContracts] = useState<FinanceContract[] | null>(null)
  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)

  const canAdmission = user?.permissions?.includes('admission.view') ?? false
  const canEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canContracts = user?.permissions?.includes('finance.contract_view') ?? false
  const canInvoices = user?.permissions?.includes('finance.invoice_view') ?? false
  const canLessons = user?.permissions?.includes('teaching.view') ?? false
  const hasAny = canAdmission || canEnrollments || canContracts || canInvoices || canLessons

  useEffect(() => {
    if (!isAuthenticated || !hasAny) { setLoading(false); return }
    const tasks: Promise<void>[] = []
    if (canAdmission) tasks.push((async () => {
      const r = await api.get<AdmissionRequest[]>('/api/v1/admission-requests')
      if (r.ok) setAdmissions(r.data ?? []); else setErrors((e) => ({ ...e, admissions: r.error?.message ?? 'Failed to load admissions' }))
    })())
    if (canEnrollments) tasks.push((async () => {
      const r = await api.get<Enrollment[]>('/api/v1/enrollments')
      if (r.ok) setEnrollments(r.data ?? []); else setErrors((e) => ({ ...e, enrollments: r.error?.message ?? 'Failed to load enrollments' }))
    })())
    if (canContracts || canInvoices) tasks.push((async () => {
      const r = await api.get<FinanceContract[]>('/api/v1/finance/contracts')
      if (r.ok) setContracts(r.data ?? []); else setErrors((e) => ({ ...e, finance: r.error?.message ?? 'Failed to load finance' }))
    })())
    if (canLessons) tasks.push((async () => {
      const r = await api.get<Lesson[]>('/api/v1/lessons', { status: 'SCHEDULED', limit: LESSONS_LIMIT })
      if (r.ok) setLessons(r.data ?? []); else setErrors((e) => ({ ...e, lessons: r.error?.message ?? 'Failed to load lessons' }))
    })())
    setLoading(true)
    void Promise.all(tasks).finally(() => setLoading(false))
  }, [isAuthenticated, canAdmission, canEnrollments, canContracts, canInvoices, canLessons, hasAny])

  const newAdmissions = useMemo(() => (admissions ?? []).filter((a) => a.status === 'NEW'), [admissions])
  const pendingEnrollments = useMemo(() => (enrollments ?? []).filter((e) => NEEDS_ENROLLMENT_STATUSES.includes((e.status ?? '') as typeof NEEDS_ENROLLMENT_STATUSES[number])), [enrollments])
  const outstandingContracts = useMemo(() => (contracts ?? []).filter((c) => (c.invoices ?? []).some((inv) => Number(inv.balance) > 0)), [contracts])
  const outstandingTotal = useMemo(() => outstandingContracts.reduce((s, c) => s + (c.invoices ?? []).reduce((ss, inv) => ss + Number(inv.balance ?? 0), 0), 0), [outstandingContracts])
  const lessonsToday = useMemo(() => (lessons ?? []).filter((l) => isToday(l.date)).sort((a, b) => String(a.start_time ?? '').localeCompare(String(b.start_time ?? ''))), [lessons])
  const registrationsToday = useMemo(() => (admissions ?? []).filter((a) => isToday(a.created_at)), [admissions])
  const paymentsToday = useMemo(() => (contracts ?? []).flatMap((c) => (c.invoices ?? []).flatMap((inv) => (inv.payments ?? []).map((p) => ({ payment: p, invoiceId: inv.id })))).filter(({ payment }) => isToday(payment.paid_at)), [contracts])

  const registrationItems: ActivityItem[] = useMemo(
    () => newAdmissions.slice(0, ACTIVITY_LIMIT).map((a) => ({
      id: a.id,
      title: `${a.first_name} ${a.last_name}`.trim() || a.id,
      meta: a.created_at ? `Received ${hhmm(a.created_at)}` : undefined,
      trailing: <StatusBadge status={a.status} />,
      icon: '📋',
      tone: 'primary' as const,
      to: `/admissions/${a.id}`,
    })),
    [newAdmissions],
  )

  const paymentItems: ActivityItem[] = useMemo(
    () => paymentsToday.slice(0, ACTIVITY_LIMIT).map(({ payment, invoiceId }, i) => ({
      id: `${invoiceId}-${i}`,
      title: `${payment.method} · ${payment.amount}`,
      meta: `Invoice ${invoiceId.slice(0, 8)}`,
      trailing: hhmm(payment.paid_at),
      icon: '💵',
      tone: 'success' as const,
      to: `/finance/invoices/${invoiceId}`,
    })),
    [paymentsToday],
  )

  const dateLabel = new Date().toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })
  const loadErrors = [errors.admissions, errors.enrollments, errors.finance, errors.lessons].filter(Boolean)

  if (!isAuthenticated) return null

  const header = (
    <PageHeader
      title="Dashboard"
      subtitle={`Today · ${dateLabel}`}
      actions={
        <>
          <Link className="btn btn-primary" to="/admissions/new">＋ New Registration</Link>
          <Link className="btn btn-secondary" to="/reception">Open Reception</Link>
        </>
      }
    />
  )

  // No operational claim at all: say so instead of rendering an empty grid.
  if (!hasAny) {
    return (
      <div>
        {header}
        <p className="text-muted">No operational permissions assigned.</p>
      </div>
    )
  }

  if (loading) {
    return (
      <div>
        {header}
        <LoadingState label="Loading dashboard…" />
      </div>
    )
  }

  return (
    <div>
      {header}

      {/* KPIs — honest counts from existing contracts, linked to their workspaces */}
      <section aria-label="Overview">
        <KpiGrid columns={4}>
          {canAdmission ? (
            <Link className="kpi-link" to="/admissions">
              <KpiCard
                label="New admissions"
                value={admissions === null ? '—' : newAdmissions.length}
                hint={registrationsToday.length > 0 ? `${registrationsToday.length} received today` : undefined}
                icon="📋"
                tone="primary"
              />
            </Link>
          ) : null}
          {canEnrollments ? (
            <Link className="kpi-link" to="/enrollments">
              <KpiCard
                label="Pending enrollments"
                value={enrollments === null ? '—' : pendingEnrollments.length}
                hint="Awaiting placement or payment"
                icon="🧾"
                tone="warning"
              />
            </Link>
          ) : null}
          {canContracts && canInvoices ? (
            <Link className="kpi-link" to="/finance/accounts">
              <KpiCard
                label="Outstanding invoices"
                value={contracts === null ? '—' : outstandingContracts.length}
                hint={contracts === null ? undefined : `${outstandingTotal} DZD outstanding`}
                icon="💰"
                tone="danger"
              />
            </Link>
          ) : null}
          {canLessons ? (
            <Link className="kpi-link" to="/schedule">
              <KpiCard
                label="Classes today"
                value={lessons === null ? '—' : lessonsToday.length}
                hint={dateLabel}
                icon="📘"
                tone="success"
              />
            </Link>
          ) : null}
        </KpiGrid>
        {loadErrors.length > 0 ? (
          <div className="alert alert-error" role="alert">{loadErrors.join(' · ')}</div>
        ) : null}
      </section>

      {/* Today's classes — client date filter over the bounded lesson page */}
      {canLessons ? (
        <section aria-label="Today's classes" className="dash-section">
          <div className="section-header">
            <h2 className="section-title">Today&apos;s classes</h2>
            <Link className="linklike" to="/schedule">Full schedule</Link>
          </div>
          <div className="card card-flush">
            <DataTable
              rows={lessons === null ? null : lessonsToday.slice(0, TODAY_TABLE_LIMIT)}
              rowKey={(l) => l.id}
              loadingLabel="Loading today's classes…"
              emptyTitle="No classes scheduled today"
              emptyHint="Scheduled lessons for other days are on the Schedule screen."
              caption="Classes scheduled for today"
              columns={[
                { key: 'time', header: 'Time', cell: (l) => hhmm(l.start_time) },
                { key: 'group', header: 'Group', cell: (l) => (l.group_id ? `group ${l.group_id.slice(0, 8)}` : '—') },
                { key: 'lesson', header: 'Lesson', cell: (l) => `Lesson ${l.lesson_number ?? '—'}` },
                { key: 'teacher', header: 'Teacher', cell: (l) => l.teacher_name || l.teacher_id || '—', secondary: true },
                { key: 'open', header: '', align: 'end', cell: (l) => <Link to={`/lessons/${l.id}`}>Open</Link> },
              ]}
            />
          </div>
          {lessons && lessons.length >= LESSONS_LIMIT ? (
            <p className="text-muted text-xs">Showing first {LESSONS_LIMIT} scheduled lessons — open Schedule to see more.</p>
          ) : null}
        </section>
      ) : null}

      {/* New registrations + Payments — side by side, honest empties */}
      <section aria-label="Today's activity" className="dash-section">
        <div className="dash-columns">
          {canAdmission ? (
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">New registrations</h2>
                <Link className="linklike" to="/admissions">Open</Link>
              </div>
              {admissions === null ? (
                <LoadingState />
              ) : registrationItems.length === 0 ? (
                <p className="text-muted text-sm">No new admissions.</p>
              ) : (
                <ActivityList
                  label="New registrations"
                  items={registrationItems}
                  footer={registrationsToday.length > 0 ? <span className="text-muted text-xs">{registrationsToday.length} registration(s) today</span> : undefined}
                />
              )}
            </div>
          ) : null}
          {canContracts || canInvoices ? (
            <div className="card">
              <div className="card-header">
                <h2 className="card-title">Payments</h2>
                <Link className="linklike" to="/finance/accounts">Open</Link>
              </div>
              {contracts === null ? (
                <LoadingState />
              ) : paymentItems.length === 0 ? (
                <p className="text-muted text-sm">No payments recorded today.</p>
              ) : (
                <ActivityList
                  label="Payments recorded today"
                  items={paymentItems}
                  footer={outstandingContracts.length > 0 ? <span className="text-muted text-xs">{outstandingContracts.length} contract(s) with outstanding balance</span> : undefined}
                />
              )}
            </div>
          ) : null}
        </div>
      </section>

      {/* Quick actions — same routes as spec, no duplicate screens */}
      <section aria-label="Quick actions" className="dash-section">
        <h2 className="section-title">Quick actions</h2>
        <div className="row">
          <Link className="btn btn-secondary" to="/students">Find Student</Link>
          <Link className="btn btn-secondary" to="/schedule">Today&apos;s Classes</Link>
          <Link className="btn btn-secondary" to="/finance/accounts">Payments</Link>
          <Link className="btn btn-secondary" to="/attendance/workspace">Attendance</Link>
          <Link className="btn btn-primary" to="/admissions/new">New Registration</Link>
        </div>
      </section>

      {/* Unavailable — honest about what's not there */}
      <p className="text-muted text-xs dash-footnote">
        Attendance requiring action and upcoming classes beyond today are shown via Reception and Schedule. No synthetic metrics displayed — every number above comes from an existing API contract.
      </p>
    </div>
  )
}
