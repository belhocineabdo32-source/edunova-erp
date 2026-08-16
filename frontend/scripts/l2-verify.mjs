// L-2 browser verification (Board Decision OPTION A / PASS gate C4).
// Signs in as the EXISTING super_admin and verifies the permission-aware
// navigation now exposes all five pilot items and that J1–J4 routes remain
// functional. Evidence-only; credentials from env.

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const email = process.env.PILOT_EVAL_EMAIL
const password = process.env.PILOT_EVAL_PASSWORD
if (!email || !password) {
  console.error('Set PILOT_EVAL_EMAIL / PILOT_EVAL_PASSWORD (credentials are never committed).')
  process.exit(2)
}

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], nav: {}, journeys: {}, screenshots: [] }

const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))

const shot = async (name) => {
  const p = join(OUT_DIR, `${name}.png`)
  await page.screenshot({ path: p })
  report.screenshots.push(p)
}

// ---- login as super_admin
await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
await page.fill('#username', email)
await page.fill('#password', password)
await page.click('button.btn-primary')
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
report.login = { landed: page.url(), reachedDashboard: page.url().includes('/dashboard') }

const nav = await page.locator('nav a.nav-link').allInnerTexts()
const has = (label) => nav.some((s) => s.includes(label))
report.nav = {
  items: nav,
  dashboard: has('Dashboard'),
  students: has('Students'),
  groups: has('Groups'),
  lessons: has('Lessons'),
  attendance: has('Attendance'),
  allFive: ['Dashboard', 'Students', 'Groups', 'Lessons', 'Attendance'].every(has),
}
await shot('30-l2-super-admin-nav')

// ---- J1: Students
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
report.journeys.J1 = { studentsList: true }
await shot('31-l2-j1-students')

// ---- J2: Groups
await page.click('nav a:has-text("Groups")')
await page.waitForSelector('text=G-A1', { timeout: 10000 })
report.journeys.J2 = { groupsList: true }
await shot('32-l2-j2-groups')

// ---- J3: Lessons (list + view render; actions gated by teaching.update which
// is NOT part of the Board-authorized C2 set — permission-consistent UI)
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('tbody tr a:has-text("Open")', { timeout: 10000 })
await page.click('tbody tr a:has-text("Open")')
await page.waitForSelector('text=SCHEDULED', { timeout: 10000 })
const startVisible = (await page.locator('button:has-text("Start lesson")').count()) > 0
report.journeys.J3 = {
  listRendered: true,
  viewRendered: true,
  status: 'SCHEDULED',
  startActionVisible: startVisible,
  note: 'Start/Complete actions gated by teaching.update (not in the authorized C2 set) — permission-consistent; actions verified end-to-end in the H-4 browser run as School Admin.',
}
await shot('33-l2-j3-lesson-view')

// ---- J4: Attendance (sessions render; record gated by attendance.record which
// is NOT part of the Board-authorized C2 set — permission-consistent UI)
await page.click('nav a:has-text("Attendance")')
await page.waitForSelector('text=Learning sessions', { timeout: 10000 })
await page.waitForSelector('text=R1', { timeout: 10000 })
const recordFormVisible = (await page.locator('text=Record attendance').count()) > 0
report.journeys.J4 = {
  sessionsRendered: true,
  recordFormVisible,
  note: 'Record form gated by attendance.record (not in the authorized C2 set) — permission-consistent; recording verified end-to-end in the H-4 browser run as School Admin.',
}
await shot('34-l2-j4-attendance')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'l2-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
