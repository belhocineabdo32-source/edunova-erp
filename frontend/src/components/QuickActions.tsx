// EduNova Operational UX (UX-01) — permission-gated quick actions menu.
//
// Every entry maps to an EXISTING route and an EXISTING create permission.
// No invented capabilities: if the permission is not held, the action is
// not shown (backend remains authoritative).
//
// ACT-01 — Admission is the SINGLE operational entry point for registering a
// new student. This menu used to offer two parallel ways to start one:
// "New Student" → `/students/new` (a direct `POST /students` that skipped
// placement, the management decision and confirmation) and "New Registration"
// → `/admissions/new`. They are now one entry pointing at Admission.
//
// `/students/new` is NOT deleted — Student management stays available for the
// administrative work it is for, reached from the Students list. What changed
// is which action an operator is offered when their intent is "register a new
// student": that one goes through Admission.

import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

interface QuickAction {
  label: string
  to: string
  permission: string
  icon: string
}

const QUICK_ACTIONS: QuickAction[] = [
  { label: 'New Registration', to: '/admissions/new', permission: 'admission.create', icon: '📋' },
  { label: 'New Teacher', to: '/teachers/new', permission: 'teachers.create', icon: '👩‍🏫' },
  { label: 'New Group', to: '/groups/new', permission: 'groups.create', icon: '🏫' },
  { label: 'Schedule Lesson', to: '/lessons/new', permission: 'teaching.create', icon: '📘' },
  { label: 'New Session', to: '/attendance/sessions/new', permission: 'attendance.create', icon: '✓' },
  { label: 'New Assessment', to: '/assessments/new', permission: 'assessment.create', icon: '📝' },
  { label: 'New Contract', to: '/finance/contracts/new', permission: 'finance.contract_create', icon: '💰' },
  { label: 'New Template', to: '/templates/new', permission: 'template.create', icon: '🖨️' },
]

export default function QuickActions() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const boxRef = useRef<HTMLDivElement>(null)
  const allowed = QUICK_ACTIONS.filter((a) => user?.permissions?.includes(a.permission))

  // Close on outside click.
  useEffect(() => {
    const onMouseDown = (e: MouseEvent) => {
      if (boxRef.current && !boxRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onMouseDown)
    return () => document.removeEventListener('mousedown', onMouseDown)
  }, [])

  if (allowed.length === 0) return null

  return (
    <div className="quick-actions" ref={boxRef}>
      <button
        className="btn btn-primary"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((v) => !v)}
      >
        <span aria-hidden="true">＋</span> New
      </button>
      {open ? (
        <div className="quick-menu card" role="menu" aria-label="Quick actions">
          {allowed.map((a) => (
            <Link
              key={a.to}
              className="quick-menu-item"
              to={a.to}
              role="menuitem"
              onClick={() => setOpen(false)}
            >
              <span aria-hidden="true">{a.icon}</span> {a.label}
            </Link>
          ))}
        </div>
      ) : null}
    </div>
  )
}