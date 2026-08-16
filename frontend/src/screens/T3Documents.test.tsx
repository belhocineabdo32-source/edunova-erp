import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import DocumentsList from './DocumentsList'
import DocumentDetail from './DocumentDetail'

// ADR-045 T3 — generic Official Document foundation UI.

const DOC = {
  id: 'doc-1', school_id: 't1', document_type: 'official_document',
  source_ref: null, snapshot_id: 'snap-1', artifact_storage_key: 'tenant-a/2026/official_document/doc-1',
  sha256: 'a'.repeat(64), mime: 'text/html', size: 71,
  lifecycle: 'GENERATED', retention_class: 'official', retention_policy_ref: null,
  replaces_document_id: null, generated_at: '2026-08-16T10:00:00Z', generated_by: 'u1',
  finalized_at: null, finalized_by: null, created_at: '2026-08-16T10:00:00Z',
}

const SNAPSHOT = {
  id: 'snap-1', school_id: 't1', document_id: 'doc-1',
  template_id: 'tpl-1', template_version: 1,
  template_definition: '<html><body><h1>Sample Document V1</h1></body></html>',
  locale: 'en', asset_versions: {}, parameters: { name: 'Sample Name' },
  source_context: {}, rendering_metadata: {}, generated_at: '2026-08-16T10:00:00Z',
}

const PERMS = ['document.view', 'document.generate', 'document.download']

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
    if (u.endsWith('/documents/doc-1/finalize') && init?.method === 'POST') {
      return { ok: true, status: 200, json: async () => ({ ...DOC, lifecycle: 'FINAL' }) } as Response
    }
    if (u.endsWith('/documents/doc-1/snapshot')) {
      return { ok: true, status: 200, json: async () => SNAPSHOT } as Response
    }
    if (u.endsWith('/documents/doc-1/download')) {
      return { ok: true, status: 200, blob: async () => new Blob(['<html>Sample</html>'], { type: 'text/html' }) } as unknown as Response
    }
    if (u.endsWith('/documents/doc-1')) {
      return { ok: true, status: 200, json: async () => DOC } as Response
    }
    if (u.endsWith('/documents')) {
      return { ok: true, status: 200, json: async () => ([DOC]) } as Response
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

beforeEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('DocumentsList', () => {
  it('lists official documents with integrity metadata and download', async () => {
    seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/documents']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/documents" element={<DocumentsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/doc-1/)).toBeTruthy())
    expect(screen.getByText('official_document')).toBeTruthy()
    expect(screen.getByText('GENERATED')).toBeTruthy()
    expect(screen.getByText(/aaaaaaaaaaaa/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Download' })).toBeTruthy()
  })

  it('hides download without document.download', async () => {
    seedBackend(['document.view'])
    render(
      <MemoryRouter initialEntries={['/documents']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/documents" element={<DocumentsList />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText(/doc-1/)).toBeTruthy())
    expect(screen.queryByRole('button', { name: 'Download' })).toBeNull()
  })
})

describe('DocumentDetail', () => {
  it('shows integrity/retention metadata + historical snapshot + finalize', async () => {
    seedBackend(PERMS)
    render(
      <MemoryRouter initialEntries={['/documents/doc-1']}>
        <AuthProvider>
          <Harness>
            <Routes>
              <Route path="/documents/:documentId" element={<DocumentDetail />} />
            </Routes>
          </Harness>
        </AuthProvider>
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByTestId('do-login'))
    await waitFor(() => expect(screen.getByText('SHA-256')).toBeTruthy())
    expect(screen.getByText('official')).toBeTruthy()
    expect(screen.getByText('Template v1 · locale en')).toBeTruthy()
    // finalize
    window.confirm = vi.fn(() => true)
    fireEvent.click(screen.getByRole('button', { name: 'Finalize' }))
    await waitFor(() => expect(screen.getByText('FINAL')).toBeTruthy())
  })
})
