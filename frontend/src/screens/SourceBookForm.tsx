import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, type SourceBook, type SourceBookPayload, type SourceBookUpdate } from '../api/client'
import { EmptyState, ErrorState, LoadingState } from '../components/ui'
import { useAuth } from '../auth/AuthContext'
import { permissionDenied } from '../auth/permissionMessages'

// ADR-044 Phase 2 — Source Book create/edit form (Q-B1 minimum identity).
// Create: title (+ optional free-text publisher ref). Edit: title /
// publisher_ref. is_active is toggled from the list, not this form. All
// writes require books.manage; the backend rejects renames into the
// tenant-unique key with 409.
export default function SourceBookForm() {
  const { sourceBookId } = useParams<{ sourceBookId: string }>()
  const isEdit = sourceBookId !== undefined
  const navigate = useNavigate()
  const { user } = useAuth()
  const canManage = user?.permissions?.includes('books.manage') ?? false

  const [title, setTitle] = useState('')
  const [publisherRef, setPublisherRef] = useState('')
  const [initial, setInitial] = useState<SourceBook | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!isEdit || !sourceBookId) return
    const load = async () => {
      setError(null)
      const r = await api.get<SourceBook[]>(`/api/v1/book-source-books?include_inactive=true`)
      if (r.ok) {
        const found = (r.data ?? []).find((b) => b.id === sourceBookId)
        if (found) {
          setInitial(found)
          setTitle(found.title)
          setPublisherRef(found.publisher_ref ?? '')
          return
        }
      }
      setError(r.error?.message ?? 'Source book not found')
    }
    void load()
  }, [isEdit, sourceBookId])

  if (!canManage) {
    return <EmptyState title="No access" hint={permissionDenied('books.manage', { contact: true })} />
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    if (!title.trim()) {
      setError('Title is required.')
      return
    }
    setBusy(true)
    let r
    if (isEdit && sourceBookId) {
      const payload: SourceBookUpdate = { title: title.trim() }
      if (publisherRef.trim() !== '') payload.publisher_ref = publisherRef.trim()
      else payload.publisher_ref = null
      r = await api.put<SourceBook>(`/api/v1/book-source-books/${sourceBookId}`, payload)
    } else {
      const payload: SourceBookPayload = { title: title.trim() }
      if (publisherRef.trim() !== '') payload.publisher_ref = publisherRef.trim()
      r = await api.post<SourceBook>('/api/v1/book-source-books', payload)
    }
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(r.error?.message ?? (isEdit ? 'Failed to save source book' : 'Failed to create source book'))
      return
    }
    navigate('/books', { replace: true })
  }

  if (isEdit && !initial && !error) return <LoadingState label="Loading source book…" />

  return (
    <div>
      <Link to="/books">← Books · Source Books</Link>
      <h1 style={{ marginTop: 8 }}>{isEdit ? 'Edit source book' : 'Add source book'}</h1>
      {error ? <ErrorState message={error} /> : null}
      <form className="card" onSubmit={submit}>
        <div className="detail-grid">
          <div className="field">
            <label className="label" htmlFor="title">Title</label>
            <input id="title" className="input" style={{ width: '100%' }} maxLength={200} value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div className="field">
            <label className="label" htmlFor="publisher_ref">Publisher ref (optional)</label>
            <input id="publisher_ref" className="input" style={{ width: '100%' }} maxLength={200} value={publisherRef} onChange={(e) => setPublisherRef(e.target.value)} />
          </div>
        </div>
        <div className="toolbar" style={{ marginTop: 16 }}>
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? 'Saving…' : isEdit ? 'Save source book' : 'Create source book'}
          </button>
          <Link className="btn btn-secondary" to="/books">Cancel</Link>
        </div>
      </form>
    </div>
  )
}
