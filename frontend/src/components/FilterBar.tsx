import { useId, type ReactNode } from 'react'

// FilterBar + FilterField (§3.7, §24 PHASE 2).
//
// Replaces the ad-hoc `.toolbar` / `.schedule-filters` rows. Every filter here
// is a *server* filter: the caller wires each control to a query parameter and
// refetches. Nothing in this component filters an already-fetched page (§21).
//
// FilterBar is a <form> so Enter submits and screen readers announce the group;
// `onSubmit` is optional because most screens refetch on change instead.
export function FilterBar({
  children,
  actions,
  label = 'Filters',
  onSubmit,
}: {
  children: ReactNode
  /** Right-hand cluster — typically "Apply"/"Clear", or a result count. */
  actions?: ReactNode
  label?: string
  onSubmit?: () => void
}) {
  return (
    <form
      className="filter-bar"
      role="search"
      aria-label={label}
      onSubmit={(e) => {
        e.preventDefault()
        onSubmit?.()
      }}
    >
      <div className="filter-bar-fields">{children}</div>
      {actions ? <div className="filter-bar-actions">{actions}</div> : null}
    </form>
  )
}

// A labelled control. The label is always rendered and always associated —
// placeholder-only filters fail §20, and they read as decoration once a value
// is selected.
export function FilterField({
  label,
  children,
  hint,
  wide = false,
}: {
  label: string
  /** Receives the id to attach to the control. */
  children: (id: string) => ReactNode
  hint?: string
  wide?: boolean
}) {
  const id = useId()
  const hintId = `${id}-hint`
  return (
    <div className={`filter-field${wide ? ' is-wide' : ''}`}>
      <label className="filter-label" htmlFor={id}>
        {label}
      </label>
      {children(id)}
      {hint ? (
        <span className="filter-hint" id={hintId}>
          {hint}
        </span>
      ) : null}
    </div>
  )
}
