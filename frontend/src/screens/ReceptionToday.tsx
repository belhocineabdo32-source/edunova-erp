// EduNova Operational UX (UX-03) — Reception Workspace (Reception Today).
//
// An OPERATIONAL COCKPIT — not an analytics dashboard, not a notification
// engine, not a task engine. Everything shown is STATE-DERIVED operational
// context from EXISTING certified endpoints:
//
//   - GET /admission-requests/follow-ups?due_on=<local date>
//                                     -> the parents to call today (ACT-19;
//                                     one indexed server query, NOT a
//                                     client-side filter over every request)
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

const NEEDS_ENROLLMENT_STATUSES = ['PENDING', 'WAITING_PLACEMENT', 'WAITING_PAYMENT'] as const
const LESSONS_TODAY_LIMIT = 100

const todayDateKey = new Date().toDateString()
const isToday = (iso?: string | null): boolean => (iso ? new Date(iso).toDateString() === todayDateKey : false)

// ACT-19: the business day this cockpit means by "today". Built from LOCAL
// date parts, never from toISOString() — that is UTC, and near midnight it
// would ask the server for the wrong day. The server refuses to guess: "today"
// is a business-day judgment and no school timezone is ratified, so the caller
// states the day it means (ADR-033 §19.5).
const localDueOn = (d: Date = new Date()): string =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`

export default function ReceptionToday() {
  const { user } = useAuth()

  const canViewStudents = user?.permissions?.includes('students.view') ?? false
  const canViewAdmissions = user?.permissions?.includes('admission.view') ?? false
  const canViewEnrollments = user?.permissions?.includes('enrollments.view') ?? false
  const canViewContracts = user?.permissions?.includes('finance.contract_view') ?? false
  const canViewInvoices = user?.permissions?.includes('finance.invoice_view') ?? false
  const canViewPayments = user?.permissions?.includes('finance.payment_view') ?? false
  const canViewLessons = user?.permissions?.includes('teaching.view') ?? false
  const canCreateAdmission = user?.permissions?.includes('admission.create') ?? false

  const [followUps, setFollowUps] = useState<AdmissionRequest[] | null>(null)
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
          // ACT-19: ask the server which parents to call today. The old code
          // fetched every admission request and filtered it here — a
          // per-request aggregate on the cockpit, the defect ACT-09/ACT-10
          // exist to remove.
          const r = await api.get<AdmissionRequest[]>(
            '/api/v1/admission-requests/follow-ups',
            { due_on: localDueOn() },
          )
          if (r.ok) {
            setFollowUps(r.data ?? [])
          } else {
            setErrors((e) => ({ ...e, admissions: r.error?.message ?? 'Could not load follow-ups' }))
          }
        } catch {
          setErrors((e) => ({ ...e, admissions: 'Could not load follow-ups' }))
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
  // ACT-19: the follow-up list arrives already scoped to today's business day
  // by the server, so there is nothing to filter here. A request with no open
  // follow-up is absent rather than defaulted in.
  const pendingEnrollments = (enrollments ?? []).filter((en) =>
    NEEDS_ENROLLMENT_STATUSES.includes((en.status ?? '') as (typeof NEEDS_ENROLLMENT_STATUSES)[number]),
  )
  const outstandingContracts = (contracts ?? []).filter((c) =>
    (c.invoices ?? []).some((inv) => Number(inv.balance) > 0),
  )
  const lessonsToday = (lessons ?? []).filter((l) => isToday(l.date)).sort((a, b) =>
    String(a.start_time ?? '').localeCompare(String(b.start_time ?? '')))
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
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 12, flexWrap: 'wrap' }}>
        <div>
          <h1 style={{ margin: 0 }}>Reception</h1>
          <p className="text-muted" style={{ margin: '4px 0 0', fontSize: 'var(--text-sm)' }}>
            Today · {dateLabel}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          {canCreateAdmission ? <Link className="btn btn-primary" to="/admissions/new">＋ New Registration</Link> : null}
          <Link className="btn btn-secondary" to="/students">Find Student</Link>
        </div>
      </header>

      {/* Primary actions — HOT bar (D2, no database concepts exposed) */}
      <section aria-label="Quick actions" style={{ marginTop: 16 }}>
        <div className="card" style={{ padding: 12, display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
          {canCreateAdmission ? <Link className="btn btn-primary" to="/admissions/new">New Registration</Link> : null}
          <Link className="btn btn-secondary" to="/students">Find Student</Link>
          {canViewLessons ? <Link className="btn btn-secondary" to="/schedule">Today&apos;s Classes</Link> : null}
          {(canViewContracts || canViewPayments) ? <Link className="btn btn-secondary" to="/finance/accounts">Payments</Link> : null}
          <Link className="btn btn-secondary" to="/attendance/workspace">Attendance</Link>
          {!canViewLessons && !canViewContracts && !canViewPayments && !canCreateAdmission ? <span className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>No quick actions available for your permissions.</span> : null}
        </div>
      </section>

      {/* NEEDS ATTENTION — state-derived operational tasks */}
      <section aria-label="Needs attention">
        <h2 style={{ marginTop: 24 }}>Needs attention</h2>
        <div className="attention-grid">
          {canViewAdmissions ? (
            <div className="card attention-card">
              {/* ACT-19: the panel now answers the question it claims to
                  answer — these are the parents whose follow-up falls on
                  today's business day, not every request that happens to be
                  NEW. */}
              <div className="card-title">Follow-ups today</div>
              {errors.admissions ? <ErrorState message={errors.admissions} /> : null}
              {followUps === null ? (
                <LoadingState label="Loading…" />
              ) : followUps.length === 0 ? (
                <EmptyState title="No follow-ups today" />
              ) : (
                <ul className="attention-list">
                  {followUps.slice(0, 5).map((a) => (
                    <li key={a.id}>
                      <Link to={`/admissions/${a.id}`}>
                        {a.first_name} {a.last_name} <StatusBadge status={a.status} />
                      </Link>
                    </li>
                  ))}
                  {followUps.length > 5 ? <li className="text-muted">+{followUps.length - 5} more</li> : null}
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

      {/* TODAY'S ACTIVITY
          ACT-19 removed the "Registrations today" card: it filtered every
          admission request by a client-side ``created_at`` of today, which is
          the stand-in plan ACT-19 field 8 names for replacement. New
          registrations live on /admissions, which is one click away above. */}
      <h2 style={{ marginTop: 24 }}>Today's activity</h2>
      <div className="attention-grid">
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

      {/* QUICK ACCESS — dense, uses existing routes; no duplicate screens */}
      <section aria-label="Quick access" style={{ marginTop: 16 }}>
        <p className="text-muted" style={{ fontSize: 'var(--text-xs)' }}>
          Every action above uses an existing route: New Registration → <code>/admissions/new</code> · Find Student → <code>/students</code> · Today&apos;s Classes → <code>/schedule</code> · Payments → <code>/finance/accounts</code> · Attendance → <code>/attendance/workspace</code>. No new screens introduced.
        </p>
      </section>
    </div>
  )
}