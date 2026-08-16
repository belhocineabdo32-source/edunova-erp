import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type ReceiptItem } from '../api/client'
import { ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T5 — Receipt detail: immutable receipt (payment ref, integrity,
// lifecycle) + Download + MANUAL browser Print. Generate vs Print are
// distinct: generation creates the immutable document; print is a manual
// browser action that never mutates Finance.
export default function ReceiptDetail() {
  const { receiptId } = useParams<{ receiptId: string }>()
  const { user } = useAuth()
  const canDownload = user?.permissions?.includes('receipt.download') ?? false

  const [receipt, setReceipt] = useState<ReceiptItem | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const load = async () => {
      setError(null)
      const r = await api.get<ReceiptItem>(`/api/v1/receipts/${receiptId}`)
      if (!r.ok || !r.data) {
        setError(r.error?.message ?? 'Receipt not found')
        return
      }
      setReceipt(r.data)
    }
    void load()
  }, [receiptId])

  const download = async () => {
    if (!receiptId) return
    const r = await api.getBinary(`/api/v1/receipts/${receiptId}/download`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Download failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    const link = document.createElement('a')
    link.href = url
    link.download = `receipt-${receiptId.slice(0, 8)}.${receipt?.mime === 'application/pdf' ? 'pdf' : 'html'}`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (!receipt && !error) return <LoadingState label="Loading receipt…" />

  return (
    <div>
      <Link to="/receipts">← Receipts</Link>
      <h1 style={{ marginTop: 8 }}>Payment Receipt</h1>
      {error ? <ErrorState message={error} /> : null}
      {receipt ? (
        <div className="card">
          <div className="detail-grid">
            <div><span className="label">ID</span><div>{receipt.id}</div></div>
            <div><span className="label">Payment</span><div>{receipt.source_ref ?? '—'}</div></div>
            <div><span className="label">Lifecycle</span><div><StatusBadge status={receipt.lifecycle} /></div></div>
            <div><span className="label">MIME / Size</span><div>{receipt.mime} · {receipt.size} B</div></div>
            <div><span className="label">Generated</span><div>{receipt.generated_at ? new Date(receipt.generated_at).toLocaleString() : '—'}</div></div>
            <div style={{ gridColumn: '1 / -1' }}>
              <span className="label">SHA-256</span>
              <div><code style={{ fontSize: 11 }}>{receipt.sha256}</code></div>
            </div>
          </div>
          <div className="toolbar" style={{ marginTop: 16 }}>
            {canDownload ? (
              <button className="btn btn-primary" type="button" onClick={() => void download()}>Download</button>
            ) : null}
            {/* manual browser print — never an automatic printer command */}
            <button className="btn btn-secondary" type="button" onClick={() => window.print()}>Print</button>
          </div>
          <p className="text-muted" role="note" style={{ marginTop: 12 }}>
            This receipt is an immutable official document. Printing is a manual browser action and never modifies the payment.
          </p>
        </div>
      ) : null}
    </div>
  )
}
