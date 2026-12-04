import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type FinanceInvoice } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { fmtDA, invoiceStatusLabel, isInvoiceOverdue } from '../api/financeFormat'

// Invoices list (certified surface; finance.invoice_view).

export default function InvoicesList() {
  const { user } = useAuth()
  const canView = user?.permissions?.includes('finance.invoice_view') ?? false
  const [items, setItems] = useState<FinanceInvoice[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const r = await api.listInvoices()
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load invoices')
        return
      }
      setItems(r.data ?? [])
    }
    void load()
  }, [canView])

  if (!canView) return <EmptyState title="No access" hint={permissionDenied('finance.invoice_view', { contact: true })} />

  return (
    <div>
      <div className="card-header"><h1>Invoices</h1></div>
      <div className="toolbar">
        <Link className="btn btn-secondary" to="/finance/contracts">Contracts</Link>
        <Link className="btn btn-secondary" to="/finance/billing-periods">Billing periods</Link>
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading invoices…" /> : null}
      {items && items.length === 0 ? <EmptyState title="No invoices" /> : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Number</th><th>Period</th><th>Due</th><th>Amount</th><th>Balance</th><th>Status</th><th>Overdue</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.number}</td>
                  <td>{inv.period_start ? `${inv.period_start} → ${inv.period_end}` : '—'}</td>
                  <td>{inv.due_date}</td>
                  <td>{fmtDA(inv.amount)}</td>
                  <td>{fmtDA(inv.balance)}</td>
                  <td><StatusBadge status={inv.status} label={invoiceStatusLabel(inv.status)} /></td>
                  <td>{isInvoiceOverdue(inv) ? <span className="badge badge-danger">Overdue</span> : '—'}</td>
                  <td><Link to={`/finance/invoices/${inv.id}`}>View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
