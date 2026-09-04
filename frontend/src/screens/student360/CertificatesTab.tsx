import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type CertificateItem } from '../../api/client'
import DataTable, { type Column } from '../../components/DataTable'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../../components/ui'
import { useAuth } from '../../auth/AuthContext'
import { permissionDenied } from '../../auth/permissionMessages'
import type { Student360TabProps } from './tabs'

// ACT-14 — Student 360 Certificates panel.
//
// GET /certificates carries no student filter, so the list is narrowed on this
// side by ``student_id``. That is an honest client filter over rows the
// principal is already permitted to read, not a derived figure — and it is
// disclosed here rather than presented as a server capability.

export default function CertificatesTab({ studentId }: Student360TabProps) {
  const { user } = useAuth()
  const canViewCertificates = user?.permissions?.includes('certificate.view') ?? false

  const [certificates, setCertificates] = useState<CertificateItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!canViewCertificates) return
    let cancelled = false
    const load = async () => {
      const r = await api.get<CertificateItem[]>('/api/v1/certificates')
      if (cancelled) return
      if (!r.ok) {
        setError(r.error?.message ?? 'Could not load certificates')
        setCertificates([])
        return
      }
      setCertificates((r.data ?? []).filter((c) => c.student_id === studentId))
    }
    void load()
    return () => { cancelled = true }
  }, [canViewCertificates, studentId])

  if (!canViewCertificates) {
    return (
      <EmptyState
        title="Certificates are not available"
        hint={permissionDenied('certificate.view', { contact: true })}
      />
    )
  }

  if (certificates === null) return <LoadingState label="Loading certificates…" />

  // FRONTEND V2 §8/§24 PHASE 4 — same columns, on the shared table.
  const columns: Column<CertificateItem>[] = [
    {
      key: 'number',
      header: 'Number',
      className: 'col-nowrap',
      cell: (c) => c.certificate_number ?? '—',
    },
    { key: 'context', header: 'Context', cell: (c) => c.achievement_context_type },
    { key: 'lifecycle', header: 'Lifecycle', cell: (c) => <StatusBadge status={c.lifecycle} /> },
    {
      key: 'open',
      header: <span className="sr-only">Actions</span>,
      align: 'end',
      cell: (c) => <Link to={`/certificates/${c.id}`}>View</Link>,
    },
  ]

  return (
    <div>
      {error ? <ErrorState message={error} /> : null}
      <div className="card card-flush">
        {certificates.length === 0 ? (
          <EmptyState title="No certificates for this student" />
        ) : (
          <DataTable
            rows={certificates}
            rowKey={(c) => c.id}
            columns={columns}
            caption="Certificates issued to this student"
          />
        )}
      </div>
    </div>
  )
}
