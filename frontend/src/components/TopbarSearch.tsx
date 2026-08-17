// EduNova Operational UX (UX-01) — global keyboard-first student search.
//
// Search → Context in one step: type a name/code/email/phone in the topbar,
// navigate straight to the student detail. Uses ONLY existing capabilities
// (bounded client-side composition over GET /students — see api/studentSearch).
// Permission-gated on students.view; visibility is UX only — the backend
// remains authoritative.

import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type Student } from '../api/client'
import {
  searchStudents,
  studentDisplayName,
  STUDENT_SEARCH_SCAN_LIMIT,
} from '../api/studentSearch'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from './ui'

const DEBOUNCE_MS = 300
const MAX_RESULTS = 8

type SearchStatus = 'idle' | 'loading' | 'ready' | 'error'

export default function TopbarSearch() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const canSearchStudents = user?.permissions?.includes('students.view') ?? false

  const [query, setQuery] = useState('')
  const [status, setStatus] = useState<SearchStatus>('idle')
  const [error, setError] = useState<string | null>(null)
  const [results, setResults] = useState<Student[]>([])
  const [scanned, setScanned] = useState(0)
  const [truncated, setTruncated] = useState(false)
  const [open, setOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(0)

  const boxRef = useRef<HTMLDivElement>(null)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Debounced client-side search. No request on mount — only after the user
  // pauses typing, so page loads stay cheap and the popover stays lazy.
  useEffect(() => {
    if (!canSearchStudents) return
    if (timerRef.current) clearTimeout(timerRef.current)
    const q = query.trim()
    if (!q) {
      setStatus('idle')
      setResults([])
      setScanned(0)
      setTruncated(false)
      setOpen(false)
      setError(null)
      return
    }
    timerRef.current = setTimeout(async () => {
      setStatus('loading')
      try {
        const res = await searchStudents(api, q)
        setResults(res.matches.slice(0, MAX_RESULTS))
        setScanned(res.scanned)
        setTruncated(res.truncated)
        setStatus('ready')
        setActiveIndex(0)
        setOpen(true)
      } catch (err) {
        setStatus('error')
        setError(err instanceof Error ? err.message : 'Search failed')
        setResults([])
      }
    }, DEBOUNCE_MS)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [query, canSearchStudents])

  // Close the popover when the user clicks anywhere outside.
  useEffect(() => {
    const onMouseDown = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onMouseDown)
    return () => document.removeEventListener('mousedown', onMouseDown)
  }, [])

  if (!canSearchStudents) return null

  const goTo = (studentId: string) => {
    setOpen(false)
    setQuery('')
    setResults([])
    setStatus('idle')
    navigate(`/students/${studentId}`)
  }

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (results.length === 0) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActiveIndex((i) => Math.min(i + 1, results.length - 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActiveIndex((i) => Math.max(i - 1, 0))
    } else if (e.key === 'Enter') {
      const item = results[activeIndex]
      if (item) {
        e.preventDefault()
        goTo(item.id)
      }
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  const showPopover = open && status !== 'idle'

  return (
    <div className="topbar-search" ref={boxRef} role="search">
      <input
        className="input"
        type="search"
        placeholder="Find a student by name, code, email or phone…"
        aria-label="Find a student"
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          if (e.target.value.trim() !== '') setOpen(true)
        }}
        onKeyDown={onKeyDown}
        onFocus={() => {
          if (results.length > 0) setOpen(true)
        }}
      />
      {showPopover ? (
        <div className="search-popover card">
          {status === 'loading' ? (
            <div className="search-popover-message">Searching students…</div>
          ) : null}
          {status === 'error' ? (
            <div className="search-popover-message search-popover-error" role="alert">
              {error ?? 'Search failed'}
            </div>
          ) : null}
          {status === 'ready' && results.length === 0 ? (
            <div className="search-popover-message">
              No students match “{query.trim()}”.
            </div>
          ) : null}
          {status === 'ready' && results.length > 0 ? (
            <>
              <ul className="search-results" role="listbox" aria-label="Student results">
                {results.map((s, i) => (
                  <li
                    key={s.id}
                    role="option"
                    aria-selected={i === activeIndex}
                    className={i === activeIndex ? 'search-result search-result-active' : 'search-result'}
                  >
                    <button
                      type="button"
                      className="search-result-item"
                      onMouseDown={(e) => {
                        e.preventDefault()
                        goTo(s.id)
                      }}
                      onMouseEnter={() => setActiveIndex(i)}
                    >
                      <span className="search-result-name">{studentDisplayName(s)}</span>
                      <span className="text-muted">{s.student_code}</span>
                      <StatusBadge status={s.status} />
                    </button>
                  </li>
                ))}
              </ul>
              <div className="search-popover-footer">
                {results.length} of {scanned} match{scanned === 1 ? '' : 'es'}
                {truncated ? ` · first ${STUDENT_SEARCH_SCAN_LIMIT} scanned — refine to see more` : ''}
                <span className="sep">·</span>
                <span className="text-muted">↑↓ navigate · Enter open · Esc close</span>
              </div>
            </>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}