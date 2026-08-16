// FINANCE FRONTEND EXPOSURE — browser gate A–R. Credentials env-only.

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

// A/B/C — Finance nav + contracts list (empty first)
await login()
await page.click('nav a:has-text("Finance")')
await page.waitForSelector('text=No contracts', { timeout: 10000 }).catch(() => {})
report.steps.A = { login: true }
report.steps.B = { financeNav: true }
report.steps.C = { contractsList: true, emptyState: (await page.locator('text=No contracts').count()) > 0 }
await shot('130-fin-c-empty')

// D/E — create contract (backend issues the first invoice)
await page.click('a:has-text("+ New Contract")')
await page.waitForSelector('#enrollment_id', { timeout: 10000 })
await page.waitForSelector('select#enrollment_id option:nth-child(2)', { state: 'attached', timeout: 10000 })
await page.selectOption('#enrollment_id', { index: 1 })
await page.fill('#base_amount', '1200.00')
await page.fill('#discount', '100.00')
await page.fill('#fee', '50.00')
await page.fill('#due_date', '2026-10-15')
await shot('131-fin-d-form')
await page.click('button:has-text("Create contract")')
await page.waitForSelector('text=ACTIVE', { timeout: 10000 })
report.steps.D = { contractCreated: true }
report.steps.E = { contractDetail: true }
await page.waitForSelector('text=INV-', { timeout: 10000 })
report.steps.G = { invoiceIssued: true }
await shot('132-fin-e-detail')

// H/I — invoices list + detail
await page.click('a:has-text("← Contracts")')
await page.click('a:has-text("Invoices")')
await page.waitForSelector('text=INV-', { timeout: 10000 })
report.steps.H = { invoicesList: true }
await page.click('tbody tr:has-text("INV-") a:has-text("View")')
await page.waitForSelector('text=PENDING', { timeout: 10000 })
report.steps.I = { invoiceDetail: true }
await shot('133-fin-i-invoice')

// J/K — record payment (full balance → PAID)
await page.fill('#pay_amount', '1150.00')
await page.selectOption('#pay_method', 'BANK_TRANSFER')
await page.fill('#pay_reference', 'GATE-1')
await page.click('button:has-text("Record payment")')
await page.waitForSelector('text=Payment recorded', { timeout: 10000 })
await page.waitForSelector('text=PAID', { timeout: 10000 })
report.steps.J = { paymentsVisible: true }
report.steps.K = { paymentRecorded: true, invoiceStatus: 'PAID' }
await shot('134-fin-k-paid')

// L — record refund (recording only; reason + idempotency key)
await page.fill('#refund_amount', '100.00')
await page.fill('#refund_reason', 'Gate refund')
await page.fill('#refund_key', `idem-${Date.now()}`)
await page.fill('#refund_method', 'BANK_TRANSFER')
await page.click('button:has-text("Record refund")')
await page.waitForSelector('text=Refund recorded', { timeout: 10000 })
await page.waitForSelector('text=RECORDED', { timeout: 10000 })
report.steps.L = { refundRecorded: true }
await shot('135-fin-l-refund')

// M/N/O — full reload + re-login + persistence
await page.reload({ waitUntil: 'networkidle' })
await page.waitForTimeout(1200)
await login()
await page.click('nav a:has-text("Finance")')
await page.click('a:has-text("Invoices")')
await page.waitForSelector('text=PAID', { timeout: 10000 })
await page.click('tbody tr:has-text("INV-") a:has-text("View")')
await page.waitForSelector('text=GATE-1', { timeout: 10000 })
await page.waitForSelector('text=RECORDED', { timeout: 10000 })
report.steps.M = { reloaded: true }
report.steps.N = { reLoggedIn: true }
report.steps.O = { persistedFromApi: true }
await shot('136-fin-o-persisted')

await browser.close()
report.finishedAt = new Date().toISOString()
writeFileSync(join(OUT_DIR, 'finance-result.json'), JSON.stringify(report, null, 2))
console.log(JSON.stringify(report, null, 2))
