import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, type Guardian } from '../api/client'
import PageHeader from '../components/PageHeader'
import DataTable, { type Column } from '../components/DataTable'
import { FilterBar, FilterField } from '../components/FilterBar'
import Pagination from '../components/Pagination'
import { ErrorState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'
import GuardianPicker from '../components/GuardianPicker'

// FRONTEND V2 — the Guardian directory (ACT-26/ACT-27, ADR-037 §18).
//
// This screen is a full guardian list, not a search screen: the backend
// `GET /guardians` browse read (limit/offset, ADR-043) makes "show me all
// guardians" a real capability, so the list loads its first page on mount.
//
//   * **Browse** (no query) — page of 20, newest first, one SQL page. The
//     endpoint returns no total, so pagination is the honest cursorless
//     Previous/Next: a page that came back full means there may be a next.
//   * **Search** — server-side `q` (name or phone). The backend search read
//     has no offset, so results are a single bounded page (limit 50) and are
//     presented as such; nothing here is a client-side filter of the browse
//     pages (§21) and nothing is downloaded to filter in JavaScript.
//
// "Register a new guardian" is reached from the header action and reuses
// `GuardianPicker`'s registration (POST /guardians → the new guardian's page).
// Selecting a row opens `GuardianDetail`, which owns the linked-students view.
//
// Deliberately absent, and not to be added:
//   * **no automatic matching or merging** — §18.10 item 1: no normalisation,
//     no fuzzy match, no duplicate warning, no merge. The list is browse/
//     search/read only; two records may legitimately share a name and phone.
//   * **no delete** — §18.10 item 2 retains an unlinked guardian;
//   * **no ranking, primary/emergency badge or family record** (§18.10
//     item 4, §18.6) and **nothing financial** (§18.7).
const BROWSE_PAGE_SIZE = 20
const SEARCH_LIMIT = 50

export default function GuardiansList() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canView = user?.permissions?.includes('students.view') ?? false
  const canCreate = user?.permissions?.includes('students.create') ?? false

  // Browse state (no query) — paginated list.
  const [guardians, setGuardians] = useState<Guardian[] | null>(null)
  const [page, setPage] = useState(0)

  // Search state (query submitted) — one bounded server page, no pagination
  // (the backend search read has no offset).
  const [term, setTerm] = useState('')
  const [query, setQuery] = useState('')
  const [searchResults, setSearchResults] = useState<Guardian[] | null>(null)
  const [searchBusy, setSearchBusy] = useState(false)

  const [error, setError] = useState<string | null>(null)
  const [showRegister, setShowRegister] = useState(false)

  const searching = query.trim() !== ''

  const loadBrowse = async (pageIndex: number) => {
    setError(null)
    setGuardians(null)
    const r = await api.listGuardians({
      limit: BROWSE_PAGE_SIZE,
      offset: pageIndex * BROWSE_PAGE_SIZE,
    })
    if (!r.ok) {
      setError(r.error?.message ?? 'Failed to load guardians')
      return
    }
    setGuardians(r.data ?? [])
  }

  useEffect(() => {
    if (!searching) void loadBrowse(page)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [page, searching])

  const runSearch = async (q: string) => {
    setError(null)
    setSearchBusy(true)
    setSearchResults(null)
    const r = await api.listGuardians({ q, limit: SEARCH_LIMIT, offset: 0 })
    setSearchBusy(false)
    if (!r.ok) {
      setError(r.error?.message ?? 'Search failed')
      setSearchResults([])
      return
    }
    setSearchResults(r.data ?? [])
  }

  const submitSearch = () => {
    const q = term.trim()
    if (q === '') {
      clearSearch()
      return
    }
    setQuery(q)
    void runSearch(q)
  }

  const clearSearch = () => {
    setTerm('')
    setQuery('')
    setSearchResults(null)
    setSearchBusy(false)
    setPage(0)
  }

  // One column set for both modes — the browse table and the search results
  // show the same guardian, and diverging them would make search results look
  // like a different entity (§3.8 convention).
  const columns: Column<Guardian>[] = useMemo(
    () => [
      {
        key: 'name',
        header: 'Guardian',
        cell: (g) => {
          const parts = []
          if (g.full_name) parts.push(g.full_name)
          if (g.full_name_ar) {
            parts.push(
              <span key="ar" lang="ar" dir="rtl">
                {g.full_name_ar}
              </span>,
            )
          }
          return <Link to={`/guardians/${g.id}`}>{parts.length > 0 ? parts : '—'}</Link>
        },
      },
      { key: 'phone', header: 'Phone', cell: (g) => g.phone ?? '—', secondary: true },
      {
        key: 'actions',
        header: '',
        align: 'end',
        className: 'row-actions',
        cell: (g) => <Link to={`/guardians/${g.id}`}>View</Link>,
      },
    ],
    [],
  )

  const header = (
    <PageHeader
      title="Guardians"
      subtitle="A guardian may stand for one student or several. Siblings are read from that relationship — there is no family record to maintain."
      actions={
        canCreate ? (
          <button type="button" className="btn btn-primary" onClick={() => setShowRegister(true)}>
            + New Guardian
          </button>
        ) : null
      }
    />
  )

  if (!canView) {
    return (
      <>
        {header}
        <div className="alert alert-info" role="note">
          {permissionDenied('students.view', { contact: true })}
        </div>
      </>
    )
  }

  const loading = searching ? searchBusy : guardians === null
  const rows = searching ? searchResults : guardians

  return (
    <div>
      {header}

      {showRegister && canCreate ? (
        <div className="card block-gap" style={{ marginBottom: '1rem' }}>
          <div className="row-between">
            <h4>Register a new guardian</h4>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => setShowRegister(false)}>
              Close
            </button>
          </div>
          <GuardianPicker
            selected={null}
            onSelect={(g) => {
              setShowRegister(false)
              if (g) navigate(`/guardians/${g.id}`)
            }}
          />
        </div>
      ) : null}

      <FilterBar
        label="Guardian search"
        onSubmit={submitSearch}
        actions={
          <>
            {searching ? (
              <button type="button" className="btn btn-secondary" onClick={clearSearch}>
                Clear search
              </button>
            ) : null}
            <button type="submit" className="btn btn-secondary">
              Search
            </button>
          </>
        }
      >
        <FilterField label="Search guardians" wide hint="Name or phone number">
          {(id) => (
            <input
              id={id}
              className="input"
              placeholder="Search by name or phone"
              value={term}
              onChange={(e) => setTerm(e.target.value)}
            />
          )}
        </FilterField>
      </FilterBar>

      {error ? <ErrorState message={error} /> : null}

      <h2 className="section-title">{searching ? 'Search results' : 'All Guardians'}</h2>

      <div className="card card-flush">
        <DataTable
          rows={loading ? null : rows}
          rowKey={(g) => g.id}
          columns={columns}
          caption={searching ? `Guardians matching "${query.trim()}"` : 'All guardians'}
          loadingLabel={searching ? 'Searching guardians…' : 'Loading guardians…'}
          emptyTitle={
            searching ? `No guardians match "${query.trim()}"` : 'No guardians registered yet.'
          }
          emptyHint={
            searching
              ? 'Try a different name or phone number.'
              : canCreate
              ? 'Use “+ New Guardian” to register the first one.'
              : 'No guardians are available.'
          }
        />
      </div>

      {!searching ? (
        <Pagination
          page={page}
          pageSize={BROWSE_PAGE_SIZE}
          hasNext={guardians !== null && guardians.length >= BROWSE_PAGE_SIZE}
          busy={guardians === null}
          onChange={setPage}
          label="Guardians pagination"
        />
      ) : null}
    </div>
  )
}
