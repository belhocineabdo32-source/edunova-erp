import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Teacher } from '../api/client'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import Pagination from '../components/Pagination'
import { StatusBadge } from '../components/ui'
import { useAuth } from '../auth/AuthContext'

// FRONTEND V2 §11, §24 PHASE 4 — Teacher Directory.
//
// D-3B is a Teacher *Detail* rule (salary only under
// `teachers.compensation.view`), and the directory keeps it trivially: the list
// endpoint returns no compensation field, and this screen adds no column that
// would need one. No teacher scope, no attendance affordance, no
// `teachers.user_id` identity link (§11, D-2 blocked).
//
// `GET /teachers` is the one paginated endpoint that returns `total`/`pages`, so
// this is the only PHASE 4 list that can honestly say "Page 2 of 7" (§4.5).
const PAGE_SIZE = 20

export default function TeachersList() {
  const { user } = useAuth()
  const canCreate = user?.permissions?.includes('teachers.create') ?? false
  const canUpdate = user?.permissions?.includes('teachers.update') ?? false
  const [teachers, setTeachers] = useState<Teacher[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [total, setTotal] = useState<number | null>(null)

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
    // The real count, so the pager can state a range instead of guessing one.
    setTotal(typeof r.data.total === 'number' ? r.data.total : null)
  }

  useEffect(() => {
    void load(page)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page])

  const columns: Column<Teacher>[] = [
    { key: 'code', header: 'Code', cell: (t) => t.employee_code },
    {
      key: 'name',
      header: 'Name',
      cell: (t) => <Link to={`/teachers/${t.id}`}>{t.first_name} {t.last_name}</Link>,
    },
    { key: 'email', header: 'Email', cell: (t) => t.email, secondary: true },
    { key: 'phone', header: 'Phone', cell: (t) => t.phone ?? '—', secondary: true },
    { key: 'specialization', header: 'Specialization', cell: (t) => t.specialization ?? '—' },
    {
      key: 'status',
      header: 'Status',
      cell: (t) => <StatusBadge status={t.is_active ? 'ACTIVE' : 'INACTIVE'} />,
    },
    {
      key: 'actions',
      header: '',
      align: 'end',
      className: 'row-actions',
      cell: (t) => (
        <>
          <Link to={`/teachers/${t.id}`}>View</Link>
          {canUpdate ? (
            <>
              {' · '}
              <Link to={`/teachers/${t.id}/edit`}>Edit</Link>
            </>
          ) : null}
        </>
      ),
    },
  ]

  return (
    <div>
      <PageHeader
        title="Teachers"
        subtitle="School teaching staff"
        actions={canCreate ? <Link className="btn btn-primary" to="/teachers/new">+ Add Teacher</Link> : null}
      />
      <div className="card card-flush">
        <DataTable
          error={error}
          rows={teachers}
          rowKey={(t) => t.id}
          columns={columns}
          caption="Teaching staff"
          loadingLabel="Loading teachers…"
          emptyTitle="No teachers yet"
          emptyHint={canCreate ? 'Add a teacher to enable lesson scheduling.' : 'No teachers found.'}
        />
      </div>
      {pages > 1 ? (
        <Pagination
          page={page - 1}
          pageSize={PAGE_SIZE}
          total={total ?? undefined}
          hasNext={page < pages}
          busy={teachers === null}
          onChange={(p) => setPage(p + 1)}
          label="Teachers pagination"
        />
      ) : null}
    </div>
  )
}
