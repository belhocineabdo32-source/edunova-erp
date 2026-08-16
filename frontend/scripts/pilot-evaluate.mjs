// EduNova Frontend Pilot — full browser evaluation (J1–J4, roles, tenant
// isolation). Playwright against the local Vite dev server (127.0.0.1:5173)
// with the dev proxy to FastAPI (127.0.0.1:8000).
//
// Evaluation-only: no code mutation. Evidence → verification/PILOT_BROWSER_EVALUATION/.
// Credentials come from environment variables ONLY — never committed:
//   PILOT_EVAL_EMAIL / PILOT_EVAL_PASSWORD          (School Admin / super_admin)
//   PILOT_EVAL_TEACHER_EMAIL / PILOT_EVAL_TEACHER_PASSWORD  (Teacher role)
//   PILOT_EVAL_TEACHER2_EMAIL / PILOT_EVAL_TEACHER2_PASSWORD (Teacher role, tenant B)

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const creds = {
  admin: { email: process.env.PILOT_EVAL_EMAIL, password: process.env.PILOT_EVAL_PASSWORD },
  schooladmin: { email: process.env.PILOT_EVAL_SA_EMAIL, password: process.env.PILOT_EVAL_SA_PASSWORD },
  teacher: { email: process.env.PILOT_EVAL_TEACHER_EMAIL, password: process.env.PILOT_EVAL_TEACHER_PASSWORD },
  teacher2: { email: process.env.PILOT_EVAL_TEACHER2_EMAIL, password: process.env.PILOT_EVAL_TEACHER2_PASSWORD },
}
for (const [name, c] of Object.entries(creds)) {
  if (!c.email || !c.password) {
    console.error(`Missing env: PILOT_EVAL_${name.toUpperCase()}_EMAIL / _PASSWORD (credentials are never committed).`)
    process.exit(2)
  }
}

const report = {
  startedAt: new Date().toISOString(),
  consoleErrors: [],
  pageErrors: [],
  apiResponses: [],
  journeys: {},
  roles: {},
  tenantIsolation: {},
  screenshots: [],
}

const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })

page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
page.on('response', async (res) => {
  const u = res.url()
  if (!u.startsWith(BASE)) return
  if (u.includes('/api/') || ['/students', '/groups', '/enrollments', '/lessons', '/sessions', '/attendance'].some((p) => u.replace(BASE, '').startsWith(p))) {
    report.apiResponses.push({ url: u.replace(BASE, ''), status: res.status() })
  }
})

const shot = async (name) => {
  const p = join(OUT_DIR, `${name}.png`)
  await page.screenshot({ path: p })
  report.screenshots.push(p)
}

async function login(email, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.fill('#username', email)
  await page.fill('#password', password)
  await page.click('button.btn-primary')
  await page.waitForTimeout(2500)
}

async function navLinks() {
  return page.locator('nav a.nav-link').allInnerTexts()
}

async function logout() {
  const btn = page.locator('button:has-text("Logout")')
  if (await btn.count()) await btn.click()
  await page.waitForTimeout(1200)
}

// ================================================================ J1 (super_admin)
await login(creds.admin.email, creds.admin.password)
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
report.journeys.J1 = { step: 'login', landed: page.url(), reachedDashboard: page.url().includes('/dashboard') }
const adminNav = await navLinks()
report.roles['super_admin nav'] = adminNav
// L-2 evidence: super_admin's enumerated permissions (backend /users/me) lack
// the pilot BC codes, so the nav only offers Dashboard + Students even though
// the backend bypasses checks for super_admin.
report.roles['L-2 super_admin nav evidence'] = {
  items: adminNav,
  groupsHidden: !adminNav.some((s) => s.includes('Groups')),
  lessonsHidden: !adminNav.some((s) => s.includes('Lessons')),
  attendanceHidden: !adminNav.some((s) => s.includes('Attendance')),
}
await shot('10-j1-dashboard')

await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
await page.waitForSelector('text=STU-DEMO2', { timeout: 10000 })
report.journeys.J1.studentsList = { stDEMO1: true, stDEMO2: true }
await shot('11-j1-students-list')

await page.click('tbody tr:has-text("STU-DEMO1") a:has-text("View")')
await page.waitForSelector('text=Demo Student One', { timeout: 10000 })
report.journeys.J1.studentDetail = { name: 'Demo Student One' }
await shot('12-j1-student-detail')
await logout()

// ================================================= J2–J4 (School Admin via nav)
await login(creds.schooladmin.email, creds.schooladmin.password)
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
const saNav = await navLinks()
report.roles['School Admin nav'] = saNav
report.roles['School Admin nav complete'] = ['Dashboard', 'Students', 'Groups', 'Lessons', 'Attendance'].every((i) => saNav.some((s) => s.includes(i)))
await shot('10b-schooladmin-dashboard')
await page.click('nav a:has-text("Groups")')
await page.waitForSelector('text=G-A1', { timeout: 10000 })
const groupStatus = await page.locator('tbody tr:has-text("G-A1") td').nth(2).innerText()
report.journeys.J2 = { groupsList: 'G-A1', groupStatus }
await shot('13-j2-groups-list')

await page.click('tbody tr:has-text("G-A1") a:has-text("View")')
await page.waitForSelector('text=Group A1', { timeout: 10000 })
const detailHasStudent = (await page.locator('text=STU-DEMO1').count()) > 0 || (await page.locator('text=Enrollment').count()) > 0
report.journeys.J2.groupDetail = { name: 'Group A1', studentContext: detailHasStudent }
await shot('14-j2-group-detail')

