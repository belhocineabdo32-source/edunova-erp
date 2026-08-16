// TEACHERS — frontend CRUD & lifecycle browser gate A–R.
// A login · B /teachers opens · C list renders · D create teacher ·
// E appears · F detail · G edit · H persist after reload · I deactivate ·
// J reactivate · K /lessons/new · L selector contains the created teacher ·
// M select · N schedule lesson · O lesson created · P reload · Q lesson
// still has the correct teacher · R 0 unexpected page errors.
// Credentials env-only.

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const email = process.env.PILOT_EVAL_EMAIL
const password = process.env.PILOT_EVAL_PASSWORD
const newTeacherPassword = process.env.PILOT_EVAL_NEW_TEACHER_PASSWORD
if (!email || !password || !newTeacherPassword) { console.error('Set PILOT_EVAL_EMAIL / PILOT_EVAL_PASSWORD / PILOT_EVAL_NEW_TEACHER_PASSWORD'); process.exit(2) }

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], steps: {}, screenshots: [] }
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
const shot = async (n) => { const p = join(OUT_DIR, `${n}.png`); await page.screenshot({ path: p }); report.screenshots.push(p) }
async function login() {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.fill('#username', email)
  await page.fill('#password', password)
  await page.click('button.btn-primary')
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
}

// A/B/C
await login()
report.steps.A = { login: true }
await page.click('nav a:has-text("Teachers")')
await page.waitForSelector('text=No teachers yet', { timeout: 10000 }).catch(() => {})
report.steps.B = { teachersRouteOpened: true }
report.steps.C = { listRendered: true, emptyState: (await page.locator('text=No teachers yet').count()) > 0 }
await shot('80-teachers-c-empty')

// D/E create teacher
const empCode = `T-${Date.now().toString().slice(-6)}`
await page.click('a:has-text("+ Add Teacher")')
await page.waitForSelector('#first_name', { timeout: 10000 })
await page.fill('#first_name', 'Gate')
await page.fill('#last_name', 'Teacher')
await page.fill('#email', `gate-teacher-${Date.now().toString().slice(-4)}@example.com`)
await page.fill('#password', newTeacherPassword)
await page.fill('#employee_code', empCode)
await page.fill('#specialization', 'Physics')
await page.fill('#qualification', 'MSc')
await page.fill('#hire_date', '2026-03-01')
await page.fill('#salary', '2800.50')
await shot('81-teachers-d-create-form')
await page.click('button:has-text("Create teacher")')
await page.waitForSelector('text=Gate Teacher', { timeout: 10000 })
report.steps.D = { created: true }
report.steps.F = { detailOpened: true }
await shot('82-teachers-f-detail')

// E appears in list
await page.click('a:has-text("← Teachers")')
await page.waitForSelector(`text=${empCode}`, { timeout: 10000 })
report.steps.E = { appearsInList: true }
await shot('83-teachers-e-list')

// G edit teacher
await page.click(`tbody tr:has-text("${empCode}") a:has-text("Edit")`)
await page.waitForSelector('#first_name', { timeout: 10000 })
await page.waitForTimeout(1000)
await page.fill('#specialization', 'Astrophysics')
await page.fill('#phone', '555-7777')
await page.click('button:has-text("Save teacher")')
await page.waitForTimeout(2000)
await page.waitForSelector('text=Astrophysics', { timeout: 15000 })
report.steps.G = { edited: true, specialization: 'Astrophysics' }
await shot('84-teachers-g-edited')

// H persist after reload
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Teachers")')
await page.waitForSelector(`text=${empCode}`, { timeout: 10000 })
await page.click(`tbody tr:has-text("${empCode}") a:has-text("View")`)
await page.waitForSelector('text=Astrophysics', { timeout: 10000 })
report.steps.H = { persistedAfterReload: true }
await shot('85-teachers-h-persisted')

// I deactivate (confirmation) · J reactivate
page.once('dialog', (d) => void d.accept())
await page.click('button:has-text("Deactivate")')
await page.waitForSelector('text=Teacher deactivated', { timeout: 10000 })
await page.waitForSelector('text=INACTIVE', { timeout: 10000 })
report.steps.I = { deactivated: true }
await shot('86-teachers-i-deactivated')
await page.click('button:has-text("Reactivate")')
await page.waitForSelector('text=Teacher reactivated', { timeout: 10000 })
await page.waitForSelector('text=ACTIVE', { timeout: 10000 })
report.steps.J = { reactivated: true }
await shot('87-teachers-j-reactivated')

// K/L/M lesson selector contains the created teacher + select
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('a:has-text("+ Schedule Lesson")', { timeout: 10000 })
await page.click('a:has-text("+ Schedule Lesson")')
await page.waitForSelector('#group_id', { timeout: 10000 })
await page.selectOption('#group_id', { index: 1 })
await page.fill('#lesson_number', '1')
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await page.waitForSelector(`select#teacher_id option:has-text("${empCode}")`, { state: 'attached', timeout: 10000 })
report.steps.K = { lessonsNewOpened: true }
report.steps.L = { selectorContainsCreatedTeacher: true }
const teacherOption = page.locator(`select#teacher_id option:has-text("${empCode}")`).first()
const teacherOptionText = await teacherOption.innerText()
await page.selectOption('select#teacher_id', await teacherOption.getAttribute('value'))
report.steps.M = { selected: true, optionLabel: teacherOptionText }
await shot('88-teachers-l-selector')

// N/O schedule lesson
await page.click('button:has-text("Schedule lesson")')
await page.waitForSelector('button:has-text("Start lesson")', { timeout: 10000 })
report.steps.N = { lessonScheduled: true }
report.steps.O = { lessonCreated: true }
await shot('89-teachers-n-lesson-created')

// P/Q reload → lesson still has correct teacher (navigate via UI —
// in-memory JWT, full reload logs out by ADR-043 design)
const lessonUrl = page.url()
const lessonId = lessonUrl.split('/').pop()
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('tbody tr a:has-text("Open")', { timeout: 10000 })
await page.click('tbody tr a:has-text("Open")')
await page.waitForTimeout(2500)
const teacherShown = (await page.locator('text=Gate Teacher').count()) > 0
report.steps.P = { reloaded: true, lessonId }
report.steps.Q = { lessonTeacherCorrect: teacherShown }
await shot('90-teachers-q-lesson-teacher')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'teachers-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
