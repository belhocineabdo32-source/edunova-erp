import type { ReactNode } from 'react'

export type KpiTone = 'neutral' | 'primary' | 'success' | 'warning' | 'danger'

// KpiCard + KpiGrid (§3.5, §24 PHASE 2).
//
// Three divergent copies exist today: Dashboard's local `Kpi`, `.summary-card`
// on the attendance/reception screens, and `.attention-card`. They converge
// here.
//
// §5 is the constraint that shapes the API: a KPI may only display a number the
// backend actually returned. There is deliberately NO `delta`, `trend`,
// `sparkline` or `target` prop — no EduNova endpoint returns a prior-period
// value, so a trend arrow could only be invented. `hint` takes free text so a
// screen can say where its number came from instead of implying more precision
// than the API has.
export function KpiCard({
  label,
  value,
  hint,
  tone = 'neutral',
  icon,
  footer,
}: {
  label: string
  /** Already-formatted for display. `null`/`undefined` renders the em dash, never 0. */
  value: ReactNode
  hint?: ReactNode
  tone?: KpiTone
  /** Decorative glyph only — always aria-hidden, never the sole carrier of meaning (§20). */
  icon?: ReactNode
  footer?: ReactNode
}) {
  return (
    <div className={`kpi-card tone-${tone}`}>
      <div className="kpi-card-top">
        <span className="kpi-label">{label}</span>
        {icon ? <span className="kpi-icon" aria-hidden="true">{icon}</span> : null}
      </div>
      <div className="kpi-value">{value ?? '—'}</div>
      {hint ? <div className="kpi-hint">{hint}</div> : null}
      {footer ? <div className="kpi-footer">{footer}</div> : null}
    </div>
  )
}

// Responsive auto-fit grid. `columns` caps the desktop width of the track so a
// two-KPI row does not stretch each card across the whole content well.
export function KpiGrid({ children, columns }: { children: ReactNode; columns?: number }) {
  return (
    <div
      className="kpi-grid"
      style={columns ? ({ '--kpi-columns': String(columns) } as React.CSSProperties) : undefined}
    >
      {children}
    </div>
  )
}
