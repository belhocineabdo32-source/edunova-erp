import type { ReactNode } from 'react'
import { EmptyState, ErrorState, LoadingState } from './ui'

export interface Column<T> {
  /** Stable identity for the column — also the React key for its cells. */
  key: string
  header: ReactNode
  /** Cell renderer. Given the row and its index. */
  cell: (row: T, index: number) => ReactNode
  align?: 'start' | 'end' | 'center'
  /** Applied to both the <th> and every <td> in the column. */
  className?: string
  /** `true` hides the column on narrow viewports (§19) — never use it for the identifying column. */
  secondary?: boolean
}

// DataTable (§3.8, §24 PHASE 2) — a thin wrapper over the existing `.table`
// class, opt-in per screen. It is deliberately NOT a data grid:
//
//  * no client-side sorting or filtering. Every list endpoint here is
//    server-paginated, so sorting the current page would reorder a slice and
//    read as if it had reordered the set (§21).
//  * no built-in row selection or expansion — no screen has a bulk mutation
//    that would consume them.
//  * no virtualisation — page sizes are backend-capped.
//
// The DOM shape is fixed: <table class="table"> › <thead> › <tbody> › <tr>,
// because tests count `tbody tr` (§11.1). A wrapper div is added for horizontal
// scroll, which does not affect those selectors.
export default function DataTable<T>({
  columns,
  rows,
  rowKey,
  loading = false,
  loadingLabel = 'Loading…',
  error = null,
  emptyTitle = 'Nothing to show',
  emptyHint,
  caption,
  rowClassName,
  footer,
}: {
  columns: Column<T>[]
  /** `null` means "not loaded yet" and defers to the loading state. */
  rows: T[] | null
  rowKey: (row: T, index: number) => string
  loading?: boolean
  loadingLabel?: string
  error?: string | null
  emptyTitle?: string
  emptyHint?: string
  /** Visually hidden by default — it is the table's accessible name (§20). */
  caption?: string
  rowClassName?: (row: T, index: number) => string | undefined
  footer?: ReactNode
}) {
  if (error) return <ErrorState message={error} />
  if (loading || rows === null) return <LoadingState label={loadingLabel} />
  if (rows.length === 0) return <EmptyState title={emptyTitle} hint={emptyHint} />

  return (
    <div className="table-scroll">
      <table className="table">
        {caption ? <caption className="sr-only">{caption}</caption> : null}
        <thead>
          <tr>
            {columns.map((c) => (
              <th
                key={c.key}
                scope="col"
                className={[
                  c.className,
                  c.align && c.align !== 'start' ? `align-${c.align}` : null,
                  c.secondary ? 'col-secondary' : null,
                ]
                  .filter(Boolean)
                  .join(' ') || undefined}
              >
                {c.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={rowKey(row, i)} className={rowClassName?.(row, i)}>
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={[
                    c.className,
                    c.align && c.align !== 'start' ? `align-${c.align}` : null,
                    c.secondary ? 'col-secondary' : null,
                  ]
                    .filter(Boolean)
                    .join(' ') || undefined}
                >
                  {c.cell(row, i)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
        {footer ? <tfoot>{footer}</tfoot> : null}
      </table>
    </div>
  )
}
