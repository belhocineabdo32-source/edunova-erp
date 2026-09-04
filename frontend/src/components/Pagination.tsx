// Pagination (§3.9, §24 PHASE 2).
//
// Two honest modes, because the backend is not uniform (§4.5 of the audit):
//
//  * **cursorless** — most list endpoints return only `items`, so "is there a
//    next page?" can only be inferred from a full page. Callers pass `hasNext`.
//  * **counted** — `GET /teachers` returns `total`/`pages`. Callers pass
//    `total`, and the control can then say "Page 2 of 7".
//
// No page-number strip: with no total, the numbers would be fabricated, and
// jumping to page 12 of an unknown set is not a real capability. `page` is
// 0-based to match every existing screen's state (§23).
export default function Pagination({
  page,
  pageSize,
  hasNext,
  total,
  onChange,
  label = 'Pagination',
  busy = false,
}: {
  /** 0-based, as the screens already hold it. */
  page: number
  pageSize: number
  /** Cursorless mode: the caller's "page came back full" test. Ignored when `total` is given. */
  hasNext?: boolean
  /** Counted mode: total rows across all pages, when the endpoint returns one. */
  total?: number
  onChange: (page: number) => void
  label?: string
  busy?: boolean
}) {
  const counted = typeof total === 'number'
  const pages = counted ? Math.max(1, Math.ceil(total / Math.max(1, pageSize))) : null
  const canPrev = page > 0
  const canNext = counted ? page + 1 < (pages ?? 1) : Boolean(hasNext)

  // Nothing to navigate: one page, at the start, with no next. Rendering a pair
  // of permanently dead buttons is noise.
  if (!canPrev && !canNext) return null

  const from = page * pageSize + 1
  const to = counted ? Math.min((page + 1) * pageSize, total as number) : null

  return (
    <nav className="pagination" aria-label={label}>
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        disabled={!canPrev || busy}
        onClick={() => onChange(page - 1)}
      >
        ‹ Prev
      </button>
      <span className="page-info">
        {counted ? (
          <>
            Page {page + 1} of {pages}
            <span className="page-info-range"> · {from}–{to} of {total}</span>
          </>
        ) : (
          <>Page {page + 1}</>
        )}
      </span>
      <button
        type="button"
        className="btn btn-secondary btn-sm"
        disabled={!canNext || busy}
        onClick={() => onChange(page + 1)}
      >
        Next ›
      </button>
    </nav>
  )
}
