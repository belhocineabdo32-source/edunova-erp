import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

export interface ActivityItem {
  id: string
  /** Line one — what happened, or what needs doing. */
  title: ReactNode
  /** Line two — actor, context, or the reason this row is on the list. */
  meta?: ReactNode
  /** Right-aligned trailing slot: a date, a badge, an amount. */
  trailing?: ReactNode
  /** Decorative tile glyph — aria-hidden; meaning must also be in the text (§20). */
  icon?: ReactNode
  tone?: 'neutral' | 'primary' | 'success' | 'warning' | 'danger'
  /** Makes the whole row a link. In-app route only. */
  to?: string
}

// ActivityList (§3.11 of the reference / §3.12 audit, §24 PHASE 2).
//
// Replaces `.attention-list` and the ad-hoc <ul>s. It is a presentation shell
// only: it never fetches, never sorts by "importance", and has no "show more".
// EduNova has no activity/audit feed endpoint, so every consumer builds its
// items from data the screen already loaded (§5, §28) — a dashboard widget
// cannot be filled by inventing a request for it.
//
// Absolute dates, never "3 hours ago": the reference uses relative stamps, but
// EduNova rows are school-day artefacts (lesson dates, follow-up dates, invoice
// due dates) where the exact day is the operational fact. Callers pass a
// formatted string in `trailing`.
export default function ActivityList({
  items,
  label,
  footer,
}: {
  items: ActivityItem[]
  /** Accessible name for the list. */
  label: string
  /** Usually a "View all" link (§3.10). */
  footer?: ReactNode
}) {
  return (
    <div className="activity-list">
      <ul className="activity-items" aria-label={label}>
        {items.map((item) => {
          const body = (
            <>
              {item.icon ? (
                <span className={`activity-icon tone-${item.tone ?? 'neutral'}`} aria-hidden="true">
                  {item.icon}
                </span>
              ) : null}
              <span className="activity-body">
                <span className="activity-title">{item.title}</span>
                {item.meta ? <span className="activity-meta">{item.meta}</span> : null}
              </span>
              {item.trailing ? <span className="activity-trailing">{item.trailing}</span> : null}
            </>
          )
          return (
            <li key={item.id} className="activity-item">
              {item.to ? (
                <Link className="activity-row is-link" to={item.to}>
                  {body}
                </Link>
              ) : (
                <div className="activity-row">{body}</div>
              )}
            </li>
          )
        })}
      </ul>
      {footer ? <div className="activity-footer">{footer}</div> : null}
    </div>
  )
}
