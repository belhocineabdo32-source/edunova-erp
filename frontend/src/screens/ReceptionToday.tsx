// EduNova Operational UX (UX-03) — Reception Workspace (Reception Today).
//
// An OPERATIONAL COCKPIT — not an analytics dashboard, not a notification
// engine, not a task engine. Everything shown is STATE-DERIVED operational
// context from EXISTING certified endpoints:
//
//   - GET /admission-requests       -> NEW admissions + today's registrations
//   - GET /enrollments              -> pending/waiting enrollments
//   - GET /finance/contracts        -> outstanding invoices + today's payments
//                                     (contracts embed invoices + payments)
//   - GET /lessons?status=SCHEDULED -> today's schedule (client date filter;
//                                     no server date filter, bounded limit 100)
//
// Every section is permission-gated by EXISTING claims; sections the user
// cannot act on are not loaded (no pointless 403s). Independent sections
// load in parallel and one failure never takes down the rest.
//
// Language rule: we say "Needs attention" / "New" / "Pending" / "Outstanding"
// — we never claim "alerts" or "KPI thresholds" (none exist).

import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type AdmissionRequest,
  type Enrollment,
  type FinanceContract,
  type Lesson,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import TopbarSearch from '../components/TopbarSearch'
import QuickActions from '../components/QuickActions'

const NEEDS_ENROLLMENT_STATUSES = ['PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT'] as const
const LESSONS_TODAY_LIMIT = 100

const todayDateKey = new Date().toDateString()
const isToday = (iso?: string | null): boolean => (iso ? new Date(iso).toDateString() === todayDateKey : false)

