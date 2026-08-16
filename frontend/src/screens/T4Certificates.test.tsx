import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import CertificatesList from './CertificatesList'
import CertificateDetail from './CertificateDetail'
import CertificateEligibility from './CertificateEligibility'

// ADR-045 T4 — Certificate UI (evaluate eligibility vs issue vs revoke vs
// reissue are always distinct actions; no QR / attendance / payroll UI).

const CERT = {
  id: 'cert-1', school_id: 't1', achievement_context_type: 'LEVEL_COMPLETION',
  context_ref: 'lvl-1', student_id: 'stu-a', policy_id: 'pol-1',
  certificate_number: 'CERT-000001', lifecycle: 'ISSUED',
  official_document_id: 'doc-1', snapshot_id: 'snap-1',
  reissued_from_id: null, reissued_to_id: null,
  issued_at: '2026-09-01T10:00:00Z', issued_by: 'u1',
  revoked_at: null, revoked_by: null,
  created_at: '2026-09-01T10:00:00Z', updated_at: '2026-09-01T10:00:00Z',
}

const CONFIG = {
  id: 'cfg-1', school_id: 't1', template_id: 'tpl-1', template_version: 1,
  locale: null, numbering_enabled: false, numbering_prefix: 'CERT-', next_sequence: 1,
  eligible_level_ids: ['lvl-1'], active_policy_id: 'pol-1',
}

const POLICY = {
  id: 'pol-1', code: 'level-completion', name: 'Level Completion',
  criteria: [{ type: 'level_eligible' }], is_active: true, version: 1,
}

const PERMS = ['certificate.view', 'certificate.issue', 'certificate.revoke', 'certificate.reissue', 'certificate.download']

function seedBackend(permissions: string[]) {
  const calls: { url: string; init?: RequestInit }[] = []
  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    calls.push({ url: u, init })
    if (u.endsWith('/auth/login')) {
      return { ok: true, status: 200, json: async () => ({ access_token: 'tok', refresh_token: 'rt' }) } as Response
    }
    if (u.endsWith('/users/me')) {
      return { ok: true, status: 200, json: async () => ({ user_id: 'u1', roles: ['School Admin'], permissions, tenant_id: 't1' }) } as Response
    }
    if (u.endsWith('/certificates/config') && init?.method === 'PUT') {
      return { ok: true, status: 200, json: async () => ({ ...CONFIG, numbering_enabled: true, next_sequence: 2 }) } as Response
    }
    if (u.endsWith('/certificates/config')) {
      return { ok: true, status: 200, json: async () => CONFIG } as Response
    }
    if (u.endsWith('/certificates/policies')) {
      return { ok: true, status: 200, json: async () => ([POLICY]) } as Response
    }
    if (u.endsWith('/certificates/eligibility')) {
      return {
        ok: true, status: 200,
        json: async () => ({
          eligible: true,
          policy_id: 'pol-1',
          criteria_results: [
            { type: 'enrollment_status', passed: true, detail: 'enrollment status=completed' },
            { type: 'level_eligible', passed: true, detail: 'level in eligible list' },
          ],
        }),
      } as Response
    }
    if (u.endsWith('/certificates/issue') && init?.method === 'POST') {
      return { ok: true, status: 201, json: async () => CERT } as Response
    }
    if (u.endsWith('/certificates/cert-1/issue')) {
      return { ok: true, status: 200, json: async () => ({ ...CERT, lifecycle: 'ISSUED' }) } as Response
    }
    if (u.endsWith('/certificates/cert-1/revoke')) {
      return { ok: true, status: 200, json: async () => ({ ...CERT, lifecycle: 'REVOKED', revoked_at: '2026-09-02T10:00:00Z' }) } as Response
    }
    if (u.endsWith('/certificates/cert-1/reissue')) {
      return {
        ok: true, status: 200,
        json: async () => ({ ...CERT, id: 'cert-2', certificate_number: 'CERT-000002', lifecycle: 'DRAFT', reissued_from_id: 'cert-1' }),
      } as Response
    }
    if (u.endsWith('/certificates/cert-1/download')) {
      return { ok: true, status: 200, blob: async () => new Blob(['<html>Certificate</html>'], { type: 'text/html' }) } as unknown as Response
    }
    if (u.endsWith('/certificates/cert-1')) {
      return { ok: true, status: 200, json: async () => CERT } as Response
    }
    if (u.endsWith('/certificates')) {
      return { ok: true, status: 200, json: async () => ([CERT]) } as Response
    }
    if (u.endsWith('/templates')) {
      return { ok: true, status: 200, json: async () => ([{ id: 'tpl-1', school_id: 't1', code: 'certificate', name: 'Certificate', is_active: true, created_at: null, updated_at: null }]) } as Response
    }
    return { ok: true, status: 200, json: async () => ({}) } as Response
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return calls
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin@example.com', 'password1')}>login</button>
      {children}
    </div>
  )
}

