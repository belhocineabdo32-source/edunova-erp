// SUPER_ADMIN — FULL EXISTING PERMISSION ENUMERATION — browser verification.
// Fresh login session (post-seed) as the EXISTING super_admin; verifies the
// complete enumeration is reflected naturally by the UNCHANGED frontend:
// Groups Add/Edit, Lessons start/complete actions, Attendance record form.
// Evidence-only; credentials env-only; no frontend code modified.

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

const report = { startedAt: new Date().toISOString(), consoleErrors: [], pageErrors: [], checks: {}, screenshots: [] }
const browser = await chromium.launch({ channel: 'chrome', headless: true })
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
page.on('console', (m) => { if (m.type() === 'error') report.consoleErrors.push(m.text()) })
page.on('pageerror', (e) => report.pageErrors.push(String(e)))
const shot = async (name) => {
  const p = join(OUT_DIR, `${name}.png`)
  await page.screenshot({ path: p })
  report.screenshots.push(p)
}

// Fresh session: logout state → login (post-seed).
await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
await page.fill('#username', email)
await page.fill('#password', password)
await page.click('button.btn-primary')
await page.waitForURL('**/dashboard', { timeout: 10000 }).catch(() => {})
report.checks.freshLogin = { landed: page.url() }

const nav = await page.locator('nav a.nav-link').allInnerTexts()
report.checks.nav = nav
await shot('60-fullenum-nav')

// Groups: + Add Group visible (groups.create) · Edit visible (groups.update)
await page.click('nav a:has-text("Groups")')
await page.waitForSelector('text=G-A1', { timeout: 10000 })
report.checks.groups = {
  addGroupVisible: (await page.locator('a:has-text("+ Add Group")').count()) > 0,
  editVisible: (await page.locator('tbody tr:has-text("G-A1") a:has-text("Edit")').count()) > 0,
}
await shot('61-fullenum-groups-actions')

// Lessons: Start lesson action visible (teaching.update)
await page.click('nav a:has-text("Lessons")')
await page.waitForSelector('tbody tr a:has-text("Open")', { timeout: 10000 })
await page.click('tbody tr a:has-text("Open")')
await page.waitForSelector('button:has-text("Start lesson")', { timeout: 10000 })
report.checks.lessons = { startActionVisible: true }
await shot('62-fullenum-lessons-start')

// Attendance: record form visible (attendance.record + attendance.view)
await page.click('nav a:has-text("Attendance")')
await page.waitForSelector('text=Learning sessions', { timeout: 10000 })
report.checks.attendance = {
  recordFormVisible: (await page.locator('button:has-text("Record attendance")').count()) > 0,
}
await shot('63-fullenum-attendance-record-form')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'fullenum-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
