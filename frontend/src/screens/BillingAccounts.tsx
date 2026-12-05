import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  api,
  type AllocationProposal,
  type BillingAccount,
  type FinancePaymentPayload,
  type PaymentAllocation,
  type Student,
} from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import { fetchAllPages } from '../api/pagination'
import { studentDisplayName } from '../api/studentSearch'
import { fmtDA, METHOD_LABEL } from '../api/financeFormat'

// ADR-049 / ADR-050 (S2 + S3) — Billing Accounts.
// An account collects money for a set of students; it stores no balance —
// `derived_credit` is computed. Money entering the account moves NO invoice
// balance (I-2): allocation is a separate, confirmed act. The proposal is
// read-only (FIFO by due date); confirming it writes one audited allocation
// per line, and a reversal is a NEW audited row — nothing is edited.

const PAYMENT_METHODS = ['CASH', 'CHEQUE', 'CARD', 'BANK_TRANSFER', 'ONLINE', 'WALLET']

export default function BillingAccounts() {
  const { user } = useAuth()
  const has = (code: string) => user?.permissions?.includes(code) ?? false
  const canView = has('finance.billing_account_view')
  const canManage = has('finance.billing_account_create')
  const canClose = has('finance.billing_account_close')
  const canRecord = has('finance.payment_record')
  const canViewAlloc = has('finance.allocation_view')
  const canAllocate = has('finance.payment_allocate')
  const canViewStudents = has('students.view')

  const [accounts, setAccounts] = useState<BillingAccount[] | null>(null)
  const [students, setStudents] = useState<Student[]>([])
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detail, setDetail] = useState<BillingAccount | null>(null)
  const [allocations, setAllocations] = useState<PaymentAllocation[]>([])
  const [proposal, setProposal] = useState<AllocationProposal | null>(null)
  const [detailBusy, setDetailBusy] = useState(false)

  const [newLabel, setNewLabel] = useState('')
  const [newCurrency, setNewCurrency] = useState('DZD')
  const [newMembers, setNewMembers] = useState<Set<string>>(new Set())
  const [createBusy, setCreateBusy] = useState(false)

  const [memberToAdd, setMemberToAdd] = useState('')
  const [payAmount, setPayAmount] = useState('')
  const [payMethod, setPayMethod] = useState('CASH')
  const [payReference, setPayReference] = useState('')
  const [allocReason, setAllocReason] = useState('')

  const studentById = useMemo(() => new Map(students.map((s) => [s.id, s])), [students])

  const studentLabel = (id: string) => {
    const s = studentById.get(id)
    return s ? studentDisplayName(s) : 'Student'
  }

  const loadAccounts = async () => {
    const r = await api.listBillingAccounts()
    if (r.ok && Array.isArray(r.data)) setAccounts(r.data)
    else setAccounts([])
  }

  useEffect(() => {
    if (!canView) return
    const load = async () => {
      setError(null)
      const [st] = await Promise.all([
        canViewStudents
          ? fetchAllPages<Student>('/api/v1/students')
          : api.noop<Student[]>(),
      ])
      if (st.ok && Array.isArray(st.data)) setStudents(st.data)
      await loadAccounts()
    }
    void load()
  }, [canView, canViewStudents])

  const loadDetail = async (accountId: string) => {
    setDetailBusy(true)
    setError(null)
    const d = await api.getBillingAccount(accountId)
    if (d.ok && d.data) setDetail(d.data)
    else setDetail(null)
    if (canViewAlloc) {
      const a = await api.listAccountAllocations(accountId)
      setAllocations(a.ok && Array.isArray(a.data) ? a.data : [])
      setProposal(null)
    }
    setDetailBusy(false)
  }

  useEffect(() => {
    if (!selectedId) {
      setDetail(null)
      setAllocations([])
      setProposal(null)
      return
    }
    void loadDetail(selectedId)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId, canViewAlloc])

  if (!canView) {
    return <EmptyState title="No access" hint={permissionDenied('finance.billing_account_view', { contact: true })} />
  }

  const createAccount = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setNotice(null)
    if (!newLabel.trim()) {
      setError('Account label is required.')
      return
    }
    setCreateBusy(true)
    const r = await api.createBillingAccount({
      label: newLabel.trim(),
      currency: newCurrency.trim() || 'DZD',
      members: [...newMembers],
    })
    setCreateBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Could not open the account.')
      return
    }
    setNotice(`Account ${r.data.label} opened`)
    setNewLabel('')
    setNewMembers(new Set())
    await loadAccounts()
    setSelectedId(r.data.id)
  }

  const addMember = async () => {
    if (!detail || !memberToAdd) return
    setError(null)
    setDetailBusy(true)
    const r = await api.addBillingAccountMember(detail.id, memberToAdd)
    setDetailBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Could not add the member.')
      return
    }
    setDetail(r.data)
    setMemberToAdd('')
    await loadAccounts()
  }

  const removeMember = async (studentId: string) => {
    if (!detail) return
    setError(null)
    setDetailBusy(true)
    const r = await api.removeBillingAccountMember(detail.id, studentId)
    if (!r.ok) {
      setDetailBusy(false)
      setError(r.error?.message ?? 'Could not remove the member.')
      return
    }
    const d = await api.getBillingAccount(detail.id)
    setDetailBusy(false)
    if (d.ok && d.data) setDetail(d.data)
    await loadAccounts()
  }

  const closeAccount = async () => {
    if (!detail) return
    if (!window.confirm('Closing the account is final. Continue?')) return
    setError(null)
    setDetailBusy(true)
    const r = await api.closeBillingAccount(detail.id)
    setDetailBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Could not close the account (credit must be zero).')
      return
    }
    setDetail(r.data)
    setNotice('Account closed')
    await loadAccounts()
  }

  const recordPayment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!detail) return
    setError(null)
    setNotice(null)
    const amount = Number(payAmount)
    if (payAmount.trim() === '' || Number.isNaN(amount) || amount <= 0) {
      setError('Payment amount must be positive.')
      return
    }
    const payload: FinancePaymentPayload = {
      amount,
      method: payMethod as FinancePaymentPayload['method'],
      reference: payReference.trim() === '' ? null : payReference.trim(),
    }
    setDetailBusy(true)
    const r = await api.recordAccountPayment(detail.id, payload)
    setDetailBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Payment failed.')
      return
    }
    setNotice('Payment recorded on the account. No invoice balance moved.')
    setPayAmount('')
    setPayReference('')
    await loadDetail(detail.id)
    await loadAccounts()
  }

  const fetchProposal = async () => {
    if (!detail) return
    setError(null)
    const r = await api.getAllocationProposal(detail.id)
    if (!r.ok || !r.data) {
      setProposal(null)
      setError(r.error?.message ?? 'Could not build the allocation proposal.')
      return
    }
    setProposal(r.data)
  }

  const allocateLine = async (invoiceId: string, amount: number) => {
    if (!detail) return
    if (!allocReason.trim()) {
      setError('Allocation reason is required.')
      return
    }
    setError(null)
    setDetailBusy(true)
    const r = await api.allocateAccountPayment(detail.id, {
      invoice_id: invoiceId,
      amount,
      reason: allocReason.trim(),
    })
    setDetailBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Allocation failed.')
      return
    }
    setNotice('Allocation recorded')
    await loadDetail(detail.id)
    await loadAccounts()
  }

  const reverse = async (allocation: PaymentAllocation) => {
    if (!detail) return
    const reason = window.prompt('Reason for reversing this allocation (required)')?.trim()
    if (!reason) return
    setError(null)
    setDetailBusy(true)
    const r = await api.reverseAllocation(allocation.id, reason)
    setDetailBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Reversal failed.')
      return
    }
    setNotice('Reversal recorded (the original allocation is unchanged)')
    await loadDetail(detail.id)
    await loadAccounts()
  }

  const accountStudents = (account: BillingAccount) =>
    (account.members ?? []).map((id) => ({ id, label: studentLabel(id) }))

  return (
    <div>
      <div className="card-header"><h1>Billing Accounts</h1></div>
      <p className="text-muted" style={{ fontSize: 'var(--text-sm)', marginBottom: 12 }}>
        Accounts that collect money for several students. Money in the account does not pay an
        invoice by itself — allocation is a separate, confirmed act.
      </p>

      {notice ? <div className="alert alert-success">{notice}</div> : null}
      {error ? <ErrorState message={error} /> : null}
      {!accounts && !error ? <LoadingState label="Loading billing accounts…" /> : null}

      {canManage ? (
        <div className="card" style={{ marginBottom: 16 }}>
          <h3>Open an account</h3>
          <form onSubmit={createAccount}>
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="account_label">Label</label>
                <input id="account_label" className="input" style={{ width: '100%' }} maxLength={200} value={newLabel} onChange={(e) => setNewLabel(e.target.value)} placeholder="e.g. Family of Ahmed" />
              </div>
              <div className="field">
                <label className="label" htmlFor="account_currency">Currency</label>
                <input id="account_currency" className="input" style={{ width: '100%' }} maxLength={10} value={newCurrency} onChange={(e) => setNewCurrency(e.target.value)} />
              </div>
              {canViewStudents ? (
                <div className="field">
                  <label className="label" htmlFor="account_members">Members (students)</label>
                  <select
                    id="account_members"
                    className="select"
                    style={{ width: '100%' }}
                    multiple
                    size={Math.min(6, Math.max(3, students.length))}
                    value={[...newMembers]}
                    onChange={(e) => setNewMembers(new Set(Array.from(e.target.selectedOptions, (o) => o.value)))}
                  >
                    {students.map((s) => (
                      <option key={s.id} value={s.id}>{studentDisplayName(s)}</option>
                    ))}
                  </select>
                </div>
              ) : null}
            </div>
            <div className="toolbar" style={{ marginTop: 12 }}>
              <button className="btn btn-primary" type="submit" disabled={createBusy}>
                {createBusy ? 'Opening…' : 'Open account'}
              </button>
            </div>
          </form>
        </div>
      ) : null}

      {accounts && accounts.length === 0 ? (
        <EmptyState title="No billing accounts" hint={canManage ? 'Open the first account above.' : undefined} />
      ) : null}

      {accounts && accounts.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Label</th>
                <th>Members</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Credit</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((account) => (
                <tr key={account.id}>
                  <td>{account.label}</td>
                  <td>{accountStudents(account).map((m) => m.label).join(', ') || '—'}</td>
                  <td><StatusBadge status={account.status} /></td>
                  <td style={{ textAlign: 'right' }}>{fmtDA(account.derived_credit)}</td>
                  <td>
                    <button className="linklike" onClick={() => setSelectedId(account.id)}>
                      Open
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}

      {selectedId && detail ? (
        <div className="card" style={{ marginTop: 16 }}>
          <div className="toolbar" style={{ padding: 0, justifyContent: 'space-between' }}>
            <h2 style={{ margin: 0 }}>{detail.label}</h2>
            <span className="text-muted">{detail.currency} · credit {fmtDA(detail.derived_credit)}</span>
          </div>

          <h3 style={{ marginTop: 16 }}>Members</h3>
          {accountStudents(detail).length === 0 ? (
            <p className="text-muted">No members yet.</p>
          ) : (
            <ul style={{ paddingLeft: 18 }}>
              {accountStudents(detail).map((m) => (
                <li key={m.id}>
                  {m.label}
                  {canManage && detail.status !== 'CLOSED' ? (
                    <button
                      className="linklike"
                      style={{ marginLeft: 8 }}
                      disabled={detailBusy}
                      onClick={() => void removeMember(m.id)}
                    >
                      Remove
                    </button>
                  ) : null}
                </li>
              ))}
            </ul>
          )}
          {canManage && canViewStudents && detail.status !== 'CLOSED' ? (
            <div className="toolbar" style={{ padding: 0 }}>
              <select className="select" aria-label="Student to add" value={memberToAdd} onChange={(e) => setMemberToAdd(e.target.value)}>
                <option value="">Add member…</option>
                {students
                  .filter((s) => !detail.members.includes(s.id))
                  .map((s) => (
                    <option key={s.id} value={s.id}>{studentDisplayName(s)}</option>
                  ))}
              </select>
              <button className="btn btn-secondary" disabled={!memberToAdd || detailBusy} onClick={() => void addMember()}>
                Add
              </button>
            </div>
          ) : null}

          {canRecord && detail.status !== 'CLOSED' ? (
            <>
              <h3 style={{ marginTop: 20 }}>Record a payment into the account</h3>
              <form onSubmit={recordPayment}>
                <div className="detail-grid">
                  <div className="field">
                    <label className="label" htmlFor="account_pay_amount">Amount</label>
                    <input id="account_pay_amount" className="input" style={{ width: '100%' }} type="number" min="0.01" step="0.01" value={payAmount} onChange={(e) => setPayAmount(e.target.value)} />
                  </div>
                  <div className="field">
                    <label className="label" htmlFor="account_pay_method">Method</label>
                    <select id="account_pay_method" className="select" style={{ width: '100%' }} value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                      {PAYMENT_METHODS.map((m) => (
                        <option key={m} value={m}>{METHOD_LABEL[m] ?? m}</option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label className="label" htmlFor="account_pay_ref">Reference</label>
                    <input id="account_pay_ref" className="input" style={{ width: '100%' }} maxLength={100} value={payReference} onChange={(e) => setPayReference(e.target.value)} />
                  </div>
                </div>
                <button className="btn btn-primary" style={{ marginTop: 8 }} disabled={detailBusy}>
                  Record account payment
                </button>
              </form>
            </>
          ) : null}

          {canViewAlloc ? (
            <>
              <h3 style={{ marginTop: 20 }}>Allocation</h3>
              <div className="toolbar" style={{ padding: 0 }}>
                <button className="btn btn-secondary" disabled={detailBusy} onClick={() => void fetchProposal()}>
                  Build FIFO proposal
                </button>
                <input
                  className="input"
                  style={{ flex: '1 1 240px' }}
                  placeholder="Reason for the allocation (required)"
                  aria-label="Allocation reason"
                  maxLength={300}
                  value={allocReason}
                  onChange={(e) => setAllocReason(e.target.value)}
                />
              </div>
              {proposal ? (
                proposal.lines.length === 0 ? (
                  <p className="text-muted" style={{ marginTop: 8 }}>Nothing to allocate — available credit {fmtDA(proposal.available_credit)}.</p>
                ) : (
                  <table className="table" style={{ marginTop: 8 }}>
                    <thead>
                      <tr><th>Invoice</th><th>Due</th><th style={{ textAlign: 'right' }}>Balance</th><th style={{ textAlign: 'right' }}>Proposed</th><th></th></tr>
                    </thead>
                    <tbody>
                      {proposal.lines.map((line) => (
                        <tr key={line.invoice_id}>
                          <td><Link to={`/finance/invoices/${line.invoice_id}`}>{line.number}</Link></td>
                          <td>{line.due_date}</td>
                          <td style={{ textAlign: 'right' }}>{fmtDA(line.balance)}</td>
                          <td style={{ textAlign: 'right' }}>{fmtDA(line.proposed_amount)}</td>
                          <td>
                            {canAllocate ? (
                              <button className="linklike" disabled={detailBusy} onClick={() => void allocateLine(line.invoice_id, Number(line.proposed_amount))}>
                                Allocate
                              </button>
                            ) : null}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )
              ) : null}

              <h4 style={{ marginTop: 16 }}>Recorded allocations</h4>
              {allocations.length === 0 ? (
                <p className="text-muted">No allocations recorded.</p>
              ) : (
                <table className="table">
                  <thead>
                    <tr><th>Invoice</th><th style={{ textAlign: 'right' }}>Amount</th><th>Reason</th><th>Recorded</th><th></th></tr>
                  </thead>
                  <tbody>
                    {allocations.map((a) => (
                      <tr key={a.id}>
                        <td><Link to={`/finance/invoices/${a.invoice_id}`}>Invoice</Link></td>
                        <td style={{ textAlign: 'right' }}>{fmtDA(a.amount)}</td>
                        <td>{a.reason}{a.reversal_of_id ? ' · reversal' : ''}</td>
                        <td>{a.created_at ? new Date(a.created_at).toLocaleString() : '—'}</td>
                        <td>
                          {canAllocate && !a.reversal_of_id ? (
                            <button className="linklike" disabled={detailBusy} onClick={() => void reverse(a)}>
                              Reverse
                            </button>
                          ) : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          ) : null}

          <div className="toolbar" style={{ marginTop: 16, padding: 0 }}>
            <button className="btn btn-secondary" onClick={() => setSelectedId(null)}>Close panel</button>
            {canClose && detail.status !== 'CLOSED' ? (
              <button className="btn btn-secondary" disabled={detailBusy} onClick={() => void closeAccount()}>
                Close account
              </button>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  )
}
