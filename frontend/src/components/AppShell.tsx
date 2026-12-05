import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useEffect, useRef, useState } from 'react'
import { api, type CurrentUser, type TenantMembership } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import QuickActions from './QuickActions'
import TopbarSearch from './TopbarSearch'

interface NavItem {
  to: string
  label: string
  icon: string
  permission?: string | null
  // Any-of gate (UX-03 Reception): the item is visible if the user holds any
  // of these permissions. Backend remains authoritative — this is UX only.
  permissions?: string[]
  // Identity-plane administration is gated by the EXISTING super_admin
  // system role claim (no permission code exists for it — none invented).
  systemRole?: string
}

interface NavSection {
  title: string
  items: NavItem[]
}

// D1 — UX V2 Navigation (8 zones, workflow-first).
// - Academic structures (Subjects/Programs/Curricula/Levels/Scopes/Books) NOT in primary nav;
//   they live inside Academic Catalog (Academics section). Their routes remain reachable directly.
// - Lessons stays accessible via direct route but is secondary/contextual (not a primary nav item).
// - Reception is the daily cockpit (any-of gate). Backend remains authoritative.
const NAV_SECTIONS: NavSection[] = [
  {
    title: 'Overview',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: '◫', permission: null },
      {
        to: '/reception',
        label: 'Reception',
        icon: '🛎️',
        permissions: ['students.view', 'enrollments.view', 'admission.view', 'attendance.view', 'teaching.view', 'finance.contract_view', 'finance.payment_view'],
      },
    ],
  },
  {
    title: 'People',
    items: [
      { to: '/students', label: 'Students', icon: '👥', permission: 'students.view' },
      // ACT-26/27 (ADR-037 §18.9): the guardian surface carries no permission
      // family of its own — students.view is the ratified gate.
      { to: '/guardians', label: 'Guardians', icon: '👪', permission: 'students.view' },
      { to: '/teachers', label: 'Teachers', icon: '👩🏫', permission: 'teachers.view' },
    ],
  },
  {
    title: 'Registration',
    items: [
      // ACT-01 — Admission is the SINGLE operational entry point for
      // registering a new student, so "New Admission" starts an Admission
      // request. It used to open the registration wizard at `/intake/new`,
      // which POSTed straight to `/students` and bypassed placement, the
      // management decision and confirmation entirely. The permission moves
      // with the destination: the screen behind this link needs
      // `admission.create`, not `students.create`. X-DP-06 item 2 aligns the
      // label with what the destination actually does.
      { to: '/admissions/new', label: 'New Admission', icon: '✨', permission: 'admission.create' },
      { to: '/admissions', label: 'Admissions', icon: '📋', permission: 'admission.view' },
      { to: '/enrollments', label: 'Enrollments', icon: '🎟️', permission: 'enrollments.view' },
    ],
  },
  {
    title: 'Operations',
    items: [
      { to: '/groups', label: 'Groups', icon: '🏫', permission: 'groups.view' },
      { to: '/schedule', label: 'Schedule', icon: '📅', permission: 'teaching.view' },
      { to: '/attendance/workspace', label: 'Attendance', icon: '✓', permission: 'attendance.view' },
    ],
  },
  {
    title: 'Finance',
    items: [
      { to: '/finance/accounts', label: 'Student Accounts', icon: '💳', permission: 'finance.contract_view' },
      { to: '/finance/contracts', label: 'Contracts', icon: '📄', permission: 'finance.contract_view' },
      { to: '/finance/invoices', label: 'Invoices', icon: '🧾', permission: 'finance.invoice_view' },
      { to: '/finance/book-sales', label: 'Book Sales', icon: '📚', permission: 'finance.book_sale_view' },
      { to: '/finance/billing-accounts', label: 'Billing Accounts', icon: '🏦', permission: 'finance.billing_account_view' },
      { to: '/receipts', label: 'Receipts', icon: '🧾', permission: 'receipt.view' },
    ],
  },
  {
    title: 'Academics',
    items: [
      { to: '/academics/catalog', label: 'Academic Catalog', icon: '🗂️', permission: 'programs.view' },
      { to: '/assessments', label: 'Assessments', icon: '📝', permission: 'assessment.view' },
      { to: '/students', label: 'Student Progress', icon: '📈', permission: 'students.view' },
    ],
  },
  {
    title: 'Paper',
    items: [
      { to: '/templates', label: 'Templates', icon: '🖨️', permission: 'template.view' },
      { to: '/reports', label: 'Reports', icon: '📊', permission: 'report.view' },
      { to: '/documents', label: 'Documents', icon: '📜', permission: 'document.view' },
      { to: '/certificates', label: 'Certificates', icon: '🎓', permission: 'certificate.view' },
      // X-DP-06 (2026-12-04): the routes existed but nothing in the shell
      // pointed at them, so the feature was effectively buried. The gate is the
      // permission the backend already enforces — no new code is invented.
      { to: '/operational-forms', label: 'Operational Forms', icon: '📋', permission: 'operational_form.view' },
    ],
  },
  {
    title: 'Administration',
    items: [
      { to: '/academic-years', label: 'Academic Years', icon: '📅', permission: 'academic_years.view' },
      { to: '/classes', label: 'Classes', icon: '🏷️', permission: 'classes.view' },
      { to: '/identity/users', label: 'Identity · Users', icon: '🛡️', permission: null, systemRole: 'super_admin' },
      { to: '/identity/roles', label: 'Identity · Roles', icon: '🎖️', permission: null, systemRole: 'super_admin' },
      { to: '/identity/permissions', label: 'Identity · Permissions', icon: '🔐', permission: null, systemRole: 'super_admin' },
    ],
  },
]

