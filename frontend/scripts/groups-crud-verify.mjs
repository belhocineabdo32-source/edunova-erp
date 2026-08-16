// Operational CRUD Phase 1 · Sprint 2 — Groups CRUD browser gate A–K.
// A open /groups · B G-A1 visible · C create demo group via UI ·
// D appears in list · E open detail · F edit a field · G save ·
// H reload browser · I persisted value from PostgreSQL · J permission
// gating (controls hidden without permission) · K 0 page errors.
// Runs as School Admin (groups.create/update + reference permissions);
// the J gate runs as Teacher (no groups permissions). Credentials env-only.

import { chromium } from 'playwright'
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const BASE = 'http://127.0.0.1:5173'
const OUT_DIR = join(dirname(fileURLToPath(import.meta.url)), '..', '..', 'verification', 'PILOT_BROWSER_EVALUATION')
mkdirSync(OUT_DIR, { recursive: true })

const sa = { email: process.env.PILOT_EVAL_SA_EMAIL, password: process.env.PILOT_EVAL_SA_PASSWORD }
const teacher = { email: process.env.PILOT_EVAL_TEACHER_EMAIL, password: process.env.PILOT_EVAL_TEACHER_PASSWORD }
for (const [name, c] of Object.entries({ sa, teacher })) {
  if (!c.email || !c.password) {
    console.error(`Missing env for ${name} (credentials are never committed).`)
    process.exit(2)
  }
}

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], steps: {}, screenshots: [] }
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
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
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
}
async function logout() {
  const btn = page.locator('button:has-text("Logout")')
  if (await btn.count()) await btn.click()
  await page.waitForTimeout(1200)
}

// A. open /groups — B. G-A1 visible
await login(sa.email, sa.password)
await page.click('nav a:has-text("Groups")')
await page.waitForSelector('text=G-A1', { timeout: 10000 })
report.steps.A = { openGroups: true }
report.steps.B = { G1Visible: true }
await shot('50-crud2-a-groups-list')

// C. create a demo group via the UI
const code = `G-CRUD2-${Date.now().toString().slice(-4)}`
await page.click('a:has-text("+ Add Group")')
await page.waitForSelector('#code', { timeout: 10000 })
await page.fill('#code', code)
await page.fill('#name', 'Crud Group Two')
await page.fill('#branch', 'Downtown')
await page.fill('#min_capacity', '2')
await page.fill('#max_capacity', '28')
await page.selectOption('#subject_id', { index: 1 })
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await shot('51-crud2-c-create-form')
await page.click('button:has-text("Create group")')
await page.waitForSelector('text=Crud Group Two', { timeout: 10000 })
report.steps.C = { created: true, code }
report.steps.E = { detailOpened: true }
await shot('52-crud2-e-detail')

// D. appears in the list
await page.click('a:has-text("← Groups")')
await page.waitForSelector(`text=${code}`, { timeout: 10000 })
report.steps.D = { appearsInList: true }
await shot('53-crud2-d-list-contains')

// F/G. edit name + branch, save
await page.click(`tbody tr:has-text("${code}") a:has-text("Edit")`)
await page.waitForSelector('#name', { timeout: 10000 })
const prefill = await page.inputValue('#name')
await page.fill('#name', 'Crud Group Two Edited')
await page.fill('#branch', 'Uptown')
await page.selectOption('#status', 'OPEN')
await shot('54-crud2-f-edit-form')
await page.click('button:has-text("Save group")')
await page.waitForSelector('text=Crud Group Two Edited', { timeout: 10000 })
report.steps.FG = { prefill, saved: true, status: 'OPEN' }
await shot('55-crud2-g-saved')

// H/I. full browser reload (in-memory JWT logs out by ADR-043 design) →
// re-login → list → detail → persisted value.
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login(sa.email, sa.password)
await page.click('nav a:has-text("Groups")')
await page.waitForSelector(`text=${code}`, { timeout: 10000 })
await page.click(`tbody tr:has-text("${code}") a:has-text("View")`)
await page.waitForSelector('text=Crud Group Two Edited', { timeout: 10000 })
const branchShown = (await page.locator('text=Uptown').count()) > 0
report.steps.H = { reloaded: true, reLoggedIn: true }
report.steps.I = { persistedFromPostgres: 'Crud Group Two Edited', branch: 'Uptown', branchShown }
await shot('56-crud2-i-persisted-after-reload')

// J. permission gating: Teacher sees no create/edit affordances
await logout()
await login(teacher.email, teacher.password)
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO', { timeout: 10000 })
// Teacher has no Groups nav item (no groups.view) — attempt client-side nav.
await page.evaluate(() => {
  window.history.pushState({}, '', '/groups')
  window.dispatchEvent(new PopStateEvent('popstate'))
})
await page.waitForTimeout(2500)
const groupsErrorShown = (await page.locator('.alert, .error-state').first().innerText().catch(() => '(none)')).includes('403')
report.steps.J = {
  teacherNavHasGroups: (await page.locator('nav a.nav-link').allInnerTexts()).some((s) => s.includes('Groups')),
  directAccessRejectedWith403: groupsErrorShown,
}
await shot('57-crud2-j-teacher-gated')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'crud2-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
