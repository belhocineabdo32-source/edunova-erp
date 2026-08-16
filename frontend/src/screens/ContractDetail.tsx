import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type FinanceContract } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// Contract detail — certified surface. ACTIVE → CANCELLED is the only
// ratified transition (cancel guarded: no invoice may carry payments).

export default function ContractDetail() {
  const { contractId } = useParams<{ contractId: string }>()
  const { user } = useAuth()
  const canCancel = user?.permissions?.includes('finance.contract_cancel') ?? false
  const [contract, setContract] = useState<FinanceContract | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!contractId) return
    setError(null)
    const r = await api.getContract(contractId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Contract not found')
      return
    }
    setContract(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [contractId])

  const cancel = async () => {
    if (!contractId) return
    if (!window.confirm('Cancel this contract? This voids the contract permanently.')) return
    setBusy(true); setError(null); setNotice(null)
    const r = await api.cancelContract(contractId)
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Cancellation failed')
      return
    }
    setNotice('Contract cancelled')
    await load()
  }

  if (error) return <ErrorState message={error} />
  if (!contract) return <LoadingState label="Loading contract…" />

  return (
    <div>
      <Link to="/finance/contracts">← Contracts</Link>
      <h1 style={{ marginTop: 8 }}>Contract</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={contract.status} />} />
          <DetailItem label="Enrollment" value={contract.enrollment_id} />
          <DetailItem label="Currency" value={contract.currency} />
          <DetailItem label="Base amount" value={String(contract.base_amount)} />
          <DetailItem label="Discount" value={String(contract.discount_amount)} />
          <DetailItem label="Registration fee" value={String(contract.registration_fee)} />
        </div>
        {canCancel && contract.status === 'ACTIVE' ? (
          <div className="toolbar" style={{ marginTop: 12, padding: 0 }}>
            <button className="btn btn-secondary" disabled={busy} onClick={cancel}>Cancel contract</button>
          </div>
        ) : null}
      </div>
      <h2 style={{ marginTop: 24 }}>Invoices</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {contract.invoices.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No invoices.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Number</th><th>Due</th><th>Amount</th><th>Balance</th><th>Status</th><th></th></tr>
            </thead>
            <tbody>
              {contract.invoices.map((inv) => (
                <tr key={inv.id}>
                  <td>{inv.number}</td>
                  <td>{inv.due_date}</td>
                  <td>{inv.amount}</td>
                  <td>{inv.balance}</td>
                  <td><StatusBadge status={inv.status} /></td>
                  <td><Link to={`/finance/invoices/${inv.id}`}>View invoice</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