function renderWithAuth(ui: React.ReactNode, route = '/certificates') {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>
        <Harness>
          <Routes>
            <Route path="/certificates" element={ui} />
            <Route path="/certificates/eligibility" element={ui} />
            <Route path="/certificates/:certificateId" element={ui} />
          </Routes>
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('CertificatesList', () => {
  it('lists certificates and shows configuration form', async () => {
    seedBackend(PERMS)
    renderWithAuth(<CertificatesList />)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('CERT-000001')).toBeTruthy())
    expect(screen.getByText('LEVEL_COMPLETION')).toBeTruthy()
    // config form present with the saved template + policy + eligible levels
    expect(screen.getByLabelText(/Published template/)).toBeTruthy()
    expect(screen.getByText(/Level Completion/)).toBeTruthy()
    expect(screen.getByText(/eligible levels: lvl-1/)).toBeTruthy()
    // action link (no auto-issue — explicit screen)
    expect(screen.getByText('Evaluate Eligibility / Issue')).toBeTruthy()
  })

  it('saves config payload without tenant_id', async () => {
    const calls = seedBackend(PERMS)
    renderWithAuth(<CertificatesList />)
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('CERT-000001')).toBeTruthy())
    fireEvent.click(screen.getByText('Update configuration'))
    await waitFor(() => expect(screen.getByText(/Next sequence: 2/)).toBeTruthy())
    const putCall = calls.find((c) => c.url.endsWith('/certificates/config') && c.init?.method === 'PUT')
    expect(putCall).toBeTruthy()
    const payload = JSON.parse(String(putCall?.init?.body))
    expect(payload).not.toHaveProperty('tenant_id')
    expect(payload).toHaveProperty('template_id', 'tpl-1')
    expect(payload).toHaveProperty('eligible_level_ids')
  })
})

describe('CertificateDetail', () => {
  it('shows lifecycle and distinct actions for an issued certificate', async () => {
    seedBackend(PERMS)
    renderWithAuth(<CertificateDetail />, '/certificates/cert-1')
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Certificate CERT-000001')).toBeTruthy())
    // distinct actions: Download / Revoke / Reissue — Issue hidden (already issued)
    expect(screen.getByText('Download')).toBeTruthy()
    expect(screen.getByText('Revoke')).toBeTruthy()
    expect(screen.getByText('Reissue')).toBeTruthy()
    expect(screen.queryByText('Issue certificate')).toBeNull()
    expect(screen.getByText(/Revoking never deletes/)).toBeTruthy()
  })

  it('revoke then reissue are distinct actions', async () => {
    seedBackend(PERMS)
    renderWithAuth(<CertificateDetail />, '/certificates/cert-1')
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Certificate CERT-000001')).toBeTruthy())
    fireEvent.click(screen.getByText('Revoke'))
    await waitFor(() => expect(screen.getByText('revoked')).toBeTruthy())
    fireEvent.click(screen.getByText('Reissue'))
    await waitFor(() => expect(screen.getByText('Certificate CERT-000002')).toBeTruthy())
    expect(screen.getByText(/Reissued from/)).toBeTruthy()
  })
})

describe('CertificateEligibility', () => {
  it('distinguishes Evaluate Eligibility from Issue Certificate', async () => {
    seedBackend(PERMS)
    renderWithAuth(<CertificateEligibility />, '/certificates/eligibility')
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Evaluate Eligibility / Issue Certificate')).toBeTruthy())
    expect(screen.getByText('Evaluate Eligibility')).toBeTruthy()
    expect(screen.getByText('Issue Certificate')).toBeTruthy()
    // no QR / attendance / payroll UI anywhere
    expect(screen.queryByText(/QR/i)).toBeNull()
    expect(screen.queryByText(/Attendance/i)).toBeNull()
    expect(screen.queryByText(/Payroll/i)).toBeNull()
  })

  it('runs eligibility evaluation and shows criteria results', async () => {
    seedBackend(PERMS)
    renderWithAuth(<CertificateEligibility />, '/certificates/eligibility')
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('Evaluate Eligibility / Issue Certificate')).toBeTruthy())
    fireEvent.change(screen.getByLabelText(/Context reference/), { target: { value: 'lvl-1' } })
    fireEvent.click(screen.getByText('Evaluate Eligibility'))
    await waitFor(() => expect(screen.getByText('ELIGIBLE')).toBeTruthy())
    expect(screen.getByText(/enrollment status=completed/)).toBeTruthy()
  })
})
