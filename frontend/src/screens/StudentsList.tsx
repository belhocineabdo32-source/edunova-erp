import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Student } from '../api/client'
import { searchStudents, studentDisplayName } from '../api/studentSearch'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import Pagination from '../components/Pagination'
import { ErrorState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// FRONTEND V2 §8, §24 PHASE 4 — the student directory.
//
// The redesign is the reference directory/table: header + one filter bar + one
// table + one pager. What it does NOT gain is a program/level/group filter
// column: `GET /students` accepts `limit`/`offset` only, so those would either
// be decoration or a client-side filter over a paginated slice (§21). The
// search stays the honest bounded client-side scan it already was, and says so.
const PAGE_SIZE = 20
const SEARCH_DEBOUNCE_MS = 300

export default function StudentsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('students.create') ?? false
  const canUpdate = user?.permissions?.includes('students.update') ?? false

  // Browsing state (no query) — paginated list.
  const [students, setStudents] = useState<Student[] | null>(null)
  const [page, setPage] = useState(0)
  const [total, setTotal] = useState<number | null>(null)

  // Search state (query non-empty) — honest client-side search over the
  // existing list endpoint (backend has no server-side search; see
  // api/studentSearch.ts). Results replace the paginated table while active.
  const [search, setSearch] = useState('')
  const [searchResults, setSearchResults] = useState<Student[] | null>(null)
  const [searchBusy, setSearchBusy] = useState(false)
  const [searchMeta, setSearchMeta] = useState<{ scanned: number; truncated: boolean } | null>(null)

  const [error, setError] = useState<string | null>(null)
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null)

  const load = async (pageIndex: number) => {
    setError(null)
    setStudents(null)
    const result = await api.get<Student[]>('/api/v1/students', {
      limit: PAGE_SIZE,
      offset: pageIndex * PAGE_SIZE,
    })
    if (!result.ok) {
      setError(result.error?.message ?? 'Failed to load students')
      return
    }
    setStudents(result.data ?? [])
    // total not returned by the current API — infer from page size (bounded pilot)
    setTotal(result.data?.length === PAGE_SIZE ? (pageIndex + 1) * PAGE_SIZE + 1 : (pageIndex + 1) * PAGE_SIZE)
  }

  useEffect(() => {
    void load(page)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page])

  // Debounced client-side search. The backend ignores `search` (it accepts
  // limit/offset only), so we never send a misleading parameter — we scan
  // bounded pages and filter locally instead.
  useEffect(() => {
    if (searchTimer.current) clearTimeout(searchTimer.current)
    const q = search.trim()
    if (!q) {
      setSearchResults(null)
      setSearchMeta(null)
      setSearchBusy(false)
      return
    }
    searchTimer.current = setTimeout(async () => {
      setSearchBusy(true)
      setError(null)
      try {
        const res = await searchStudents(api, q)
        setSearchResults(res.matches)
        setSearchMeta({ scanned: res.scanned, truncated: res.truncated })
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Search failed')
        setSearchResults([])
        setSearchMeta(null)
      } finally {
        setSearchBusy(false)
      }
    }, SEARCH_DEBOUNCE_MS)
    return () => {
      if (searchTimer.current) clearTimeout(searchTimer.current)
    }
  }, [search])

  const submitSearch = () => {
    if (search.trim() === '') {
      // Returning to browse mode: reset to the first page.
      setPage(0)
      void load(0)
    }
    // Non-empty searches are handled by the debounced effect above.
  }

  const searchActive = search.trim() !== ''

  // One column set for both modes: the browse table and the search table showed
  // the same five columns before the redesign, and diverging them would make the
  // search results look like a different entity.
  const columns: Column<Student>[] = useMemo(
    () => [
      { key: 'code', header: 'Code', cell: (s) => s.student_code },
      {
        key: 'name',
        header: 'Name',
        cell: (s) => <Link to={`/students/${s.id}`}>{studentDisplayName(s)}</Link>,
      },
      { key: 'email', header: 'Email', cell: (s) => s.email ?? '—', secondary: true },
      { key: 'status', header: 'Status', cell: (s) => <StatusBadge status={s.status} /> },
      {
        key: 'actions',
        header: '',
        align: 'end',
        className: 'row-actions',
        cell: (s) => (
          <>
            <Link to={`/students/${s.id}`}>View</Link>
            {canUpdate ? (
              <>
                {' · '}
                <Link to={`/students/${s.id}/edit`}>Edit</Link>
              </>
            ) : null}
          </>
        ),
      },
    ],
    [canUpdate],
  )

  const header = (
    <PageHeader
      title="Students"
      subtitle="Every student registered in this school"
      actions={canCreate ? <Link className="btn btn-primary" to="/students/new">+ Add Student</Link> : null}
    />
  )

  return (
    <div>
      {header}

      <FilterBar
        label="Student directory search"
        onSubmit={submitSearch}
        actions={<button className="btn btn-secondary" type="submit">Search</button>}
      >
        <FilterField
          label="Search students"
          wide
          hint="Name, code, email, phone or guardian"
        >
          {(id) => (
            <input
              id={id}
              className="input"
              placeholder="Search by name, code, email, phone or guardian"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          )}
        </FilterField>
      </FilterBar>

      {error ? <ErrorState message={error} /> : null}

      {searchActive ? (
        <>
          {/* §5/§21: say where the matches come from — this is a bounded local
              scan of the list endpoint, not a server search. */}
          <p className="text-muted text-sm">
            Search matches are found across the existing student list API (client-side,
            up to 500 students scanned).{' '}
            {searchMeta?.truncated ? (
              <span>Only the first {searchMeta.scanned} students were scanned — refine the search to reach the rest.</span>
            ) : null}
          </p>
          <div className="card card-flush">
            <DataTable
              rows={searchBusy ? null : searchResults}
              rowKey={(s) => s.id}
              columns={columns}
              caption={`Students matching ${search.trim()}`}
              loadingLabel="Searching students…"
              emptyTitle={`No students match “${search.trim()}”`}
              emptyHint="Try a different name, code, email, phone or guardian name."
            />
          </div>
          {searchResults && searchResults.length > 0 ? (
            <p className="text-muted text-sm">
              {searchResults.length} of {searchMeta?.scanned ?? 0} scanned students match
              {searchMeta?.truncated ? ' (scan may continue beyond 500 — refine to be sure)' : ''}.
            </p>
          ) : null}
        </>
      ) : (
        <>
          <div className="card card-flush">
            <DataTable
              rows={students}
              rowKey={(s) => s.id}
              columns={columns}
              caption="Students"
              loadingLabel="Loading students…"
              emptyTitle="No students found"
              emptyHint={canCreate ? 'Add a student to get started.' : 'No students are available.'}
            />
          </div>
          {total !== null ? (
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              hasNext={students !== null && students.length >= PAGE_SIZE}
              busy={students === null}
              onChange={setPage}
              label="Students pagination"
            />
          ) : null}
        </>
      )}
    </div>
  )
}
