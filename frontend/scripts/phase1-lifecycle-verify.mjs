// OPERATIONAL PHASE 1 — lifecycle completion browser gate A–T.
// Credentials env-only; evidence-only.

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const email = process.env.PILOT_EVAL_EMAIL
const password = process.env.PILOT_EVAL_PASSWORD
if (!email || !password) { console.error('Set PILOT_EVAL_EMAIL / PILOT_EVAL_PASSWORD'); process.exit(2) }

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], steps: {}, screenshots: [] }
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
page.on('dialog', (d) => void d.accept())
const shot = async (n) => { const p = join(OUT_DIR, `${n}.png`); await page.screenshot({ path: p }); report.screenshots.push(p) }
async function login() {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.fill('#username', email)
  await page.fill('#password', password)
  await page.click('button.btn-primary')
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
}

// A/B
await login()
report.steps.A = { login: true }
report.steps.B = { dashboard: page.url().includes('/dashboard') }

// C/D/E/F — enrollment lifecycle: pause the ACTIVE enrollment, reload, verify PAUSED
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
await page.click('tbody tr:has-text("STU-DEMO1") a:has-text("View")')
await page.waitForSelector('text=ACTIVE', { timeout: 10000 })
report.steps.C = { studentDetail: true }
report.steps.D = { enrollmentVisible: true }
// Ensure the enrollment is ACTIVE first (previous runs may leave PAUSED).
if ((await page.locator('button:has-text("Pause")').count()) === 0) {
  const resumeBtn = page.locator('button:has-text("Resume")').first()
  if ((await resumeBtn.count()) > 0) {
    await resumeBtn.click()
    await page.waitForTimeout(3000)
  }
}
await page.click('button:has-text("Pause")')
await page.waitForSelector('text=PAUSED', { timeout: 10000 })
report.steps.E = { lifecycleAction: 'PAUSE → PAUSED' }
await shot('91-phase1-e-paused')
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
await page.click('tbody tr:has-text("STU-DEMO1") a:has-text("View")')
await page.waitForSelector('text=PAUSED', { timeout: 10000 })
report.steps.F = { persistedAfterReload: true }
await shot('92-phase1-f-persisted')

// G/H/I — group lifecycle: create a fresh group (lands PLANNING) → OPEN
await page.click('nav a:has-text("Groups")')
await page.waitForSelector('a:has-text("+ Add Group")', { timeout: 10000 })
await page.click('a:has-text("+ Add Group")')
await page.waitForSelector('#code', { timeout: 10000 })
const gateGroupCode = `G-LC-${Date.now().toString().slice(-4)}`
await page.fill('#code', gateGroupCode)
await page.fill('#name', 'Lifecycle Group')
await page.selectOption('#subject_id', { index: 1 })
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await page.click('button:has-text("Create group")')
await page.waitForSelector('text=PLANNING', { timeout: 10000 })
report.steps.G = { groupDetail: true, created: gateGroupCode }
await page.click('button:has-text("→ OPEN")')
await page.waitForSelector('text=OPEN', { timeout: 10000 })
report.steps.H = { transition: 'PLANNING → OPEN' }
await shot('93-phase1-h-group-open')
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Groups")')
await page.waitForSelector(`text=${gateGroupCode}`, { timeout: 10000 })
await page.click(`tbody tr:has-text("${gateGroupCode}") a:has-text("View")`)
await page.waitForSelector('text=OPEN', { timeout: 10000 })
report.steps.I = { persistedAfterReload: true }
await shot('94-phase1-i-group-persisted')