export default function ReceptionToday() {
  const { user } = useAuth()

  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewAdmissions = user?.permissions?.includes('admission.view') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canViewContracts = user?.permissions?.includes('finance.contract_view') ?? false
  const canViewInvoices = user?.permissions?.includes('finance.invoice_view') ?? false
  const canViewPayments = user?.permissions?.includes('finance.payment_view') ?? false
  const canViewLessons = user?.permissions?.includes('teaching.view') ?? false

  const [admissions, setAdmissions] = useState<AdmissionRequest[] | null>(null)
  const [enrollments, setEnrollments] = useState<Enrollment[] | null>(null)
  const [contracts, setContracts] = useState<FinanceContract[] | null>(null)
  const [lessons, setLessons] = useState<Lesson[] | null>(null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [loading, setLoading] = useState(true)

  const hasAnyCapability =
    canViewStudents || canViewAdmissions || canViewEnrollments || canViewContracts || canViewPayments || canViewLessons

  useEffect(() => {
    if (!hasAnyCapability) {
      setLoading(false)
      return
    }
    const tasks: Array<Promise<void>> = []

    if (canViewAdmissions) {
      tasks.push((async () => {
        try {
          const r = await api.get<AdmissionRequest[]>('/api/v1/admission-requests')
          if (r.ok) {
            setAdmissions(r.data ?? [])
          } else {
            setErrors((e) => ({ ...e, admissions: r.error?.message ?? 'Could not load admissions' }))
          }
        } catch {
          setErrors((e) => ({ ...e, admissions: 'Could not load admissions' }))
        }
      })())
    }
    if (canViewEnrollments) {
      tasks.push((async () => {
        try {
          const r = await api.get<Enrollment[]>('/api/v1/enrollments')
          if (r.ok) {
            setEnrollments(r.data ?? [])
          } else {
            setErrors((e) => ({ ...e, enrollments: r.error?.message ?? 'Could not load enrollments' }))
          }
        } catch {
          setErrors((e) => ({ ...e, enrollments: 'Could not load enrollments' }))
        }
      })())
    }
    if (canViewContracts || canViewPayments) {
      tasks.push((async () => {
        try {
          const r = await api.get<FinanceContract[]>('/api/v1/finance/contracts')
          if (r.ok) {
            setContracts(r.data ?? [])
          } else {
            setErrors((e) => ({ ...e, finance: r.error?.message ?? 'Could not load finance' }))
          }
        } catch {
          setErrors((e) => ({ ...e, finance: 'Could not load finance' }))
        }
      })())
    }
    if (canViewLessons) {
      tasks.push((async () => {
        try {
          const r = await api.get<Lesson[]>('/api/v1/lessons', { status: 'SCHEDULED', limit: LESSONS_TODAY_LIMIT })
          if (r.ok) {
            setLessons(r.data ?? [])
          } else {
            setErrors((e) => ({ ...e, lessons: r.error?.message ?? 'Could not load lessons' }))
          }
        } catch {
          setErrors((e) => ({ ...e, lessons: 'Could not load lessons' }))
        }
      })())
    }

    setLoading(true)
    void Promise.all(tasks).finally(() => setLoading(false))
  }, [
    canViewAdmissions,
    canViewEnrollments,
    canViewContracts,
    canViewPayments,
    canViewLessons,
    hasAnyCapability,
  ])

  if (!hasAnyCapability) {
    return <EmptyState title="No access" hint="You need at least one operational permission to use Reception." />
  }
  if (loading) return <LoadingState label="Loading Reception…" />

  // --- State-derived operational context (honest, no invented thresholds) ---
  const newAdmissions = (admissions ?? []).filter((a) => a.status === 'NEW')
  const pendingEnrollments = (enrollments ?? []).filter((en) =>
    NEEDS_ENROLLMENT_STATUSES.includes((en.status ?? '') as (typeof NEEDS_ENROLLMENT_STATUSES)[number]),
  )
  const outstandingContracts = (contracts ?? []).filter((c) =>
    (c.invoices ?? []).some((inv) => Number(inv.balance) > 0),
  )
  const lessonsToday = (lessons ?? []).filter((l) => isToday(l.date)).sort((a, b) =>
    String(a.start_time ?? '').localeCompare(String(b.start_time ?? '')))
  const registrationsToday = (admissions ?? []).filter((a) => isToday(a.created_at))
  const paymentsToday = (contracts ?? [])
    .flatMap((c) =>
      (c.invoices ?? []).flatMap((inv) =>
        (inv.payments ?? []).map((p) => ({ payment: p, invoiceId: inv.id })),
      ),
    )
    .filter(({ payment }) => isToday(payment.paid_at))

  const dateLabel = new Date().toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })

  return (
    <div className="reception-today">
      <header className="reception-header">
        <div>
          <h1 style={{ margin: 0 }}>Reception</h1>
          <p className="text-muted" style={{ margin: '4px 0 0', fontSize: 'var(--text-sm)' }}>
            Today · {dateLabel}
          </p>
        </div>
        <div className="toolbar" style={{ padding: 0, gap: 8 }}>
          <TopbarSearch />
          <QuickActions />
        </div>
      </header>

      {/* NEEDS ATTENTION — state-derived operational tasks */}
      <section aria-label="Needs attention">
        <h2 style={{ marginTop: 24 }}>Needs attention</h2>
        <div className="attention-grid">
          {canViewAdmissions ? (
            <div className="card attention-card">
              <div className="card-title">New admissions</div>
              {errors.admissions ? <ErrorState message={errors.admissions} /> : null}
              {admissions === null ? (
                <LoadingState label="Loading…" />
              ) : newAdmissions.length === 0 ? (
                <EmptyState title="No new admissions" />
              ) : (
                <ul className="attention-list">
                  {newAdmissions.slice(0, 5).map((a) => (
                    <li key={a.id}>
                      <Link to={`/admissions/${a.id}`}>
                        {a.first_name} {a.last_name} <StatusBadge status={a.status} />
                      </Link>
                    </li>
                  ))}
                  {newAdmissions.length > 5 ? <li className="text-muted">+{newAdmissions.length - 5} more</li> : null}
                </ul>
              )}
              <Link className="linklike" to="/admissions">Open admissions</Link>
            </div>
          ) : null}

          {canViewEnrollments ? (
            <div className="card attention-card">
              <div className="card-title">Pending enrollments</div>
              {errors.enrollments ? <ErrorState message={errors.enrollments} /> : null}
              {enrollments === null ? (
                <LoadingState label="Loading…" />
              ) : pendingEnrollments.length === 0 ? (
                <EmptyState title="No enrollments need attention" />
              ) : (
                <ul className="attention-list">
                  {pendingEnrollments.slice(0, 5).map((en) => (
                    <li key={en.id}>
                      <Link to={`/students/${en.student_id}`}>
                        {en.level_code ?? '—'} <StatusBadge status={en.status} />
                      </Link>
                    </li>
                  ))}
                  {pendingEnrollments.length > 5 ? <li className="text-muted">+{pendingEnrollments.length - 5} more</li> : null}
                </ul>
              )}
              <Link className="linklike" to="/students">Open students</Link>
            </div>
          ) : null}

          {canViewContracts && canViewInvoices ? (
            <div className="card attention-card">
              <div className="card-title">Outstanding invoices</div>
              {errors.finance ? <ErrorState message={errors.finance} /> : null}
              {contracts === null ? (
                <LoadingState label="Loading…" />
              ) : outstandingContracts.length === 0 ? (
                <EmptyState title="No outstanding invoices" />
              ) : (
                <ul className="attention-list">
                  {outstandingContracts.slice(0, 5).map((c) => {
                    const outstanding = (c.invoices ?? []).reduce((s, inv) => s + Number(inv.balance ?? 0), 0)
                    return (
                      <li key={c.id}>
                        <Link to={`/finance/contracts/${c.id}`}>
                          {c.currency ?? ''} {outstanding} outstanding
                        </Link>
                      </li>
                    )
                  })}
                  {outstandingContracts.length > 5 ? <li className="text-muted">+{outstandingContracts.length - 5} more</li> : null}
                </ul>
              )}
              <Link className="linklike" to="/finance/contracts">Open finance</Link>
            </div>
          ) : null}
        </div>
      </section>

      {/* TODAY'S SCHEDULE — bounded client date filter (no server date filter) */}
      {canViewLessons ? (
        <section aria-label="Today's schedule">
          <h2 style={{ marginTop: 24 }}>Today's schedule</h2>
          {errors.lessons ? <ErrorState message={errors.lessons} /> : null}
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            {lessons === null ? (
              <LoadingState label="Loading…" />
            ) : lessonsToday.length === 0 ? (
              <EmptyState title="No scheduled lessons today" />
            ) : (
              <table className="table">
                <thead>
                  <tr><th>Time</th><th>Group</th><th>Lesson</th><th>Teacher</th><th></th></tr>
                </thead>
                <tbody>
                  {lessonsToday.map((l) => (
                    <tr key={l.id}>
                      <td>{l.start_time ? new Date(l.start_time).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—'}</td>
                      <td>{l.group_id ? `group ${l.group_id.slice(0, 8)}` : '—'}</td>
                      <td>Lesson {l.lesson_number ?? '—'}</td>
                      <td>{l.teacher_name || l.teacher_id || '—'}</td>
                      <td><Link to={`/lessons/${l.id}`}>Open</Link></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          {lessons && lessons.length >= LESSONS_TODAY_LIMIT ? (
            <p className="text-muted" style={{ fontSize: 'var(--text-xs)' }}>
              Showing the first {LESSONS_TODAY_LIMIT} scheduled lessons — refine to see more.
            </p>
          ) : null}
        </section>
      ) : null}

      {/* TODAY'S ACTIVITY */}
      <h2 style={{ marginTop: 24 }}>Today's activity</h2>
      <div className="attention-grid">
        {canViewAdmissions ? (
          <div className="card attention-card">
            <div className="card-title">Registrations today</div>
            {errors.admissions ? <ErrorState message={errors.admissions} /> : null}
            {admissions === null ? (
              <LoadingState label="Loading…" />
            ) : registrationsToday.length === 0 ? (
              <EmptyState title="No registrations found today" />
            ) : (
              <ul className="attention-list">
                {registrationsToday.slice(0, 5).map((a) => (
                  <li key={a.id}>
                    <Link to={`/admissions/${a.id}`}>
                      {a.first_name} {a.last_name} <StatusBadge status={a.status} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}

        {canViewPayments ? (
          <div className="card attention-card">
            <div className="card-title">Payments today</div>
            {errors.finance ? <ErrorState message={errors.finance} /> : null}
            {contracts === null ? (
              <LoadingState label="Loading…" />
            ) : paymentsToday.length === 0 ? (
              <EmptyState title="No payments recorded today" />
            ) : (
              <ul className="attention-list">
                {paymentsToday.slice(0, 5).map(({ payment, invoiceId }, i) => (
                  <li key={`${invoiceId}-${i}`}>
                    <Link to={`/finance/invoices/${invoiceId}`}>
                      {payment.method} · {payment.amount}{payment.paid_at ? ` · ${new Date(payment.paid_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : ''}
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}
      </div>

      {/* QUICK ACCESS — reuse existing topbar search + context */}
      <section aria-label="Quick access">
        <h2 style={{ marginTop: 24 }}>Quick access</h2>
        <div className="toolbar" style={{ gap: 8, flexWrap: 'wrap' }}>
          {canViewStudents ? <Link className="btn btn-secondary" to="/students">Find a student</Link> : null}
          <Link className="btn btn-secondary" to="/admissions">Registrations</Link>
          <Link className="btn btn-secondary" to="/finance/contracts">Finance</Link>
          <Link className="btn btn-secondary" to="/attendance">Attendance</Link>
          {canViewLessons ? <Link className="btn btn-secondary" to="/lessons">Lessons</Link> : null}
        </div>
      </section>
    </div>
  )
}