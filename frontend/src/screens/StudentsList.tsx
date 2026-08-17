import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Student } from '../api/client'
import { searchStudents, studentDisplayName } from '../api/studentSearch'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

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

  const submitSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (search.trim() === '') {
      // Returning to browse mode: reset to the first page.
      setPage(0)
      void load(0)
    }
    // Non-empty searches are handled by the debounced effect above.
  }

  const searchActive = search.trim() !== ''
  const showSearchTable = searchActive && !searchBusy && searchResults !== null

  return (
    <div>
      <div className="card-header">
        <h1>Students</h1>
      </div>
      <form className="toolbar" onSubmit={submitSearch}>
        <input
          className="input"
          placeholder="Search by name, code, email, phone or guardian"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          aria-label="Search students"
        />
        <button className="btn btn-secondary" type="submit">Search</button>
        {canCreate ? (
          <Link className="btn btn-primary" to="/students/new">+ Add Student</Link>
        ) : null}
      </form>
      {searchActive ? (
        <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
          Search matches are found across the existing student list API (client-side,
          up to 500 students scanned).{' '}
          {searchMeta?.truncated ? (
            <span>Only the first {searchMeta.scanned} students were scanned — refine the search to reach the rest.</span>
          ) : null}
        </p>
      ) : null}
      {error ? <ErrorState message={error} /> : null}
      {searchActive && searchBusy && searchResults === null ? (
        <LoadingState label="Searching students…" />
      ) : null}
      {searchActive && !searchBusy && searchResults !== null && searchResults.length === 0 ? (
        <EmptyState
          title={`No students match “${search.trim()}”`}
          hint="Try a different name, code, email, phone or guardian name."
        />
      ) : null}
      {showSearchTable && searchResults.length > 0 ? (
        <>
          <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
            <table className="table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Status</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                {searchResults.map((s) => (
                  <tr key={s.id}>
                    <td>{s.student_code}</td>
                    <td>{studentDisplayName(s)}</td>
                    <td>{s.email ?? '—'}</td>
                    <td><StatusBadge status={s.status} /></td>
                    <td style={{ whiteSpace: 'nowrap' }}>
                      <Link to={`/students/${s.id}`}>View</Link>
                      {canUpdate ? (
                        <>
                          {' · '}
                          <Link to={`/students/${s.id}/edit`}>Edit</Link>
                        </>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-muted" style={{ fontSize: 'var(--text-sm)' }}>
            {searchResults.length} of {searchMeta?.scanned ?? 0} scanned students match
            {searchMeta?.truncated ? ' (scan may continue beyond 500 — refine to be sure)' : ''}.
          </p>
        </>
      ) : null}
      {!searchActive ? (
        <>
          {!students && !error ? <LoadingState label="Loading students…" /> : null}
          {students && students.length === 0 ? (
            <EmptyState
              title="No students found"
              hint={canCreate ? 'Add a student to get started.' : 'No students are available.'}
            />
          ) : null}
          {students && students.length > 0 ? (
            <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
              <table className="table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Status</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {students.map((s) => (
                    <tr key={s.id}>
                      <td>{s.student_code}</td>
                      <td>{studentDisplayName(s)}</td>
                      <td>{s.email ?? '—'}</td>
                      <td><StatusBadge status={s.status} /></td>
                      <td style={{ whiteSpace: 'nowrap' }}>
                        <Link to={`/students/${s.id}`}>View</Link>
                        {canUpdate ? (
                          <>
                            {' · '}
                            <Link to={`/students/${s.id}/edit`}>Edit</Link>
                          </>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
          {total !== null && total > PAGE_SIZE ? (
            <div className="pagination">
              <button className="btn btn-secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>‹ Prev</button>
              <span className="page-info">Page {page + 1}</span>
              <button className="btn btn-secondary" disabled={students === null || students.length < PAGE_SIZE} onClick={() => setPage(page + 1)}>Next ›</button>
            </div>
          ) : null}
        </>
      ) : null}
    </div>
  )
}