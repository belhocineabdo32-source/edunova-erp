import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Teacher } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

const PAGE_SIZE = 20

export default function TeachersList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('teachers.create') ?? false
  const canUpdate = user?.permissions?.includes('teachers.update') ?? false
  const [teachers, setTeachers] = useState<Teacher[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)

  const load = async (pageIndex: number) => {
    setError(null)
    setTeachers(null)
    const r = await api.listTeachers({ page: pageIndex, page_size: PAGE_SIZE })
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? 'Failed to load teachers')
      return
    }
    setTeachers(r.data.items ?? [])
    setPages(r.data.pages > 0 ? r.data.pages : 1)
  }

  useEffect(() => {
    void load(page)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page])

  return (
    <div>
      <div className="card-header"><h1>Teachers</h1></div>
      <div className="toolbar">
        <span className="text-muted">School teaching staff</span>
        {canCreate ? (
          <Link className="btn btn-primary" to="/teachers/new">+ Add Teacher</Link>
        ) : null}
      </div>
      {error ? <ErrorState message={error} /> : null}
      {!teachers && !error ? <LoadingState label="Loading teachers…" /> : null}
      {teachers && teachers.length === 0 ? (
        <EmptyState
          title="No teachers yet"
          hint={canCreate ? 'Add a teacher to enable lesson scheduling.' : 'No teachers found.'}
        />
      ) : null}
      {teachers && teachers.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Code</th><th>Name</th><th>Email</th><th>Phone</th><th>Specialization</th><th>Status</th><th></th>
              </tr>
            </thead>
            <tbody>
              {teachers.map((t) => (
                <tr key={t.id}>
                  <td>{t.employee_code}</td>
                  <td>{t.first_name} {t.last_name}</td>
                  <td>{t.email}</td>
                  <td>{t.phone ?? '—'}</td>
                  <td>{t.specialization ?? '—'}</td>
                  <td><StatusBadge status={t.is_active ? 'ACTIVE' : 'INACTIVE'} /></td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <Link to={`/teachers/${t.id}`}>View</Link>
                    {canUpdate ? (
                      <>
                        {' · '}
                        <Link to={`/teachers/${t.id}/edit`}>Edit</Link>
                      </>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {pages > 1 ? (
        <div className="pagination">
          <button className="btn btn-secondary" disabled={page === 1} onClick={() => setPage(page - 1)}>‹ Prev</button>
          <span className="page-info">Page {page} of {pages}</span>
          <button className="btn btn-secondary" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next ›</button>
        </div>
      ) : null}
    </div>
  )
}
