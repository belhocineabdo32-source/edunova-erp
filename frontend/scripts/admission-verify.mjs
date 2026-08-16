// ADMISSION FRONTEND EXPOSURE — browser gate A–N. Credentials env-only.

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const admin = { email: process.env.PILOT_EVAL_EMAIL, password: process.env.PILOT_EVAL_PASSWORD }
const teacher = { email: process.env.PILOT_EVAL_TEACHER_EMAIL, password: process.env.PILOT_EVAL_TEACHER_PASSWORD }
for (const [n, c] of Object.entries({ admin, teacher })) {
  if (!c.email || !c.password) { console.error(`Missing env for ${n}`); process.exit(2) }
}

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], steps: {}, screenshots: [] }
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
page.on('dialog', (d) => void d.accept())
const shot = async (n) => { const p = join(OUT_DIR, `${n}.png`); await page.screenshot({ path: p }); report.screenshots.push(p) }
async function login(email, password) {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.fill('#username', email)
  await page.fill('#password', password)
  await page.click('button.btn-primary')
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
}
async function logout() {
  const b = page.locator('button:has-text("Logout")')
  if (await b.count()) await b.click()
  await page.waitForTimeout(1200)
}

// A/B — Admissions UI + existing student
await login(admin.email, admin.password)
await page.click('nav a:has-text("Admissions")')
await page.waitForSelector('text=No admission requests', { timeout: 10000 }).catch(() => {})
report.steps.A = { admissionsOpened: true, emptyState: (await page.locator('text=No admission requests').count()) > 0 }
await shot('110-adm-a-empty')

await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
report.steps.B = { studentVisible: true }

// C — create Admission from StudentDetail (student pre-filled)
await page.click('tbody tr:has-text("STU-DEMO1") a:has-text("View")')
await page.waitForSelector('a:has-text("+ New Admission")', { timeout: 10000 })
await page.click('a:has-text("+ New Admission")')
await page.waitForSelector('#first_name', { timeout: 10000 })
await page.waitForTimeout(1000)
const prefilledFirst = await page.inputValue('#first_name')
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await shot('111-adm-c-form')
await page.click('button:has-text("Create admission")')
await page.waitForSelector('text=NEW', { timeout: 10000 })
report.steps.C = { created: true, prefilledFirst }
report.steps.E = { detailOpened: true }
await shot('112-adm-e-detail')

// H — Enroll action using the existing enrollment (NEW → ENROLLED)
await page.waitForSelector('select[aria-label="Enrollment"] option:nth-child(2)', { state: 'attached', timeout: 10000 })
await page.selectOption('select[aria-label="Enrollment"]', { index: 1 })
await page.click('button:has-text("Enroll (final)")')
await page.waitForSelector('text=ENROLLED', { timeout: 10000 })
report.steps.H = { enrolled: true }
await shot('113-adm-h-enrolled')

// D — appears in list
await page.click('a:has-text("← Admissions")')
await page.waitForSelector('text=Demo Student One', { timeout: 10000 })
await page.waitForSelector('text=ENROLLED', { timeout: 10000 })
report.steps.D = { appearsInList: true }
await shot('114-adm-d-list')

// F/G — second admission → Cancel lifecycle
await page.click('a:has-text("+ New Admission")')
await page.waitForSelector('#first_name', { timeout: 10000 })
await page.fill('#first_name', 'Cancel')
await page.fill('#last_name', 'Applicant')
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await page.click('button:has-text("Create admission")')
await page.waitForSelector('text=NEW', { timeout: 10000 })
await page.click('button:has-text("Cancel admission")')
await page.waitForSelector('text=CANCELLED', { timeout: 10000 })
report.steps.F = { cancelled: true }
report.steps.G = { stateVerified: 'CANCELLED' }
await shot('115-adm-g-cancelled')

// I/J/K — reload + re-login + persistence
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login(admin.email, admin.password)
await page.click('nav a:has-text("Admissions")')
await page.waitForSelector('text=ENROLLED', { timeout: 10000 })
await page.waitForSelector('text=CANCELLED', { timeout: 10000 })
report.steps.I = { reloaded: true }
report.steps.J = { reLoggedIn: true }
report.steps.K = { persistedFromApi: true }
await shot('116-adm-k-persisted')

// L/M — restricted role: Teacher has no Admissions nav + direct access rejected
await logout()
await login(teacher.email, teacher.password)
const teacherNav = await page.locator('nav a.nav-link').allInnerTexts()
const hasAdmissions = teacherNav.some((s) => s.includes('Admissions'))
await page.evaluate(() => {
  window.history.pushState({}, '', '/admissions')
  window.dispatchEvent(new PopStateEvent('popstate'))
})
await page.waitForTimeout(2500)
const rejected = (await page.locator('.alert, .error-state').first().innerText().catch(() => '(none)')).includes('403')
report.steps.L = { teacherNavHasAdmissions: hasAdmissions }
report.steps.M = { directAccessRejectedWith403: rejected }
await shot('117-adm-m-teacher-gated')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'admission-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
