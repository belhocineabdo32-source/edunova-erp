import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type StudentAccount } from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied } from '../../auth/permissionMessages'
import { fmtDA, contractStatusLabel, financeStatusFrom, financeStatusLabel } from '../../api/financeFormat'
import type { Student360TabProps } from './tabs'

// ACT-14 — Student 360 Finance panel (S360-3, DECIDED and until now not built).
//
// It replaces the per-enrollment contract link column that used to sit in the
// enrollments table and fire one request per row. The money comes from the
// ACT-11 server-side aggregate in a single request; this panel selects the rows
// belonging to THIS student's enrollments and formats them. That selection is
// identity matching, not arithmetic: no figure on this screen is computed here.
//
// What this panel must never grow, and why:
//
//   * No outstanding, ageing, overdue, delinquency, reminder or pro-rated
//     figure. Every one is blocked by GD-1 (GOV-04) and named individually in
//     Product Truth §27 Tier 1. A student page is the most tempting place in the
//     product to put an "overdue since" line, which is precisely why the
//     aggregate it reads does not select ``due_date`` at all.
//   * No total across the student's contracts. The obligation belongs to the
//     enrollment (F-2), so each contract is its own account and the rows below
//     are never summed into one number. A per-student total is one short step
//     from a per-family total, which OD-8 forbids.
//   * No payer column (E-14) and no line-item breakdown (BR-FIN-007,
//     NOT_DECIDED).
//
// The Paid/Partially paid/Unpaid label is a display derivation over the two
// figures the aggregate returns — the backend owns no such field, and ACT-11
// deliberately kept it that way.

