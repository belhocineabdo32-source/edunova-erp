// Operational CRUD Sprint 1 — Students CRUD browser verification (gate A–I).
// A. open /students  B. create demo student  C. verify appears  D. open it
// E. edit a field  F. save  G. refresh browser  H. verify persisted value
// I. no console/page errors.  Credentials from env only.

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

async function login() {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await page.fill('#username', email)
  await page.fill('#password', password)
  await page.click('button.btn-primary')
  await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
}

// A. open /students
await login()
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
report.steps.A = { openStudents: true }
await shot('40-crud1-a-students-list')

// B. create a demo student
const code = `STU-CRUD-${Date.now().toString().slice(-6)}`
await page.click('a:has-text("+ Add Student")')
await page.waitForSelector('#student_code', { timeout: 10000 })
await page.fill('#student_code', code)
await page.fill('#first_name', 'Crud')
await page.fill('#last_name', 'Demo')
await page.selectOption('#gender', 'FEMALE')
await page.fill('#email', 'crud-demo@example.com')
await page.fill('#phone', '555-0100')
await shot('41-crud1-b-create-form')
await page.click('button:has-text("Create student")')
await page.waitForSelector('text=Crud Demo', { timeout: 10000 })
report.steps.B = { created: true, code }
report.steps.D = { detailOpened: true, name: 'Crud Demo' }
await shot('42-crud1-d-detail')

// C. verify it appears in the list
await page.click('a:has-text("← Students")')
await page.waitForSelector(`text=${code}`, { timeout: 10000 })
report.steps.C = { appearsInList: true }
await shot('43-crud1-c-list-contains')

// D/E/F. open it, edit first name, save
await page.click(`tbody tr:has-text("${code}") a:has-text("Edit")`)
await page.waitForSelector('#first_name', { timeout: 10000 })
const prefill = await page.inputValue('#first_name')
await page.fill('#first_name', 'CrudEdited')
await shot('44-crud1-e-edit-form')
await page.click('button:has-text("Save student")')
await page.waitForSelector('text=CrudEdited Demo', { timeout: 10000 })
report.steps.EF = { prefill, edited: 'CrudEdited', saved: true }
await shot('45-crud1-f-saved')

// G/H. full browser refresh (in-memory JWT logs out by ADR-043 design) →
// re-login → open the student → verify the persisted value.
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1500)
const afterReloadUrl = page.url()
await login()
await page.click('nav a:has-text("Students")')
await page.waitForSelector(`text=${code}`, { timeout: 10000 })
await page.click(`tbody tr:has-text("${code}") a:has-text("View")`)
await page.waitForSelector('text=CrudEdited Demo', { timeout: 10000 })
report.steps.G = { reloaded: true, afterReloadUrl, reLoggedIn: true }
report.steps.H = { persistedValueVerified: 'CrudEdited Demo' }
await shot('46-crud1-h-persisted-after-refresh')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'crud1-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
