import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useEffect, useState } from 'react'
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

// Grouped navigation (UX-01): every module stays reachable, but items are
// organized around the work users do instead of one flat module list.
// Labels/icons/permissions are unchanged — this is presentation only.
const NAV_SECTIONS: NavSection[] = [
  {
    title: 'Overview',
    items: [{ to: '/dashboard', label: 'Dashboard', icon: '◫', permission: null }],
  },
  {
    title: 'People',
    items: [
      { to: '/students', label: 'Students', icon: '👥', permission: 'students.view' },
      { to: '/admissions', label: 'Admissions', icon: '📋', permission: 'admission.view' },
      { to: '/teachers', label: 'Teachers', icon: '👩🏫', permission: 'teachers.view' },
    ],
  },
  {
    title: 'Operations',
    items: [
      {
        to: '/reception',
        label: 'Reception',
        icon: '🛎️',
        // Shown to anyone with any reception-relevant operational capability.
        permissions: ['students.view', 'enrollments.view', 'admission.view', 'attendance.view', 'teaching.view', 'finance.contract_view', 'finance.payment_view'],
      },
      { to: '/groups', label: 'Groups', icon: '🏫', permission: 'groups.view' },
      { to: '/lessons', label: 'Lessons', icon: '📘', permission: 'teaching.view' },
      { to: '/attendance', label: 'Attendance', icon: '✓', permission: 'attendance.view' },
      { to: '/assessments', label: 'Assessments', icon: '📝', permission: 'assessment.view' },
      { to: '/finance/contracts', label: 'Finance', icon: '💰', permission: 'finance.contract_view' },
    ],
  },
  {
    title: 'Academics',
    items: [
      { to: '/academic-years', label: 'Academic Years', icon: '📅', permission: 'academic_years.view' },
      { to: '/classes', label: 'Classes', icon: '🏷️', permission: 'classes.view' },
      { to: '/subjects', label: 'Subjects', icon: '📚', permission: 'subjects.view' },
      { to: '/programs', label: 'Programs', icon: '🎓', permission: 'programs.view' },
    ],
  },
  {
    title: 'Documents & Reports',
    items: [
      { to: '/templates', label: 'Templates', icon: '🖨️', permission: 'template.view' },
      { to: '/reports', label: 'Reports', icon: '📊', permission: 'report.view' },
      { to: '/operational-forms', label: 'Operational Forms', icon: '📄', permission: 'operational_form.view' },
      { to: '/documents', label: 'Documents', icon: '📜', permission: 'document.view' },
      { to: '/receipts', label: 'Receipts', icon: '🧾', permission: 'receipt.view' },
      { to: '/certificates', label: 'Certificates', icon: '🎓', permission: 'certificate.view' },
    ],
  },
  {
    title: 'Administration',
    items: [
      { to: '/identity/users', label: 'Identity · Users', icon: '🛡️', permission: null, systemRole: 'super_admin' },
      { to: '/identity/roles', label: 'Identity · Roles', icon: '🎖️', permission: null, systemRole: 'super_admin' },
      { to: '/identity/permissions', label: 'Identity · Permissions', icon: '🔐', permission: null, systemRole: 'super_admin' },
    ],
  },
]

// Topbar tenant switcher — lazy: memberships are fetched from the existing
// GET /api/v1/tenants on first open (never on mount), switching goes through
// the backend POST /api/v1/tenants/switch (never a frontend-only filter).
function TenantSwitcher() {
  const { user, switchTenant } = useAuth()
  const [open, setOpen] = useState(false)
  const [memberships, setMemberships] = useState<TenantMembership[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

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
    <div style={{ position: 'relative' }}>
      <button className="btn btn-secondary" disabled={busy} onClick={() => setOpen((v) => !v)}>
        Tenant: {user?.tenant_id ?? '—'} {busy ? '…' : '⇄'}
      </button>
      {open ? (
        <div className="card" style={{ position: 'absolute', right: 0, top: '110%', zIndex: 10, minWidth: 240, padding: 8 }}>
          {error ? <div className="text-muted" style={{ color: 'var(--color-danger, #b00)' }}>{error}</div> : null}
          {memberships === null && !error ? <div className="text-muted">Loading tenants…</div> : null}
          {memberships && memberships.length === 0 ? <div className="text-muted">No tenant memberships</div> : null}
          {(memberships ?? []).map((m) => (
            <button
              key={m.tenant_id}
              className="btn btn-secondary"
              style={{ display: 'block', width: '100%', marginTop: 4, textAlign: 'left' }}
              disabled={busy}
              onClick={() => void pick(m.tenant_id)}
            >
              {m.tenant_id === (user?.tenant_id ?? null) ? '✓ ' : ''}{m.tenant_id}
              {m.role_names.length > 0 ? <span className="text-muted"> · {m.role_names.join(', ')}</span> : null}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  )
}

export default function AppShell() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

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
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">E</span>
          <span className="brand-text">EduNova</span>
        </div>
        <nav role="navigation" aria-label="Main">
          {visibleSections.map((section) => (
            <div key={section.title}>
              <div className="nav-section-title">{section.title}</div>
              {section.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
                >
                  <span aria-hidden="true">{item.icon}</span>
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">{/* page title injected by routes */}</div>
          <div className="topbar-center">
            <TopbarSearch />
          </div>
          <div className="topbar-actions" style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: '0.875rem', color: 'var(--color-text-muted)' }}>
              {user?.username ?? '—'}
              {user?.tenant_id ? ` · ${user.tenant_id}` : ''}
            </span>
            <QuickActions />
            <TenantSwitcher />
            <button className="btn btn-secondary" onClick={handleLogout}>
              Logout
            </button>
          </div>
        </header>
        {/* Keyed by active tenant: a successful tenant switch remounts the
            current screen so tenant-sensitive data is refetched with the new
            token/claims — switching is never a frontend-only filter. */}
        <main className="content" key={user?.tenant_id ?? 'no-tenant'}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
