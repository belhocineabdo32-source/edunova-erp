// ASSESSMENT FRONTEND EXPOSURE — browser gate A–N. Credentials env-only.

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

// A/B — Assessments open; academic context available (students seeded)
await login()
await page.click('nav a:has-text("Assessments")')
await page.waitForSelector('text=No assessments', { timeout: 10000 }).catch(() => {})
report.steps.A = { assessmentsOpened: true, emptyState: (await page.locator('text=No assessments').count()) > 0 }
await shot('120-ass-a-empty')
await page.click('nav a:has-text("Students")')
await page.waitForSelector('text=STU-DEMO1', { timeout: 10000 })
report.steps.B = { academicContextAvailable: true }

// C/D — create assessment with a roster
await page.click('nav a:has-text("Assessments")')
await page.click('a:has-text("+ New Assessment")')
await page.waitForSelector('#program_id', { timeout: 10000 })
await page.selectOption('#program_id', { index: 1 })
await page.selectOption('#level_id', { index: 1 })
await page.fill('#scheduled_date', '2026-09-10')
await page.click('input[type="checkbox"] >> nth=0')
await shot('121-ass-c-form')
await page.click('button:has-text("Create assessment")')
await page.waitForSelector('text=SCHEDULED', { timeout: 10000 })
report.steps.C = { created: true }
report.steps.E = { detailOpened: true }
await shot('122-ass-e-detail')

// Start → IN_PROGRESS
await page.click('button:has-text("Start")')
await page.waitForSelector('text=IN_PROGRESS', { timeout: 10000 })
report.steps.F0 = { started: true }
await shot('123-ass-f-start')

// F/G — grade a student
await page.waitForSelector('select#grade_student option:nth-child(2)', { state: 'attached', timeout: 10000 })
await page.selectOption('#grade_student', { index: 1 })
await page.fill('#score', '85.5')
await page.fill('#grade', 'B+')
await page.selectOption('#pass_fail', 'PASS')
await page.fill('#comments', 'Good work')
await page.click('button:has-text("Record result")')
await page.waitForSelector('text=Result recorded', { timeout: 10000 })
await page.waitForSelector('td:has-text("85.5")', { timeout: 10000 })
report.steps.F = { graded: true }
report.steps.G = { resultVerified: '85.5 · B+ · PASS' }
await shot('124-ass-g-graded')

// Complete → COMPLETED
await page.click('button:has-text("Complete")')
await page.waitForSelector('text=COMPLETED', { timeout: 10000 })
report.steps.H0 = { completed: true }
await shot('125-ass-h-completed')

// Publish (final) → PUBLISHED
await page.click('button:has-text("Publish (final)")')
await page.waitForSelector('text=PUBLISHED', { timeout: 10000 })
report.steps.H = { published: true }
await shot('126-ass-h-published')

// I/J/K — reload + re-login + persistence
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Assessments")')
await page.waitForSelector('text=PUBLISHED', { timeout: 10000 })
await page.click('tbody tr:has-text("PUBLISHED") a:has-text("View")')
await page.waitForSelector('td:has-text("85.5")', { timeout: 10000 })
report.steps.I = { reloaded: true }
report.steps.J = { reLoggedIn: true }
report.steps.K = { persistedFromApi: true }
await shot('127-ass-k-persisted')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'assessment-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