export default function FinanceTab({ enrollments }: Student360TabProps) {
  const { user } = useAuth()
  const canViewContract = user?.permissions?.includes('finance.contract_view') ?? false
  // F5 — this panel used to assert that confirming a registration creates a
  // contract. ACT-29 says the opposite: enrollment creates no contract, no
  // invoice and no payment, and an operator makes the contract explicitly. The
  // claim below is the one that gate already exists for, and the destination is
  // the form that already reads `?enrollment_id=`. No read is added to decide
  // it: the rows this panel already holds say which enrollments are uncovered.
  const canCreateContract = user?.permissions?.includes('finance.contract_create') ?? false

  const [accounts, setAccounts] = useState<StudentAccount[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!canViewContract) return
    let cancelled = false
    const load = async () => {
      const r = await api.listStudentAccounts()
      if (cancelled) return
      if (!r.ok) {
        setError(r.error?.message ?? 'Could not load finance for this student')
        setAccounts([])
        return
      }
      setAccounts(r.data ?? [])
    }
    void load()
    return () => { cancelled = true }
  }, [canViewContract])

  const enrollmentIds = useMemo(
    () => new Set(enrollments.map((en) => en.id)),
    [enrollments],
  )

  // One row per contract, in the enrollment order the workspace already shows,
  // so the Finance tab reads in the same order as the Enrollments tab.
  const rows = useMemo(() => {
    if (!accounts) return null
    const mine = accounts.filter((a) => enrollmentIds.has(a.enrollment_id))
    const order = new Map(enrollments.map((en, i) => [en.id, i]))
    return mine
      .slice()
      .sort((a, b) => (order.get(a.enrollment_id) ?? 0) - (order.get(b.enrollment_id) ?? 0))
  }, [accounts, enrollmentIds, enrollments])

  if (!canViewContract) {
    return (
      <EmptyState
        title="Finance is not available"
        hint={permissionDenied('finance.contract_view', { contact: true })}
      />
    )
  }

  if (rows === null) return <LoadingState label="Loading finance…" />

  const levelFor = (enrollmentId: string): string => {
    const enr = enrollments.find((en) => en.id === enrollmentId)
    if (!enr) return '— enrollment unavailable'
    return [enr.level_code, enr.level_name].filter(Boolean).join(' · ') || '— level not set'
  }

  // F5 — the enrollments on this student that no contract row covers. Derived
  // from the aggregate already in hand, so deciding it costs no request and
  // asserts nothing the server did not say. An enrollment absent from the
  // aggregate has no contract; that is a fact about the rows, not a guess.
  const covered = new Set(rows.map((acct) => acct.enrollment_id))
  const uncovered = enrollments.filter((en) => !covered.has(en.id))

  // FRONTEND V2 §8/§24 PHASE 4 — the same seven columns, on the shared table.
  // Every cell reads a field the aggregate returned or formats it; none of them
  // computes a new figure. The table is deliberately given no ``footer``: a
  // footer row is exactly where a per-student total would arrive, and the
  // obligation belongs to the enrollment (F-2), never to the student (OD-8).
  const columns: Column<StudentAccount>[] = [
    { key: 'level', header: 'Level', cell: (acct) => levelFor(acct.enrollment_id) },
    {
      key: 'contract',
      header: 'Contract',
      cell: (acct) => contractStatusLabel(acct.contract_status),
    },
    {
      key: 'payment',
      header: 'Payment',
      cell: (acct) => {
        const payStatus = financeStatusFrom(Number(acct.paid_amount), Number(acct.remaining_amount))
        return <StatusBadge status={payStatus} label={financeStatusLabel(payStatus)} />
      },
    },
    {
      key: 'total',
      header: 'Course price',
      align: 'end',
      className: 'col-nowrap',
      cell: (acct) => fmtDA(acct.total_amount),
    },
    {
      key: 'paid',
      header: 'Paid',
      align: 'end',
      className: 'col-nowrap',
      cell: (acct) => fmtDA(Number(acct.paid_amount)),
    },
    {
      key: 'remaining',
      header: 'Remaining',
      align: 'end',
      className: 'col-nowrap',
      cell: (acct) => fmtDA(Number(acct.remaining_amount)),
    },
    {
      key: 'open',
      header: 'Open',
      align: 'end',
      className: 'col-nowrap',
      cell: (acct) => (
        <>
          <Link to={`/finance/contracts/${acct.contract_id}`}>Contract</Link>
          {acct.invoice_id ? (
            <>
              {' · '}
              <Link to={`/finance/invoices/${acct.invoice_id}`}>Invoice</Link>
            </>
          ) : (
            <span className="text-muted"> · No invoice</span>
          )}
        </>
      ),
    },
  ]

  return (
    <div>
      {error ? <ErrorState message={error} /> : null}
      <p className="text-sm text-muted">
        One account per contract — each enrollment carries its own obligation and
        they are never combined.
      </p>
      <div className="card card-flush">
        <DataTable
          rows={rows}
          rowKey={(acct) => acct.contract_id}
          columns={columns}
          caption="One account per contract, in enrollment order"
          emptyTitle="No contract for this student"
          emptyHint={
            // F5 — was "A contract is created for an enrollment when the
            // registration is confirmed", which stated an automation ACT-29
            // forbids. This says what actually happens and nothing more: no
            // figure, no date-derived claim, no rule the product does not have.
            'Confirming a registration does not create a contract. A contract is'
            + ' created explicitly for an enrollment, and its first invoice is'
            + ' issued with it.'
          }
        />
      </div>
      {uncovered.length > 0 ? (
        <div className="card" style={{ marginTop: 12 }}>
          <p className="text-sm text-muted" style={{ marginTop: 0 }}>
            {uncovered.length === 1
              ? 'This enrollment has no contract yet.'
              : 'These enrollments have no contract yet.'}
          </p>
          {canCreateContract ? (
            <div className="cell-actions">
              {uncovered.map((en) => (
                <Link
                  key={en.id}
                  className="btn btn-secondary btn-sm"
                  data-testid={`finance-handoff-${en.id}`}
                  to={`/finance/contracts/new?enrollment_id=${en.id}`}
                >
                  Create contract — {levelFor(en.id)}
                </Link>
              ))}
            </div>
          ) : (
            // The existing convention for an action this operator cannot take:
            // REPAIR-03's sentence, and never a link that would be refused.
            <p className="text-sm text-muted">{permissionDenied('finance.contract_create')}</p>
          )}
        </div>
      ) : null}
    </div>
  )
}
