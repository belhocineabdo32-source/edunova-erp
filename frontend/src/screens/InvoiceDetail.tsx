import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type FinanceInvoice, type FinancePaymentPayload, type FinanceRefund, type FinanceRefundPayload, type ReceiptItem, type RefundReasonCode } from '../api/client'
import { DetailItem, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { fmtDA, invoiceStatusLabel, METHOD_LABEL, isInvoiceOverdue } from '../api/financeFormat'

// Invoice detail — payments + refunds operational center.
// PaymentCreate (extra=forbid): amount gt 0 (≤ balance; backend
// re-validates), method CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET,
// reference optional. RefundCreate (extra=forbid): amount gt 0,
// reason* (≤500), idempotency_key* (≤64), return_method?,
// external_reference? — recording only (EduNova never moves money).
// S7: an optional closed-set reason_code plus an optional payment anchor
// (the refundable ceiling is that payment minus its earlier refunds).

const PAYMENT_METHODS = ['CASH', 'CHEQUE', 'CARD', 'BANK_TRANSFER', 'ONLINE', 'WALLET']

const REFUND_REASON_CODES: RefundReasonCode[] = [
  'DUPLICATE',
  'WITHDRAWAL',
  'OVERPAYMENT',
  'ERROR',
  'GOODWILL',
  'OTHER',
]

// P2 — what an invoice is made of. The backend keeps one line per money
// component and their sum equals the invoice amount.
const LINE_TYPE_LABEL: Record<string, string> = {
  TUITION: 'Tuition',
  REGISTRATION: 'Registration',
  BOOKS: 'Books',
  MATERIALS: 'Materials',
  ACTIVITIES: 'Activities',
}

export default function InvoiceDetail() {
  const { invoiceId } = useParams<{ invoiceId: string }>()
  const { user } = useAuth()
  const canRecord = user?.permissions?.includes('finance.payment_record') ?? false
  const canRefund = user?.permissions?.includes('finance.refund_create') ?? false
  const canReceipt = user?.permissions?.includes('receipt.generate') ?? false
  const navigate = useNavigate()
  const [receiptBusy, setReceiptBusy] = useState(false)

  // ADR-045 T5 — generate an immutable receipt for a recorded payment.
  // Generation is idempotent per payment (deterministic key); Finance is
  // never mutated. Print remains a manual browser action on the receipt.
  const generateReceipt = async (paymentId: string) => {
    setReceiptBusy(true)
    const r = await api.post<ReceiptItem>('/api/v1/receipts/generate', {
      payment_id: paymentId,
      idempotency_key: `receipt:${paymentId}`,
    })
    setReceiptBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Receipt generation failed')
      return
    }
    navigate(`/receipts/${r.data.id}`)
  }
  const [invoice, setInvoice] = useState<FinanceInvoice | null>(null)
  const [refunds, setRefunds] = useState<FinanceRefund[]>([])
  const [payAmount, setPayAmount] = useState('')
  const [payMethod, setPayMethod] = useState('CASH')
  const [payReference, setPayReference] = useState('')
  const [refundAmount, setRefundAmount] = useState('')
  const [refundReason, setRefundReason] = useState('')
  const [refundCode, setRefundCode] = useState<RefundReasonCode | ''>('')
  const [refundPaymentId, setRefundPaymentId] = useState('')
  const [refundKey, setRefundKey] = useState('')
  const [refundMethod, setRefundMethod] = useState('')
  const [refundExt, setRefundExt] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const load = async () => {
    if (!invoiceId) return
    setError(null)
    const r = await api.getInvoice(invoiceId)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Invoice not found')
      return
    }
    setInvoice(r.data)
    const rf = await api.listInvoiceRefunds(invoiceId)
    if (rf.ok) setRefunds(rf.data ?? [])
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [invoiceId])

  const recordPayment = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null); setNotice(null)
    const amount = Number(payAmount)
    if (payAmount.trim() === '' || Number.isNaN(amount) || amount <= 0) {
      setError('Payment amount must be a positive number.')
      return
    }
    const payload: FinancePaymentPayload = {
      amount,
      method: payMethod as FinancePaymentPayload['method'],
      reference: payReference.trim() === '' ? null : payReference.trim(),
    }
    setBusy(true)
    const r = await api.recordPayment(invoiceId ?? '', payload)
    setBusy(false)
    if (!r.ok) { setError(r.error?.message ?? 'Payment failed'); return }
    setNotice('Payment recorded')
    setPayAmount(''); setPayReference('')
    await load()
  }

  const recordRefund = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null); setNotice(null)
    const amount = Number(refundAmount)
    if (refundAmount.trim() === '' || Number.isNaN(amount) || amount <= 0) {
      setError('Refund amount must be a positive number.')
      return
    }
    if (!refundReason.trim()) { setError('Refund reason is required.'); return }
    if (!refundKey.trim()) { setError('Idempotency key is required.'); return }
    const payload: FinanceRefundPayload = {
      invoice_id: invoiceId ?? '',
      amount,
      reason: refundReason.trim(),
      idempotency_key: refundKey.trim(),
      reason_code: refundCode === '' ? null : refundCode,
      payment_id: refundPaymentId === '' ? null : refundPaymentId,
      return_method: refundMethod.trim() === '' ? null : refundMethod.trim(),
      external_reference: refundExt.trim() === '' ? null : refundExt.trim(),
    }
    setBusy(true)
    const r = await api.createRefund(payload)
    setBusy(false)
    if (!r.ok) { setError(r.error?.message ?? 'Refund failed'); return }
    setNotice('Refund recorded')
    setRefundAmount(''); setRefundReason(''); setRefundCode(''); setRefundPaymentId('')
    setRefundKey(''); setRefundMethod(''); setRefundExt('')
    await load()
  }

  if (error) return <ErrorState message={error} />
  if (!invoice) return <LoadingState label="Loading invoice…" />

  return (
    <div>
      <Link to="/finance/invoices">← Invoices</Link>
      <h1 style={{ marginTop: 8 }}>Invoice {invoice.number}</h1>
      {notice ? <div className="alert alert-success">{notice}</div> : null}
      <div className="card">
        <div className="detail-grid">
          <DetailItem label="Status" value={<StatusBadge status={invoice.status} label={invoiceStatusLabel(invoice.status)} />} />
          <DetailItem label="Period" value={invoice.period_start ? `${invoice.period_start} → ${invoice.period_end}` : '—'} />
          <DetailItem label="Due date" value={invoice.due_date} />
          <DetailItem label="Overdue" value={isInvoiceOverdue(invoice) ? <span className="badge badge-danger">Overdue</span> : 'No'} />
          <DetailItem label="Amount" value={fmtDA(invoice.amount)} />
          <DetailItem label="Balance" value={fmtDA(invoice.balance)} />
          <DetailItem label="Contract" value={<Link to={`/finance/contracts/${invoice.contract_id}`}>View contract</Link>} />
        </div>
      </div>
      <h2 style={{ marginTop: 24 }}>Lines</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {!invoice.lines || invoice.lines.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No lines recorded.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Type</th><th>Description</th><th style={{ textAlign: 'right' }}>Amount</th></tr>
            </thead>
            <tbody>
              {invoice.lines.map((line) => (
                <tr key={line.id}>
                  <td>{LINE_TYPE_LABEL[line.line_type] ?? line.line_type}</td>
                  <td>{line.description ?? '—'}</td>
                  <td style={{ textAlign: 'right' }}>{fmtDA(line.amount)}</td>
                </tr>
              ))}
              <tr>
                <td colSpan={2} style={{ fontWeight: 600 }}>Total</td>
                <td style={{ textAlign: 'right', fontWeight: 600 }}>{fmtDA(invoice.amount)}</td>
              </tr>
            </tbody>
          </table>
        )}
      </div>
      <h2 style={{ marginTop: 24 }}>Payments</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {invoice.payments.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No payments recorded.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Amount</th><th>Method</th><th>Reference</th><th>Paid at</th><th></th></tr>
            </thead>
            <tbody>
              {invoice.payments.map((p) => (
                <tr key={p.id}>
                  <td>{fmtDA(p.amount)}</td>
                  <td>{METHOD_LABEL[p.method] ?? p.method}</td>
                  <td>{p.reference ?? '—'}</td>
                  <td>{p.paid_at ? new Date(p.paid_at).toLocaleString() : '—'}</td>
                  <td>{canReceipt ? (
                    <button className="linklike" disabled={receiptBusy} onClick={() => void generateReceipt(p.id)}>Receipt</button>
                  ) : null}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {canRecord && invoice.balance !== 0 ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Record payment</h3>
          <form onSubmit={recordPayment}>
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="pay_amount">Amount</label>
                <input id="pay_amount" className="input" style={{ width: '100%' }} type="number" min="0.01" step="0.01" value={payAmount} onChange={(e) => setPayAmount(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="pay_method">Method</label>
                <select id="pay_method" className="select" style={{ width: '100%' }} value={payMethod} onChange={(e) => setPayMethod(e.target.value)}>
                  {PAYMENT_METHODS.map((m) => (
                    <option key={m} value={m}>{METHOD_LABEL[m] ?? m}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="pay_reference">Reference</label>
                <input id="pay_reference" className="input" style={{ width: '100%' }} maxLength={100} value={payReference} onChange={(e) => setPayReference(e.target.value)} />
              </div>
            </div>
            <button className="btn btn-primary" style={{ marginTop: 8 }} disabled={busy}>Record payment</button>
          </form>
        </div>
      ) : null}
      <h2 style={{ marginTop: 24 }}>Refunds</h2>
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        {refunds.length === 0 ? (
          <p className="text-muted" style={{ padding: 16 }}>No refunds recorded.</p>
        ) : (
          <table className="table">
            <thead>
              <tr><th>Amount</th><th>Cause</th><th>Reason</th><th>Status</th><th>Created</th></tr>
            </thead>
            <tbody>
              {refunds.map((r) => (
                <tr key={r.id}>
                  <td>{fmtDA(r.amount)}</td>
                  <td>{r.reason_code ?? '—'}</td>
                  <td>{r.reason}</td>
                  <td><StatusBadge status={r.status} /></td>
                  <td>{r.created_at ? new Date(r.created_at).toLocaleString() : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {canRefund ? (
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Record refund</h3>
          <form onSubmit={recordRefund}>
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="refund_amount">Refund amount</label>
                <input id="refund_amount" className="input" style={{ width: '100%' }} type="number" min="0.01" step="0.01" value={refundAmount} onChange={(e) => setRefundAmount(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_reason">Reason (required)</label>
                <input id="refund_reason" className="input" style={{ width: '100%' }} maxLength={500} value={refundReason} onChange={(e) => setRefundReason(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_code">Cause (optional)</label>
                <select id="refund_code" className="select" style={{ width: '100%' }} value={refundCode} onChange={(e) => setRefundCode(e.target.value as RefundReasonCode | '')}>
                  <option value="">— Not specified —</option>
                  {REFUND_REASON_CODES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_payment">Payment (optional)</label>
                <select id="refund_payment" className="select" style={{ width: '100%' }} value={refundPaymentId} onChange={(e) => setRefundPaymentId(e.target.value)}>
                  <option value="">Any payment of this invoice</option>
                  {invoice.payments.map((p) => (
                    <option key={p.id} value={p.id}>
                      {fmtDA(p.amount)} · {METHOD_LABEL[p.method] ?? p.method}
                      {p.paid_at ? ` · ${new Date(p.paid_at).toLocaleDateString()}` : ''}
                    </option>
                  ))}
                </select>
                <p className="text-muted" style={{ marginTop: 4, fontSize: 13 }}>
                  Anchoring limits the refund to that payment minus its earlier refunds.
                </p>
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_key">Idempotency key (required)</label>
                <input id="refund_key" className="input" style={{ width: '100%' }} maxLength={64} value={refundKey} onChange={(e) => setRefundKey(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_method">Return method</label>
                <input id="refund_method" className="input" style={{ width: '100%' }} maxLength={20} value={refundMethod} onChange={(e) => setRefundMethod(e.target.value)} />
              </div>
              <div className="field">
                <label className="label" htmlFor="refund_ext">External reference</label>
                <input id="refund_ext" className="input" style={{ width: '100%' }} maxLength={100} value={refundExt} onChange={(e) => setRefundExt(e.target.value)} />
              </div>
            </div>
            <button className="btn btn-primary" style={{ marginTop: 8 }} disabled={busy}>Record refund</button>
          </form>
        </div>
      ) : null}
    </div>
  )
}
