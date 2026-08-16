import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: '◫', permission: null },
  { to: '/students', label: 'Students', icon: '👥', permission: 'students.view' },
  { to: '/groups', label: 'Groups', icon: '🏫', permission: 'groups.view' },
  { to: '/lessons', label: 'Lessons', icon: '📘', permission: 'teaching.view' },
  { to: '/attendance', label: 'Attendance', icon: '✓', permission: 'attendance.view' },
  { to: '/teachers', label: 'Teachers', icon: '👩🏫', permission: 'teachers.view' },
  { to: '/academic-years', label: 'Academic Years', icon: '📅', permission: 'academic_years.view' },
  { to: '/classes', label: 'Classes', icon: '🏷️', permission: 'classes.view' },
  { to: '/subjects', label: 'Subjects', icon: '📚', permission: 'subjects.view' },
  { to: '/programs', label: 'Programs', icon: '🎓', permission: 'programs.view' },
  { to: '/templates', label: 'Templates', icon: '🖨️', permission: 'template.view' },
  { to: '/reports', label: 'Reports', icon: '📊', permission: 'report.view' },
  { to: '/operational-forms', label: 'Operational Forms', icon: '📄', permission: 'operational_form.view' },
  { to: '/documents', label: 'Documents', icon: '📜', permission: 'document.view' },
  { to: '/receipts', label: 'Receipts', icon: '🧾', permission: 'receipt.view' },
  { to: '/certificates', label: 'Certificates', icon: '🎓', permission: 'certificate.view' },
  { to: '/admissions', label: 'Admissions', icon: '📋', permission: 'admission.view' },
  { to: '/assessments', label: 'Assessments', icon: '📝', permission: 'assessment.view' },
  { to: '/finance/contracts', label: 'Finance', icon: '💰', permission: 'finance.contract_view' },
]

export default function AppShell() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const visibleItems = NAV_ITEMS.filter(
    (item) => item.permission === null || (user?.permissions?.includes(item.permission) ?? false),
  )

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">E</span>
          <span className="brand-text">EduNova</span>
        </div>
        <nav role="navigation" aria-label="Main">
          <div className="nav-section-title">Main</div>
          {visibleItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <span aria-hidden="true">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div>{/* page title injected by routes */}</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <span style={{ fontSize: '0.875rem', color: 'var(--color-text-muted)' }}>
              {user?.username ?? '—'}
              {user?.tenant_id ? ` · ${user.tenant_id}` : ''}
            </span>
            <button className="btn btn-secondary" onClick={handleLogout}>
              Logout
            </button>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
