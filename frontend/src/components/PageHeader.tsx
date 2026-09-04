import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export interface Crumb {
  label: string
  to?: string
}

// PageHeader (FRONTEND V2 §3 "page header", §24 PHASE 2).
//
// Every screen currently hand-rolls an <h1> plus an inline flex row, so the
// title size, the gap to the toolbar and the position of the primary action all
// drift from screen to screen. This centralises that one block: breadcrumb,
// title, subtitle, and a right-hand action cluster.
//
// It renders presentation only — no permission logic lives here. Screens keep
// wrapping their own actions in <PermissionGate> exactly as they do today, so
// the UX gate stays visible at the call site (§22).
export default function PageHeader({
  title,
  subtitle,
  breadcrumb,
  actions,
  meta,
}: {
  title: ReactNode
  subtitle?: ReactNode
  /** Trail above the title. The last entry is the current page and is never a link. */
  breadcrumb?: Crumb[]
  /** Right-hand cluster: primary/secondary buttons, already permission-gated by the caller. */
  actions?: ReactNode
  /** Optional row under the subtitle for badges, ids or counts. */
  meta?: ReactNode
}) {
  return (
    <div className="page-header">
      <div className="page-header-main">
        {breadcrumb && breadcrumb.length > 0 ? (
          <nav aria-label="Breadcrumb">
            <ol className="page-breadcrumb">
              {breadcrumb.map((c, i) => {
                const isLast = i === breadcrumb.length - 1
                return (
                  <li key={`${c.label}-${i}`} aria-current={isLast ? 'page' : undefined}>
                    {c.to && !isLast ? <Link to={c.to}>{c.label}</Link> : <span>{c.label}</span>}
                  </li>
                )
              })}
            </ol>
          </nav>
        ) : null}
        <h1 className="page-title">{title}</h1>
        {subtitle ? <p className="page-subtitle">{subtitle}</p> : null}
        {meta ? <div className="page-header-meta">{meta}</div> : null}
      </div>
      {actions ? <div className="page-header-actions">{actions}</div> : null}
    </div>
  )
}
