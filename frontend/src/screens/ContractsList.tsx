import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type FinanceContract } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Finance section — Contracts list (certified surface).

export default function ContractsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('finance.contract_create') ?? false
  const [items, setItems] = useState<FinanceContract[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.listContracts()
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load contracts')
        return
      }
      setItems(r.data ?? [])
    }
    void load()
  }, [])

  return (
    <div>
      <div className="card-header"><h1>Contracts</h1></div>
      <div className="toolbar">
        <Link className="btn btn-secondary" to="/finance/invoices">Invoices</Link>
        {canCreate ? (
          <Link className="btn btn-primary" to="/finance/contracts/new">+ New Contract</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!items && !error ? <LoadingState label="Loading contracts…" /> : null}
      {items && items.length === 0 ? (
        <EmptyState title="No contracts" hint={canCreate ? 'Create a contract to begin.' : undefined} />
      ) : null}
      {items && items.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Enrollment</th><th>Currency</th><th>Base</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {items.map((c) => (
                <tr key={c.id}>
                  <td>{c.enrollment_id.slice(0, 8)}</td>
                  <td>{c.currency}</td>
                  <td>{c.base_amount}</td>
                  <td><StatusBadge status={c.status} /></td>
                  <td><Link to={`/finance/contracts/${c.id}`}>View</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  )
}