// J/K/L/M/N/O — lesson lifecycle: create lesson via UI → postpone → reschedule → change teacher → note
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('a:has-text("+ Schedule Lesson")', { timeout: 10000 })
await page.click('a:has-text("+ Schedule Lesson")')
await page.waitForSelector('#group_id', { timeout: 10000 })
await page.selectOption('#group_id', { index: 1 })
await page.fill('#lesson_number', '1')
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await page.waitForSelector('select#teacher_id option:nth-child(2)', { state: 'attached', timeout: 10000 })
await page.selectOption('#teacher_id', { index: 1 })
await page.click('button:has-text("Schedule lesson")')
await page.waitForSelector('button:has-text("Start lesson")', { timeout: 10000 })
report.steps.J = { lessonsList: true }
report.steps.K = { lessonDetail: true }
await shot('95-phase1-k-lesson')
// L postpone
await page.click('button:has-text("Postpone")')
await page.waitForSelector('text=POSTPONED', { timeout: 10000 })
report.steps.L = { postpone: 'SCHEDULED → POSTPONED' }
await shot('96-phase1-l-postponed')
// M reschedule
await page.fill('input[aria-label="Reschedule date"]', '2026-10-01')
await page.fill('input[aria-label="Reschedule time"]', '2026-10-01T10:00')
await page.click('button:has-text("Reschedule")')
await page.waitForSelector('text=SCHEDULED', { timeout: 10000 })
report.steps.M = { reschedule: 'POSTPONED → SCHEDULED' }
await shot('97-phase1-m-rescheduled')
// N change teacher (to Prof Two)
await page.waitForSelector('select[aria-label="Teacher"] option:has-text("T2")', { state: 'attached', timeout: 10000 })
await page.selectOption('select[aria-label="Teacher"]', { label: 'Prof Two · T2' })
await page.click('button:has-text("Change teacher")')
await page.waitForSelector('text=substitute: Prof Two', { timeout: 10000 })
report.steps.N = { teacherUpdated: 'Prof Two' }
await shot('98-phase1-n-teacher')
// O note
await page.fill('#note', 'Phase-1 lifecycle note')
await page.click('button:has-text("Add note")')
await page.waitForSelector('text=Phase-1 lifecycle note', { timeout: 10000 })
report.steps.O = { noteAdded: true }
await shot('99-phase1-o-note')

// P reload → lesson still shows teacher + note
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('tbody tr a:has-text("Open")', { timeout: 10000 })
await page.click('tbody tr:last-of-type a:has-text("Open")')
await page.waitForTimeout(2000)
const teacherPersisted = (await page.locator('text=Prof Two').count()) > 0
const notePersisted = (await page.locator('text=Phase-1 lifecycle note').count()) > 0
report.steps.P = { reloaded: true, teacherPersisted, notePersisted }
await shot('100-phase1-p-persisted')

// Q academic years — list renders seeded AY2026 + create a new year
await page.click('nav a:has-text("Academic Years")')
await page.waitForSelector('text=Academic Year 2026', { timeout: 10000 })
const ayCode = `AY-CR-${Date.now().toString().slice(-4)}`
await page.click('a:has-text("+ Add Year")')
await page.waitForSelector('#name', { timeout: 10000 })
await page.fill('#name', ayCode)
await page.fill('#start_date', '2027-09-01')
await page.fill('#end_date', '2028-06-30')
await page.click('button:has-text("Create year")')
await page.waitForSelector(`text=${ayCode}`, { timeout: 10000 })
report.steps.Q = { academicYears: true, created: ayCode }
await shot('101-phase1-q-ay')

// R classes — create a class
await page.click('nav a:has-text("Classes")')
await page.waitForSelector('a:has-text("+ Add Class")', { timeout: 10000 })
await page.click('a:has-text("+ Add Class")')
await page.waitForSelector('#code', { timeout: 10000 })
await page.fill('#code', `CLS-${Date.now().toString().slice(-4)}`)
await page.fill('#name', 'Phase1 Class')
await page.fill('#capacity', '25')
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#academic_year_id', { index: 1 })
await page.click('button:has-text("Create class")')
await page.waitForSelector('text=Phase1 Class', { timeout: 10000 })
report.steps.R = { classes: true, created: true }
await shot('102-phase1-r-classes')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'phase1-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
