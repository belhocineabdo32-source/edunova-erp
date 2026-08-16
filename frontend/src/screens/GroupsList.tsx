import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Group } from '../api/client'
import { EmptyState, ErrorState, LoadingState, StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

const PAGE_SIZE = 20

export default function GroupsList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('groups.create') ?? false
  const canUpdate = user?.permissions?.includes('groups.update') ?? false
  const [groups, setGroups] = useState<Group[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(0)

  const load = async (pageIndex: number, query: string) => {
    setError(null)
    setGroups(null)
    const result = await api.get<Group[]>('/api/v1/groups', {
      limit: PAGE_SIZE,
      offset: pageIndex * PAGE_SIZE,
      search: query || undefined,
    })
    if (!result.ok) {
      setError(result.error?.message ?? 'Failed to load groups')
      return
    }
    setGroups(result.data ?? [])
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
      <div className="card-header"><h1>Groups</h1></div>
      <form className="toolbar" onSubmit={submitSearch}>
        <input className="input" placeholder="Search groups" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search groups" />
        <button className="btn btn-secondary" type="submit">Search</button>
        {canCreate ? (
          <Link className="btn btn-primary" to="/groups/new">+ Add Group</Link>
        ) : null}
      </form>
      {error ? <ErrorState message={error} /> : null}
      {!groups && !error ? <LoadingState label="Loading groups…" /> : null}
      {groups && groups.length === 0 ? <EmptyState title="No groups found" /> : null}
      {groups && groups.length > 0 ? (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <table className="table">
            <thead>
              <tr><th>Code</th><th>Name</th><th>Status</th><th>Capacity</th><th></th></tr>
            </thead>
            <tbody>
              {groups.map((g) => (
                <tr key={g.id}>
                  <td>{g.code}</td>
                  <td>{g.name}</td>
                  <td><StatusBadge status={g.status} /></td>
                  <td>{g.min_capacity}–{g.max_capacity}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>
                    <Link to={`/groups/${g.id}`}>View</Link>
                    {canUpdate ? (
                      <>
                        {' · '}
                        <Link to={`/groups/${g.id}/edit`}>Edit</Link>
                      </>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      <div className="pagination">
        <button className="btn btn-secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>‹ Prev</button>
        <span className="page-info">Page {page + 1}</span>
        <button className="btn btn-secondary" disabled={groups === null || groups.length < PAGE_SIZE} onClick={() => setPage(page + 1)}>Next ›</button>
      </div>
    </div>
  )
}
