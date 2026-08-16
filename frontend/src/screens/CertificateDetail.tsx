import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, type CertificateItem } from '../api/client'
import { ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// ADR-045 T4 — Certificate detail: lifecycle (DRAFT → ISSUED → REVOKED),
// reissue chain, immutable historical document + Download. Issue / Revoke /
// Reissue are distinct manual actions — a certificate is NEVER mutated in
// place: reissue creates a NEW identity and preserves the original.
export default function CertificateDetail() {
  const { certificateId } = useParams<{ certificateId: string }>()
  const { user } = useAuth()
  const canIssue = user?.permissions?.includes('certificate.issue') ?? false
  const canRevoke = user?.permissions?.includes('certificate.revoke') ?? false
  const canReissue = user?.permissions?.includes('certificate.reissue') ?? false
  const canDownload = user?.permissions?.includes('certificate.download') ?? false

  const [certificate, setCertificate] = useState<CertificateItem | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState<string | null>(null)

  const load = async () => {
    setError(null)
    const r = await api.get<CertificateItem>(`/api/v1/certificates/${certificateId}`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Certificate not found')
      return
    }
    setCertificate(r.data)
  }

  useEffect(() => {
    void load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [certificateId])

  const act = async (action: string, path: string) => {
    setBusy(action)
    setError(null)
    const r = await api.post<CertificateItem>(path, {})
    setBusy(null)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? `${action} failed`)
      return
    }
    setCertificate(r.data)
  }

  const download = async () => {
    if (!certificateId) return
    setError(null)
    const r = await api.getBinary(`/api/v1/certificates/${certificateId}/download`)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Download failed')
      return
    }
    const url = URL.createObjectURL(r.data)
    const link = document.createElement('a')
    link.href = url
    link.download = `certificate-${certificateId.slice(0, 8)}.${certificate?.mime === 'application/pdf' ? 'pdf' : 'html'}`
    link.click()
    URL.revokeObjectURL(url)
  }

  if (!certificate && !error) return <LoadingState label="Loading certificate…" />
  if (error && !certificate) return <ErrorState message={error} />

  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <div>
          <Link to="/certificates" className="text-sm text-blue-700">
            ← Certificates
          </Link>
          <h1 className="text-xl font-semibold">
            Certificate {certificate?.certificate_number ?? certificate?.id.slice(0, 8)}
          </h1>
        </div>
        <div className="flex gap-2">
          {canDownload && (
            <button className="btn btn-primary" onClick={download} disabled={certificate?.lifecycle === 'DRAFT'}>
              Download
            </button>
          )}
          {canIssue && certificate?.lifecycle === 'DRAFT' && (
            <button className="btn" onClick={() => void act('Issue', `/api/v1/certificates/${certificateId}/issue`)} disabled={busy !== null}>
              {busy === 'Issue' ? '…' : 'Issue certificate'}
            </button>
          )}
          {canRevoke && certificate?.lifecycle === 'ISSUED' && (
            <button
              className="btn btn-danger"
              onClick={() => void act('Revoke', `/api/v1/certificates/${certificateId}/revoke`)}
              disabled={busy !== null}
            >
              {busy === 'Revoke' ? '…' : 'Revoke'}
            </button>
          )}
          {canReissue && (certificate?.lifecycle === 'ISSUED' || certificate?.lifecycle === 'REVOKED') && (
            <button
              className="btn"
              onClick={() => void act('Reissue', `/api/v1/certificates/${certificateId}/reissue`)}
              disabled={busy !== null}
            >
              {busy === 'Reissue' ? '…' : 'Reissue'}
            </button>
          )}
        </div>
      </div>

      {error && <p className="mb-3 text-sm text-red-600">{error}</p>}

      <div className="grid gap-4 md:grid-cols-2">
        <section className="card">
          <h2 className="text-sm font-semibold text-slate-500">Certificate</h2>
          <dl className="mt-2 space-y-1 text-sm">
            <div className="flex justify-between"><dt className="text-slate-500">Lifecycle</dt><dd><StatusBadge status={certificate?.lifecycle.toLowerCase() ?? ''} /></dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Achievement context</dt><dd>{certificate?.achievement_context_type}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Context reference</dt><dd>{certificate?.context_ref}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Student</dt><dd>{certificate?.student_id ?? '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Number</dt><dd>{certificate?.certificate_number ?? '— (numbering disabled)'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Issued</dt><dd>{certificate?.issued_at ? new Date(certificate.issued_at).toLocaleString() : '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Revoked</dt><dd>{certificate?.revoked_at ? new Date(certificate.revoked_at).toLocaleString() : '—'}</dd></div>
          </dl>
        </section>
        <section className="card">
          <h2 className="text-sm font-semibold text-slate-500">Historical document & reissue chain</h2>
          <dl className="mt-2 space-y-1 text-sm">
            <div className="flex justify-between"><dt className="text-slate-500">Official document</dt><dd>{certificate?.official_document_id ? certificate.official_document_id.slice(0, 8) : '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Snapshot</dt><dd>{certificate?.snapshot_id ? certificate.snapshot_id.slice(0, 8) : '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Reissued from</dt><dd>{certificate?.reissued_from_id ? <Link className="text-blue-700" to={`/certificates/${certificate.reissued_from_id}`}>{certificate.reissued_from_id.slice(0, 8)}…</Link> : '—'}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Reissued to</dt><dd>{certificate?.reissued_to_id ? <Link className="text-blue-700" to={`/certificates/${certificate.reissued_to_id}`}>{certificate.reissued_to_id.slice(0, 8)}…</Link> : '—'}</dd></div>
          </dl>
          <p className="mt-3 text-xs text-slate-500">
            Revoking never deletes the certificate; its snapshot, artifact, numbering and audit
            history remain preserved. Reissue creates a NEW certificate identity (original preserved).
          </p>
        </section>
      </div>
    </div>
  )
}
