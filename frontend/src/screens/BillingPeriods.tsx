import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type BillingPeriodResult } from '../api/client'
import { EmptyState, ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { fmtDA } from '../api/financeFormat'

// ADR-048 (GC-1 = B) — manual, idempotent monthly invoice issuance.
// Preview is a read-only dry_run; Issue writes the batch in one commit.
// Contracts without an explicit monthly amount are never billed here.

function currentPeriod(): string {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}

export default function BillingPeriods() {
  const { user } = useAuth()
  const canIssue = user?.permissions?.includes('finance.invoice_create') ?? false
  const [period, setPeriod] = useState(currentPeriod())
  const [result, setResult] = useState<BillingPeriodResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<'preview' | 'issue' | null>(null)

  if (!canIssue) {
    return <EmptyState title="No access" hint={permissionDenied('finance.invoice_create', { contact: true })} />
  }

  const run = async (dryRun: boolean, confirmed: boolean) => {
    setError(null)
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(period)) {
      setError('Period must be a calendar month, written as YYYY-MM.')
      return
    }
    if (!dryRun && !confirmed) return
    setBusy(dryRun ? 'preview' : 'issue')
    const r = await api.issueBillingPeriod(period, dryRun)
    setBusy(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Billing period request failed')
      return
    }
    setResult(r.data)
  }

  const issue = () => {
    if (!window.confirm(`Issue the ${period} invoices? Already-issued contracts are skipped.`)) return
    void run(false, true)
  }

  const invoices = result
    ? (result.dry_run ? result.preview : result.invoices).map((inv) => ({
        contract_id: inv.contract_id,
        number: inv.number,
        amount: inv.amount,
        due_date: inv.due_date,
        period_start: inv.period_start,
        period_end: inv.period_end,
      }))
    : []
  const isPreview = result?.dry_run ?? false

  return (
    <div>
      <Link to="/finance/contracts">← Contracts</Link>
      <div className="card-header" style={{ marginTop: 8 }}><h1>Billing periods</h1></div>
      <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
        Monthly contracts only. Preview is read-only; issuing is idempotent — a contract
        already billed for the period is skipped, and an inactive enrollment is skipped.
      </p>

      {error ? <ErrorState message={error} /> : null}

      <div className="card">
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="period">Period</label>
            <input
              id="period"
              className="input"
              style={{ width: '100%' }}
              type="month"
              value={period}
              onChange={(e) => { setPeriod(e.target.value); setResult(null); setError(null) }}
            />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
          <button className="btn btn-secondary" disabled={busy !== null} onClick={() => void run(true, false)}>
            {busy === 'preview' ? 'Previewing…' : 'Preview'}
          </button>
          <button className="btn btn-primary" disabled={busy !== null} onClick={issue}>
            {busy === 'issue' ? 'Issuing…' : 'Issue invoices'}
          </button>
        </div>
      </div>

      {result ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3 style={{ marginTop: 0 }}>
            {isPreview ? 'Preview' : 'Issued'} — {result.period}
          </h3>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
            Period {result.period_start} → {result.period_end} · issued {result.issued} ·
            already issued {result.skipped_existing} · inactive {result.skipped_not_active}
          </p>
          {invoices.length === 0 ? (
            <p className="text-muted">No invoices for this period.</p>
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table className="table">
                <thead>
                  <tr><th>Contract</th><th>Number</th><th>Amount</th><th>Due</th><th>Period</th></tr>
                </thead>
                <tbody>
                  {invoices.map((inv) => (
                    <tr key={`${inv.contract_id}-${inv.number}`}>
                      <td>{inv.contract_id}</td>
                      <td>{inv.number}</td>
                      <td>{fmtDA(inv.amount)}</td>
                      <td>{inv.due_date}</td>
                      <td>{inv.period_start} → {inv.period_end}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {!isPreview && result.invoices.length > 0 ? (
            <div className="toolbar" style={{ padding: 0 }}>
              <Link className="btn btn-secondary" to="/finance/invoices">Open invoices</Link>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
