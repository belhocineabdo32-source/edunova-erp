import type { ReactNode } from 'react'
import { useAuth } from '../auth/AuthContext'

export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return <div className="loading-state" role="status">{label}</div>
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="empty-state">
      <h3>{title}</h3>
      {hint ? <p>{hint}</p> : null}
    </div>
  )
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="alert alert-error" role="alert">
      {message}
    </div>
  )
}

export function StatusBadge({ status }: { status?: string }) {
  if (!status) return null
  const map: Record<string, string> = {
    ACTIVE: 'badge-success',
    COMPLETED: 'badge-success',
    OPEN: 'badge-success',
    SCHEDULED: 'badge-neutral',
    IN_PROGRESS: 'badge-warning',
    PLANNING: 'badge-neutral',
    PAUSED: 'badge-warning',
    CANCELLED: 'badge-danger',
    POSTPONED: 'badge-warning',
    ABSENT: 'badge-danger',
    PRESENT: 'badge-success',
    LATE: 'badge-warning',
    EXCUSED: 'badge-neutral',
  }
  return <span className={`badge ${map[status] ?? 'badge-neutral'}`}>{status}</span>
}

export function DetailItem({ label, value }: { label: string; value?: ReactNode }) {
  return (
    <div className="detail-item">
      <div className="detail-label">{label}</div>
      <div className="detail-value">{value ?? '—'}</div>
    </div>
  )
}

export function PermissionGate({
  permission,
  children,
  fallback = null,
}: {
  permission: string
  children: ReactNode
  fallback?: ReactNode
}) {
  const { user } = useAuth()
  const allowed = user?.permissions?.includes(permission) ?? false
  return allowed ? <>{children}</> : <>{fallback}</>
}
