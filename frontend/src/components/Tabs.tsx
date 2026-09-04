import { useRef, type ReactNode } from 'react'

export interface TabItem {
  id: string
  label: ReactNode
  /** Small count/badge after the label. */
  badge?: ReactNode
  disabled?: boolean
  /** Native tooltip — used by the admission queue to explain each bucket. */
  title?: string
}

// Tabs (§3.6, §24 PHASE 2) — generalised from the Student-360-only markup.
//
// Selection state stays with the caller, because on both existing users it is
// URL state (`?tab=` on Student 360) and §23 requires that to survive the
// redesign untouched.
//
// Keyboard behaviour follows the ARIA tabs pattern: Arrow keys move between
// tabs, Home/End jump to the ends, and the arrow direction is read from the
// computed writing direction so RTL is correct rather than mirrored blindly
// (§18, §20).
export function Tabs({
  tabs,
  activeId,
  onSelect,
  label,
  panelId,
  idPrefix = 'tab',
}: {
  tabs: TabItem[]
  activeId: string
  onSelect: (id: string) => void
  /** Accessible name for the tablist — say what the sections are of. */
  label: string
  /** id of the single tabpanel these tabs drive, when the caller renders one. */
  panelId?: string
  idPrefix?: string
}) {
  const listRef = useRef<HTMLDivElement | null>(null)

  const move = (from: number, delta: number) => {
    const enabled = tabs.map((t, i) => ({ t, i })).filter(({ t }) => !t.disabled)
    if (enabled.length === 0) return
    const at = enabled.findIndex(({ i }) => i === from)
    const next = enabled[(((at === -1 ? 0 : at) + delta) % enabled.length + enabled.length) % enabled.length]
    onSelect(next.t.id)
    const el = listRef.current?.querySelector<HTMLButtonElement>(`#${CSS.escape(`${idPrefix}-${next.t.id}`)}`)
    el?.focus()
  }

  const onKeyDown = (e: React.KeyboardEvent<HTMLElement>, index: number) => {
    const rtl =
      typeof window !== 'undefined' && listRef.current
        ? window.getComputedStyle(listRef.current).direction === 'rtl'
        : false
    const forward = rtl ? 'ArrowLeft' : 'ArrowRight'
    const back = rtl ? 'ArrowRight' : 'ArrowLeft'
    if (e.key === forward || e.key === 'ArrowDown') {
      e.preventDefault()
      move(index, 1)
    } else if (e.key === back || e.key === 'ArrowUp') {
      e.preventDefault()
      move(index, -1)
    } else if (e.key === 'Home') {
      e.preventDefault()
      move(-1, 1)
    } else if (e.key === 'End') {
      e.preventDefault()
      move(0, -1)
    }
  }

  return (
    <div className="tabs" role="tablist" aria-label={label} ref={listRef}>
      {tabs.map((tab, index) => {
        const active = tab.id === activeId
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            id={`${idPrefix}-${tab.id}`}
            title={tab.title}
            disabled={tab.disabled}
            aria-selected={active}
            aria-controls={panelId}
            tabIndex={active ? 0 : -1}
            className={`tab-item${active ? ' is-active' : ''}`}
            onClick={() => onSelect(tab.id)}
            onKeyDown={(e) => onKeyDown(e, index)}
          >
            {tab.label}
            {tab.badge != null ? <span className="tab-badge">{tab.badge}</span> : null}
          </button>
        )
      })}
    </div>
  )
}

export function TabPanel({
  id,
  labelledBy,
  children,
}: {
  id: string
  labelledBy: string
  children: ReactNode
}) {
  return (
    <div id={id} role="tabpanel" aria-labelledby={labelledBy} className="tab-panel">
      {children}
    </div>
  )
}
