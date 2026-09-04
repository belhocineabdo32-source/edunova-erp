import { Fragment, useState, type ReactNode } from 'react'
import {
  api,
  type Guardian,
  type GuardianPayload,
} from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { failureText } from './operatorGuidance'
import { permissionDenied } from '../auth/permissionMessages'

// ACT-26 (ADR-037 §18, Amendment A1) — the guardian search-and-reuse picker.
//
// **The operator selects; this component never does.** §18.10 item 1 withholds
// every rule that would let software decide two rows are the same person: "no
// uniqueness rule on name or phone, no normalisation, no fuzzy match, no
// `MergeGuardians` command", and it says in terms that the search "may
// legitimately return several rows". So what follows is a plain list of what
// the server returned, in the order it returned them, with one explicit
// **Use this guardian** button per row.
//
// Deliberately absent, and not to be added:
//   * no automatic matching — nothing runs on keystroke or on blur, and no
//     search fires unless the operator asks for one;
//   * no duplicate warning, no "possible duplicate", no confidence score and
//     no "did you mean" — a second row for the same real person is a ratified
//     outcome (§18.5: "two guardians may share a name and a phone"), not a
//     mistake to flag;
//   * no merge control anywhere, because no merge endpoint exists;
//   * no delete control, because §18.10 item 2 retains an unlinked guardian
//     and leaves guardian deletion undecided.
//
// Registering a new guardian sits beside the search rather than behind a
// duplicate gate: reuse and registration are two equal choices the operator
// makes, and choosing registration is never blocked by what the search found.
//
// ACT-27 (ADR-037 §18.6) adds `allowRegister`. The Admission flow mounts this
// picker with `allowRegister={false}`, because §18.10 item 9 leaves "may a
// guardian be registered from inside the admission flow" **undecided**, and an
// undecided item is not an invitation. Search-and-reuse is decided (§18.10
// item 1) and is all Admission gets; the Students screens keep the default.
export default function GuardianPicker({
  selected,
  onSelect,
  disabled = false,
  allowRegister = true,
}: {
  selected: Guardian | null
  onSelect: (guardian: Guardian | null) => void
  disabled?: boolean
  allowRegister?: boolean
}) {
  const { user } = useAuth()
  const canSearch = user?.permissions?.includes('students.view') ?? false
  const canRegister =
    allowRegister && (user?.permissions?.includes('students.create') ?? false)

  const [term, setTerm] = useState('')
  const [results, setResults] = useState<Guardian[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [showRegister, setShowRegister] = useState(false)
  const [draft, setDraft] = useState<GuardianPayload>({
    full_name: '',
    full_name_ar: '',
    phone: '',
  })

  // The search runs only when the operator asks for it — never on keystroke,
  // never on blur, never on mount. Nothing here is a background probe.
  const search = async () => {
    const needle = term.trim()
    if (needle === '') {
      setError('Enter a name or phone to search for.')
      return
    }
    setError(null)
    setNotice(null)
    setBusy(true)
    const r = await api.get<Guardian[]>('/api/v1/guardians', {
      q: needle,
      limit: 50,
    })
    setBusy(false)
    if (!r.ok || !Array.isArray(r.data)) {
      setError(failureText(r.status, r.error, 'the guardian search'))
      return
    }
    setResults(r.data)
    if (r.data.length === 0) {
      setNotice(
        canRegister
          ? 'No guardian matched that search. Try a shorter name or the phone number, or register a new guardian below.'
          : 'No guardian matched that search. Try a shorter name or just the phone number.',
      )
    }
  }

  const register = async () => {
    const fullName = (draft.full_name ?? '').trim()
    if (fullName === '') {
      setError('A guardian name is required.')
      return
    }
    setError(null)
    setNotice(null)
    setBusy(true)
    const empty = (v?: string | null) =>
      (v ?? '').trim() === '' ? null : (v ?? '').trim()
    const r = await api.post<Guardian>('/api/v1/guardians', {
      full_name: fullName,
      full_name_ar: empty(draft.full_name_ar),
      phone: empty(draft.phone),
    })
    setBusy(false)
    if (!r.ok || !r.data) {
      setError(failureText(r.status, r.error, 'registering the guardian'))
      return
    }
    // No duplicate check ran, on either side: the server does not refuse a
    // second row for the same real person (§18.5) and this form does not
    // pre-empt it (§18.10 item 1).
    onSelect(r.data)
    setShowRegister(false)
    setDraft({ full_name: '', full_name_ar: '', phone: '' })
    setNotice(`Guardian ${r.data.full_name} registered and selected`)
  }


  // The guardian reads as what is recorded for them — Latin name, Arabic name,
  // phone — with the Arabic name tagged as Arabic instead of folded into one
  // joined string, so it is announced in its own language and laid out
  // right-to-left inside a left-to-right row (§18/§20).
  const describe = (g: Guardian): ReactNode => {
    const parts: ReactNode[] = []
    if (g.full_name) parts.push(g.full_name)
    if (g.full_name_ar) {
      parts.push(<span lang="ar" dir="rtl">{g.full_name_ar}</span>)
    }
    if (g.phone) parts.push(g.phone)
    return parts.map((part, i) => (
      <Fragment key={i}>
        {i > 0 ? ' · ' : null}
        {part}
      </Fragment>
    ))
  }

  return (
    <div className="card block-gap">
      <h3>Guardian</h3>
      <p className="text-sm text-muted">
        {allowRegister
          ? 'Search for an existing guardian and reuse it, or register a new one.'
          : 'Search for an existing guardian and reuse it.'}{' '}
        A guardian may stand for several students, and a student may have
        several guardians. Records are never merged or matched automatically.
      </p>
      {error ? (
        <div className="alert alert-danger" role="alert">
          {error}
        </div>
      ) : null}
      {notice ? <div className="alert alert-success">{notice}</div> : null}

      {selected ? (
        <div className="alert alert-info" role="note">
          <strong>Selected guardian:</strong> {describe(selected)}{' '}
          <button
            className="btn btn-secondary btn-sm"
            type="button"
            disabled={disabled}
            onClick={() => {
              onSelect(null)
              setNotice(null)
            }}
          >
            Clear selection
          </button>
        </div>
      ) : null}

      {canSearch ? (
        <div className="toolbar">
          <input
            className="input"
            aria-label="Guardian search"
            placeholder="Name or phone"
            value={term}
            maxLength={150}
            disabled={disabled || busy}
            onChange={(e) => setTerm(e.target.value)}
          />
          <button
            className="btn btn-secondary"
            type="button"
            disabled={disabled || busy}
            onClick={() => void search()}
          >
            {busy ? 'Searching…' : 'Search guardians'}
          </button>
        </div>
      ) : (
        <p className="text-sm text-muted">
          {permissionDenied('students.view')}
        </p>
      )}

      {results && results.length > 0 ? (
        <ul className="list block-gap">
          {/* Several rows are a valid answer (§18.10 item 1). They are shown
              in the order the server returned them: nothing here ranks,
              scores, groups or collapses them, and none is pre-selected. */}
          {results.map((g) => (
            <li key={g.id} className="row-between">
              <span>{describe(g)}</span>
              <button
                className="btn btn-secondary btn-sm"
                type="button"
                disabled={disabled}
                onClick={() => {
                  onSelect(g)
                  setNotice(`Guardian ${g.full_name} selected`)
                }}
              >
                Use this guardian
              </button>
            </li>
          ))}
        </ul>
      ) : null}

      {canRegister ? (
        <div className="block-gap">
          {showRegister ? (
            <div className="detail-grid">
              <div className="field">
                <label className="label" htmlFor="guardian_full_name">
                  Guardian full name
                </label>
                <input
                  id="guardian_full_name"
                  className="input"
                  style={{ width: '100%' }}
                  maxLength={150}
                  value={draft.full_name}
                  disabled={disabled || busy}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, full_name: e.target.value }))
                  }
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="guardian_full_name_ar">
                  اسم الولي بالعربية
                </label>
                {/* Independent, never derived from the Latin name (P-07). */}
                <input
                  id="guardian_full_name_ar"
                  className="input"
                  style={{ width: '100%' }}
                  dir="rtl"
                  lang="ar"
                  maxLength={150}
                  value={draft.full_name_ar ?? ''}
                  disabled={disabled || busy}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, full_name_ar: e.target.value }))
                  }
                />
              </div>
              <div className="field">
                <label className="label" htmlFor="guardian_full_phone">
                  Guardian phone
                </label>
                <input
                  id="guardian_full_phone"
                  className="input"
                  style={{ width: '100%' }}
                  maxLength={30}
                  value={draft.phone ?? ''}
                  disabled={disabled || busy}
                  onChange={(e) =>
                    setDraft((d) => ({ ...d, phone: e.target.value }))
                  }
                />
              </div>
            </div>
          ) : null}
          <div className="toolbar block-gap">
            {showRegister ? (
              <>
                <button
                  className="btn btn-primary"
                  type="button"
                  disabled={disabled || busy}
                  onClick={() => void register()}
                >
                  {busy ? 'Registering…' : 'Register and select'}
                </button>
                <button
                  className="btn btn-secondary"
                  type="button"
                  disabled={disabled || busy}
                  onClick={() => setShowRegister(false)}
                >
                  Cancel
                </button>
              </>
            ) : (
              <button
                className="btn btn-secondary"
                type="button"
                disabled={disabled}
                onClick={() => {
                  setShowRegister(true)
                  setError(null)
                  setNotice(null)
                }}
              >
                Register a new guardian
              </button>
            )}
          </div>
        </div>
      ) : null}
    </div>
  )
}
