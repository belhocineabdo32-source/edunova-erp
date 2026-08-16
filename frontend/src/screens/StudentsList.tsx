import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Student } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

const PAGE_SIZE = 20

export default function StudentsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('students.create') ?? false
  const canUpdate = user?.permissions?.includes('students.update') ?? false
  const [students, setStudents] = useState<Student[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)
  const [total, setTotal] = useState<number | null>(null)

  const load = async (pageIndex: number, query: string) => {
    setError(null)
    setStudents(null)
    const result = await api.get<Student[]>('/api/v1/students', {
      limit: PAGE_SIZE,
      offset: pageIndex * PAGE_SIZE,
      search: query || undefined,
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
    void load(page, search)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page])

  const submitSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(0)
    void load(0, search)
  }

  return (
    <div>
      <div className="card-header">
        <h1>Students</h1>
      </div>
      <form className="toolbar" onSubmit={submitSearch}>
        <input
          className="input"
          placeholder="Search by name or code"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          aria-label="Search students"
        />
        <button className="btn btn-secondary" type="submit">Search</button>
        {canCreate ? (
          <Link className="btn btn-primary" to="/students/new">+ Add Student</Link>
        ) : null}
      </form>
      {error ? <ErrorState message={error} /> : null}
      {!students && !error ? <LoadingState label="Loading students…" /> : null}
      {students && students.length === 0 ? (
        <EmptyState
          title="No students found"
          hint={canCreate ? 'Try a different search or add a student.' : 'Try a different search.'}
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
                  <td>{s.first_name} {s.last_name}</td>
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
    </div>
  )
}