// ================================================================ J3 (School Admin)
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('tbody tr a:has-text("Open")', { timeout: 10000 })
report.journeys.J3 = { lessonsList: true }
await shot('15-j3-lessons-list')

await page.click('tbody tr a:has-text("Open")')
await page.waitForSelector('button:has-text("Start lesson")', { timeout: 10000 })
report.journeys.J3.initialStatus = await page.locator('h3:has-text("SCHEDULED"), .detail-grid:has-text("SCHEDULED")').count() > 0 ? 'SCHEDULED' : (await page.locator('.badge').first().innerText().catch(() => '?'))
await shot('16-j3-lesson-view')

await page.click('button:has-text("Start lesson")')
await page.waitForSelector('button:has-text("Complete lesson")', { timeout: 10000 })
report.journeys.J3.afterStart = 'IN_PROGRESS (Complete form visible)'
await shot('17-j3-lesson-in-progress')

await page.fill('#topic', 'Algebra Intro')
await page.fill('#materials', 'Chapter 1')
await page.click('button:has-text("Complete lesson")')
await page.waitForSelector('text=COMPLETED', { timeout: 10000 })
report.journeys.J3.afterComplete = 'COMPLETED'
await shot('18-j3-lesson-completed')

// ================================================================ J4 (School Admin)
await page.click('nav a:has-text("Attendance")')
await page.waitForSelector('select#session option:nth-child(2)', { state: 'attached', timeout: 10000 })
report.journeys.J4 = { sessionsLoaded: true }
await shot('19-j4-attendance')

// Pick the ACTIVE enrollment option (value = enrollment id) for reuse.
const enrollmentOption = page.locator('select#enrollment option').nth(1)
const enrollmentId = await enrollmentOption.getAttribute('value')
const enrollmentLabel = await enrollmentOption.innerText()
report.journeys.J4.enrollmentOption = enrollmentLabel

await page.selectOption('select#enrollment', enrollmentId)
await page.selectOption('select#session', { index: 1 })
await page.waitForSelector('text=Acting on enrollment', { timeout: 5000 })
const activeBadgeVisible = (await page.locator('text=ACTIVE').count()) > 0
const recordDisabled = await page.locator('button:has-text("Record attendance")').isDisabled()
report.journeys.J4.actingOnContext = { activeBadgeVisible, recordDisabled }
await shot('20-j4-active-enrollment-context')

await page.selectOption('select#status', 'present')
await page.click('button:has-text("Record attendance")')
await page.waitForSelector('text=Attendance recorded', { timeout: 10000 })
await page.waitForSelector('td:has-text("Present")', { timeout: 10000 })
report.journeys.J4.recorded = { notice: 'Attendance recorded', persistedRow: 'Present' }
await shot('21-j4-attendance-recorded')

// ================================================================ Roles
await logout()

// Teacher: permission-aware navigation + rejected Groups access.
await login(creds.teacher.email, creds.teacher.password)
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
const teacherNav = await navLinks()
const has = (label) => teacherNav.some((s) => s.includes(label))
report.roles.Teacher = {
  nav: teacherNav,
  groupsHidden: !has('Groups'),
  studentsVisible: has('Students'),
  lessonsVisible: has('Lessons'),
  attendanceVisible: has('Attendance'),
}
await shot('22-role-teacher-nav')

// Teacher direct-access attempt via CLIENT-SIDE navigation (full page reload
// would wipe the in-memory JWT by design — ADR-043 forbids token storage).
await page.evaluate(() => {
  window.history.pushState({}, '', '/groups')
  window.dispatchEvent(new PopStateEvent('popstate'))
})
await page.waitForTimeout(2500)
const groupsError = await page.locator('.alert, .error-state').first().innerText().catch(() => '(no error text)')
report.roles.Teacher.groupsDirectAccess = { url: page.url(), errorShown: groupsError }
await shot('23-role-teacher-groups-rejected')

// Teacher attendance fallback (no enrollments.view): manual id input works.
await page.click('nav a:has-text("Attendance")')
await page.waitForSelector('input#enrollment', { timeout: 10000 })
await page.fill('input#enrollment', enrollmentId)
await page.waitForTimeout(1500)
const manualFallback = await page.locator('input#enrollment').inputValue()
report.roles.Teacher.attendanceManualFallback = { enrollmentInput: manualFallback.slice(0, 8) }
await shot('24-role-teacher-attendance-fallback')

await logout()

// ================================================================ Tenant isolation
// teacher2 is a Teacher in tenant B (separate school) — students list must be empty.
await login(creds.teacher2.email, creds.teacher2.password)
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
const teacher2Nav = await navLinks()
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=No students found', { timeout: 10000 }).catch(async () => {
  await page.waitForSelector('text=No students', { timeout: 5000 }).catch(() => {})
})
const emptyStateVisible = (await page.locator('text=No students').count()) > 0
const anyDemoStudents = (await page.locator('text=STU-DEMO').count()) > 0
report.tenantIsolation = {
  role: 'Teacher (tenant B)',
  nav: teacher2Nav,
  studentsEmpty: emptyStateVisible,
  crossTenantStudentsVisible: anyDemoStudents,
  conclusion: emptyStateVisible && !anyDemoStudents ? 'tenant-B user sees no tenant-A data' : 'FAIL — cross-tenant data visible',
}
await shot('25-tenant-isolation')

// ================================================================ finalize
await browser.close()
report.finishedAt = new Date().toISOString()
const summary = { report, verdict: 'RECORDED — see journeys/roles/tenantIsolation' }
writeFileSync(join(OUT_DIR, 'result.json'), JSON.stringify(summary, null, 2))
console.log(JSON.stringify(summary, null, 2))