// Topbar tenant switcher (FRONTEND V2 §3 — a persistent workspace/tenant chip
// in the topbar, not a menu item buried behind another click). Behaviour is
// unchanged: memberships are fetched from the existing GET /api/v1/tenants on
// first open (never on mount), switching goes through the backend
// POST /api/v1/tenants/switch (never a frontend-only filter). The trigger keeps
// its literal "Tenant: <id>" label and the option rows keep the tenant slug as
// their own direct text — the tenant-switch regression tests pin both (§23).
function TenantSwitcher() {
  const { user, switchTenant } = useAuth()
  const [open, setOpen] = useState(false)
  const [memberships, setMemberships] = useState<TenantMembership[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const wrapRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    const onDown = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('mousedown', onDown)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('mousedown', onDown)
    }
  }, [open])

  useEffect(() => {
    if (!open || memberships !== null) return
    const load = async () => {
      setError(null)
      const r = await api.get<{ tenants: TenantMembership[] }>('/api/v1/tenants')
      if (!r.ok) {
        setError(r.error?.message ?? 'Failed to load tenants')
        return
      }
      setMemberships(r.data?.tenants ?? [])
    }
    void load()
  }, [open, memberships])

  const pick = async (tenantId: string) => {
    if (tenantId === (user?.tenant_id ?? null)) {
      setOpen(false)
      return
    }
    setBusy(true)
    const r = await switchTenant(tenantId)
    setBusy(false)
    if (!r.ok) {
      // keep the dropdown open so the failure is visible
      setError(r.error ?? 'Tenant switch failed')
      return
    }
    setError(null)
    setOpen(false)
  }

  return (
    <div className="tenant-switcher" ref={wrapRef}>
      <button
        className="tenant-trigger"
        disabled={busy}
        aria-haspopup="true"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
      >
        <span className="tenant-trigger-value">Tenant: {user?.tenant_id ?? '—'}</span>
        <span aria-hidden="true" className="tenant-trigger-glyph">{busy ? '…' : '⇄'}</span>
      </button>
      {open ? (
        <div className="card tenant-panel" role="menu" aria-label="Switch tenant">
          <span className="account-panel-label">Switch tenant</span>
          {error ? <div className="tenant-panel-error text-sm">{error}</div> : null}
          {memberships === null && !error ? <div className="text-muted text-sm">Loading tenants…</div> : null}
          {memberships && memberships.length === 0 ? <div className="text-muted text-sm">No tenant memberships</div> : null}
          {(memberships ?? []).map((m) => (
            <button
              key={m.tenant_id}
              className={`tenant-option${m.tenant_id === (user?.tenant_id ?? null) ? ' is-active' : ''}`}
              disabled={busy}
              onClick={() => void pick(m.tenant_id)}
            >
              {m.tenant_id === (user?.tenant_id ?? null) ? '✓ ' : ''}{m.tenant_id}
              {m.role_names.length > 0 ? <span className="tenant-option-roles"> · {m.role_names.join(', ')}</span> : null}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  )
}

// Panel body — split out so it only mounts once the menu is actually opened.
function AccountPanel({
  username,
  roles,
  tenantId,
}: {
  username: string
  roles: string[]
  tenantId: string | null
}) {
  return (
    <div className="card account-panel" role="menu" aria-label="Account">
      <div className="account-panel-head">
        <div style={{ fontWeight: 600 }}>{username}</div>
        <div className="text-muted text-xs">{tenantId ? `Tenant ${tenantId}` : 'No tenant'}</div>
      </div>
      {roles.length > 0 ? (
        <div className="account-panel-section">
          <span className="account-panel-label">Roles</span>
          <div className="row" style={{ gap: 'var(--space-1)' }}>
            {roles.map((r) => (
              <span key={r} className="badge badge-neutral">{r}</span>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}

// Monogram initials — the reference shows photo avatars, but no EduNova entity
// carries an image field, so initials are used instead of inventing one (§28).
function initialsOf(name?: string | null): string {
  const clean = (name ?? '').trim()
  if (!clean) return '—'
  const parts = clean.split(/[\s._@-]+/).filter(Boolean)
  if (parts.length === 0) return '—'
  if (parts.length === 1) return parts[0].slice(0, 2)
  return (parts[0][0] ?? '') + (parts[1][0] ?? '')
}

// Topbar account menu (§3 "user/account menu"). Holds the identity claims only.
// No notification bell and no language selector: neither capability exists in
// this backend, and §3/§28 forbid inventing them.
function AccountMenu() {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const wrapRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false)
    }
    const onDown = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('keydown', onKey)
    document.addEventListener('mousedown', onDown)
    return () => {
      document.removeEventListener('keydown', onKey)
      document.removeEventListener('mousedown', onDown)
    }
  }, [open])

  const username = user?.username ?? '—'
  const roles = user?.roles ?? []

  return (
    <div className="account-menu" ref={wrapRef}>
      <button
        className="account-trigger"
        aria-expanded={open}
        aria-haspopup="true"
        onClick={() => setOpen((v) => !v)}
      >
        <span className="avatar" aria-hidden="true">{initialsOf(username)}</span>
        <span className="account-identity">
          <span className="account-name">{username}</span>
          {user?.tenant_id ? <span className="account-meta">{user.tenant_id}</span> : null}
        </span>
        <span aria-hidden="true" className="text-muted text-xs">▾</span>
      </button>
      {open ? <AccountPanel username={username} roles={roles} tenantId={user?.tenant_id ?? null} /> : null}
    </div>
  )
}

export default function AppShell() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  // ONE flag drives both responsive modes, because the CSS reads it twice:
  //  - desktop (>1024px): `is-collapsed` shrinks the sidebar to an icon rail
  //  - tablet/mobile (<=1024px): `is-drawer-open` slides the drawer in
  // Deliberately no window.matchMedia: it is not implemented in jsdom, and the
  // breakpoint belongs in the stylesheet (§19), not duplicated in JS.
  const [navToggled, setNavToggled] = useState(false)

  // Navigating from inside the mobile drawer should dismiss it. Guarded by the
  // same 1024px breakpoint so a desktop user's collapse preference survives a
  // route change.
  useEffect(() => {
    if (typeof window !== 'undefined' && window.innerWidth <= 1024) setNavToggled(false)
  }, [location.pathname])

  useEffect(() => {
    if (!navToggled) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setNavToggled(false)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [navToggled])

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const isVisible = (item: NavItem, u: CurrentUser | null): boolean => {
    if (item.systemRole) return u?.roles?.includes(item.systemRole) ?? false
    if (item.permissions && item.permissions.length > 0) {
      return item.permissions.some((p) => u?.permissions?.includes(p))
    }
    return item.permission == null || (u?.permissions?.includes(item.permission) ?? false)
  }

  const visibleSections = NAV_SECTIONS.map((section) => ({
    title: section.title,
    items: section.items.filter((item) => isVisible(item, user)),
  })).filter((section) => section.items.length > 0)

  return (
    <div className={`app-shell${navToggled ? ' is-collapsed is-drawer-open' : ''}`}>
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <aside className="sidebar" id="app-sidebar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">E</span>
          <span className="brand-text">
            <span className="brand-name">EduNova</span>
            <span className="brand-sub">ERP</span>
          </span>
        </div>
        <nav className="sidebar-nav" aria-label="Main">
          {visibleSections.map((section) => (
            <div className="nav-section" key={section.title}>
              <div className="nav-section-title">{section.title}</div>
              {section.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                >
                  <span className="nav-icon" aria-hidden="true">{item.icon}</span>
                  <span className="nav-label">{item.label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      {navToggled ? (
        <button
          type="button"
          className="shell-backdrop"
          aria-label="Close navigation"
          onClick={() => setNavToggled(false)}
        />
      ) : null}
      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">
            <button
              type="button"
              className="icon-btn"
              aria-label="Toggle navigation"
              aria-controls="app-sidebar"
              onClick={() => setNavToggled((v) => !v)}
            >
              <span aria-hidden="true">☰</span>
            </button>
          </div>
          <div className="topbar-center">
            <TopbarSearch />
          </div>
          <div className="topbar-actions row" style={{ gap: 'var(--space-2)' }}>
            <QuickActions />
            <TenantSwitcher />
            <AccountMenu />
            <button className="btn btn-secondary" onClick={handleLogout}>
              Logout
            </button>
          </div>
        </header>
        {/* Keyed by active tenant: a successful tenant switch remounts the
            current screen so tenant-sensitive data is refetched with the new
            token/claims — switching is never a frontend-only filter. */}
        <main className="content" id="main-content" key={user?.tenant_id ?? 'no-tenant'}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
