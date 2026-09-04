import { useEffect, useRef, type ReactNode } from 'react'

// ConfirmDialog (§24 PHASE 2, §20).
//
// The one existing modal (`StudentAccounts.tsx:333`) is a bare
// `.modal-backdrop` + `.modal-card` with `role="dialog"` and nothing else: no
// focus management, no Escape, no accessible name. This is the accessible
// replacement.
//
// It confirms an action the caller already decided is permitted — there is no
// permission logic here. The caller keeps its `PermissionGate`, and the backend
// stays authoritative regardless (§22).
export default function ConfirmDialog({
  open,
  title,
  body,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  tone = 'primary',
  busy = false,
  error = null,
  onConfirm,
  onCancel,
}: {
  open: boolean
  title: string
  body?: ReactNode
  confirmLabel?: string
  cancelLabel?: string
  /** `danger` for destructive confirmations — colour is never the only signal, the label says it too. */
  tone?: 'primary' | 'danger'
  busy?: boolean
  /** Failure from the attempted mutation. Kept inside the dialog so the user stays in context. */
  error?: string | null
  onConfirm: () => void
  onCancel: () => void
}) {
  const cardRef = useRef<HTMLDivElement | null>(null)
  const confirmRef = useRef<HTMLButtonElement | null>(null)
  const restoreRef = useRef<HTMLElement | null>(null)

  // Focus moves in on open and back to the trigger on close.
  useEffect(() => {
    if (!open) return
    restoreRef.current = (document.activeElement as HTMLElement | null) ?? null
    confirmRef.current?.focus()
    return () => {
      restoreRef.current?.focus?.()
    }
  }, [open])

  // Escape closes; Tab is trapped inside the card so the page behind is
  // unreachable while the dialog is up.
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        if (!busy) onCancel()
        return
      }
      if (e.key !== 'Tab') return
      const focusables = cardRef.current?.querySelectorAll<HTMLElement>(
        'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
      )
      if (!focusables || focusables.length === 0) return
      const first = focusables[0]
      const last = focusables[focusables.length - 1]
      if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      } else if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [open, busy, onCancel])

  if (!open) return null

  const titleId = 'confirm-dialog-title'
  const bodyId = 'confirm-dialog-body'

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => {
        // Backdrop click cancels; clicks inside the card must not.
        if (e.target === e.currentTarget && !busy) onCancel()
      }}
    >
      <div
        className="modal-card confirm-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={body ? bodyId : undefined}
        ref={cardRef}
      >
        <h2 className="confirm-title" id={titleId}>
          {title}
        </h2>
        {body ? (
          <div className="confirm-body" id={bodyId}>
            {body}
          </div>
        ) : null}
        {error ? (
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        ) : null}
        <div className="confirm-actions">
          <button type="button" className="btn btn-secondary" disabled={busy} onClick={onCancel}>
            {cancelLabel}
          </button>
          <button
            type="button"
            className={`btn ${tone === 'danger' ? 'btn-danger' : 'btn-primary'}`}
            disabled={busy}
            onClick={onConfirm}
            ref={confirmRef}
          >
            {busy ? 'Working…' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
