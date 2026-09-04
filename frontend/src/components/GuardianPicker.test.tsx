import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { useState } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { AuthProvider, useAuth } from '../auth/AuthContext'
import GuardianPicker from './GuardianPicker'
import type { Guardian } from '../api/client'

// ACT-26 (ADR-037 §18, Amendment A1) — the guardian search-and-reuse picker.
//
// §18.10 item 1 withholds every rule that would let software decide two rows are
// the same person: no uniqueness rule on name or phone, no normalisation, no
// fuzzy match, no MergeGuardians command — and it states that the search "may
// legitimately return several rows". These tests hold that line from the UI side:
// the operator asks for a search, the operator picks a row, and nothing warns,
// scores, ranks, collapses or merges on their behalf.
//
// §18.9 releases zero new permission codes, so the picker rides on students.view
// (search) and students.create (register) — asserted below rather than assumed.

const KARIM: Guardian = {
  id: 'grd-1', school_id: 't1', full_name: 'Karim Benali',
  full_name_ar: 'كريم بن علي', phone: '0661111111',
}
// A second real person who happens to share the name and the phone. §18.5 rules
// this legal, so the picker must show both and refuse to guess.
const KARIM_TWIN: Guardian = {
  id: 'grd-2', school_id: 't1', full_name: 'Karim Benali',
  full_name_ar: null, phone: '0661111111',
}

interface SeedOptions {
  permissions: string[]
  results?: Guardian[]
  failSearch?: boolean
  failRegister?: boolean
  // ACT-27 (ADR-037 §18.10 item 9): the Admission flow mounts the picker with
  // registration switched off, because registering a guardian from inside that
  // flow is undecided. Search-and-reuse is decided, and stays.
  allowRegister?: boolean
}

interface SeedResult {
  calls: Array<{ url: string; method: string; body?: unknown }>
}

function seedBackend(opts: SeedOptions): SeedResult {
  const calls: SeedResult['calls'] = []
  const results = opts.results ?? [KARIM]

  const fetchMock = vi.fn(async (url: RequestInfo, init?: RequestInit) => {
    const u = String(url)
    const method = (init?.method ?? 'GET').toUpperCase()
    calls.push({ url: u, method, body: init?.body ? JSON.parse(String(init.body)) : undefined })

    const ok = (status: number, data: unknown) => ({ ok: status < 400, status, json: async () => data }) as Response
    const fail = (status: number, message: string) => ({
      ok: false, status, json: async () => ({ detail: { code: 'ERROR', message } }),
    }) as Response

    if (u.endsWith('/auth/login')) return ok(200, { access_token: 'tok', refresh_token: 'rt' })
    if (u.endsWith('/users/me')) {
      return ok(200, { user_id: 'u1', username: 'admin', roles: ['School Admin'], permissions: opts.permissions, tenant_id: 't1' })
    }
    if (u.startsWith('/guardians') && method === 'GET') {
      if (opts.failSearch) return fail(500, 'Guardian search failed upstream')
      return ok(200, results)
    }
    if (u === '/guardians' && method === 'POST') {
      if (opts.failRegister) return fail(400, 'Guardian name is required')
      const body = JSON.parse(String(init?.body ?? '{}'))
      return ok(201, { id: 'grd-new', school_id: 't1', ...body })
    }
    return ok(200, {})
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return { calls }
}

/** Identity traffic every render performs; the guardian calls are what matter. */
function guardianCalls(calls: SeedResult['calls']) {
  return calls.filter((c) => c.url.startsWith('/guardians'))
}

function registerCalls(calls: SeedResult['calls']) {
  return calls.filter((c) => c.url === '/guardians' && c.method === 'POST')
}

function Harness({ children }: { children: React.ReactNode }) {
  const { login, isAuthenticated } = useAuth()
  return (
    <div>
      <button data-testid="do-login" onClick={() => void login('admin', 'pw')}>login</button>
      {isAuthenticated ? <div data-testid="authed" /> : null}
      {children}
    </div>
  )
}

/** The picker is controlled: the parent owns the selection, as both call sites do. */
function Host({ onSelect, allowRegister }: { onSelect: (g: Guardian | null) => void; allowRegister?: boolean }) {
  const [selected, setSelected] = useState<Guardian | null>(null)
  return (
    <GuardianPicker
      selected={selected}
      onSelect={(g) => { setSelected(g); onSelect(g) }}
      {...(allowRegister === undefined ? {} : { allowRegister })}
    />
  )
}

async function renderPicker(opts: SeedOptions) {
  const selections: Array<Guardian | null> = []
  const seeded = seedBackend(opts)
  render(
    <MemoryRouter initialEntries={['/']}>
      <AuthProvider>
        <Harness>
          <Host onSelect={(g) => selections.push(g)} allowRegister={opts.allowRegister} />
        </Harness>
      </AuthProvider>
    </MemoryRouter>,
  )
  screen.getByTestId('do-login').click()
  await waitFor(() => expect(screen.getByTestId('authed')).toBeTruthy())
  return { ...seeded, selections }
}

async function searchFor(term: string) {
  fireEvent.change(screen.getByLabelText('Guardian search'), { target: { value: term } })
  fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
}

const FULL = ['students.view', 'students.create', 'students.update']

describe('GuardianPicker — the operator searches, the operator selects', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('issues no request until the operator asks for a search', async () => {
    const res = await renderPicker({ permissions: FULL })
    expect(guardianCalls(res.calls)).toHaveLength(0)

    // Typing is not a search. Neither is leaving the field.
    const input = screen.getByLabelText('Guardian search')
    fireEvent.change(input, { target: { value: 'Ben' } })
    fireEvent.blur(input)
    await waitFor(() => expect(guardianCalls(res.calls)).toHaveLength(0))

    fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
    await waitFor(() => expect(guardianCalls(res.calls)).toHaveLength(1))
    const [call] = guardianCalls(res.calls)
    expect(call.method).toBe('GET')
    expect(call.url.startsWith('/guardians?')).toBe(true)
    const qs = new URLSearchParams(call.url.split('?')[1])
    expect(qs.get('q')).toBe('Ben')
    expect(qs.get('limit')).toBe('50')
  })

  it('refuses an empty term locally instead of asking the server for everything', async () => {
    const res = await renderPicker({ permissions: FULL })
    fireEvent.click(screen.getByRole('button', { name: 'Search guardians' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Enter a name or phone to search for.'))
    expect(guardianCalls(res.calls)).toHaveLength(0)
  })

  it('sends the term as typed — no normalisation, no fuzzing', async () => {
    // §18.10 item 1: no normalisation and no fuzzy match. Case, spacing and
    // script reach the backend untouched.
    const res = await renderPicker({ permissions: FULL })
    await searchFor('  كريم  ')
    await waitFor(() => expect(guardianCalls(res.calls)).toHaveLength(1))
    const qs = new URLSearchParams(guardianCalls(res.calls)[0].url.split('?')[1])
    // Only the outer whitespace the operator cannot see is trimmed.
    expect(qs.get('q')).toBe('كريم')
  })

  it('shows several rows for one name and pre-selects none of them', async () => {
    const res = await renderPicker({ permissions: FULL, results: [KARIM, KARIM_TWIN] })
    await searchFor('Karim')
    const rows = await screen.findAllByRole('button', { name: 'Use this guardian' })
    expect(rows).toHaveLength(2)
    // Two rows for the same name and phone is a ratified outcome (§18.5), so
    // nothing here warns about it, scores it or offers to merge it.
    expect(screen.queryByText(/duplicate|possible match|did you mean|confidence/i)).toBeNull()
    expect(screen.queryByRole('button', { name: /Merge/i })).toBeNull()
    expect(screen.queryByRole('note')).toBeNull()
    expect(res.selections).toEqual([])
  })

  it('selects the row the operator clicked, and only that row', async () => {
    const res = await renderPicker({ permissions: FULL, results: [KARIM, KARIM_TWIN] })
    await searchFor('Karim')
    const rows = await screen.findAllByRole('button', { name: 'Use this guardian' })
    fireEvent.click(rows[1])
    await waitFor(() => expect(res.selections).toEqual([KARIM_TWIN]))
    expect(screen.getByRole('note').textContent).toContain('Karim Benali')
  })

  it('lists results in the order the server returned them', async () => {
    // Nothing re-sorts, groups or ranks: the search order is the server's.
    await renderPicker({
      permissions: FULL,
      results: [KARIM_TWIN, KARIM, { id: 'grd-3', school_id: 't1', full_name: 'Amina Haddad', full_name_ar: null, phone: null }],
    })
    await searchFor('a')
    const items = await screen.findAllByRole('listitem')
    expect(items.map((li) => li.textContent?.split('Use this guardian')[0])).toEqual([
      'Karim Benali · 0661111111',
      'Karim Benali · كريم بن علي · 0661111111',
      'Amina Haddad',
    ])
  })

  it('says plainly when nothing matched, and offers registration rather than a guess', async () => {
    await renderPicker({ permissions: FULL, results: [] })
    await searchFor('Nobody')
    // REPAIR-04 §4: registration is offered here because this mount allows it.
    // The `allowRegister={false}` mount gets the sentence without that clause —
    // asserted in the REPAIR-04 suite.
    expect(
      await screen.findByText(
        'No guardian matched that search. Try a shorter name or the phone number,'
        + ' or register a new guardian below.',
      ),
    ).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Use this guardian' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Register a new guardian' })).toBeTruthy()
  })

  it('surfaces a failed search without inventing an empty result', async () => {
    await renderPicker({ permissions: FULL, failSearch: true })
    await searchFor('Karim')
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Guardian search failed upstream'))
    expect(screen.queryByText(/No guardian matched/)).toBeNull()
  })

  it('lets the operator clear a selection', async () => {
    const res = await renderPicker({ permissions: FULL })
    await searchFor('Karim')
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    await waitFor(() => expect(screen.getByRole('note')).toBeTruthy())
    fireEvent.click(screen.getByRole('button', { name: 'Clear selection' }))
    await waitFor(() => expect(screen.queryByRole('note')).toBeNull())
    expect(res.selections).toEqual([KARIM, null])
  })
})

describe('GuardianPicker — registering a new guardian', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('registers with the Arabic name kept independent, and selects the result', async () => {
    const res = await renderPicker({ permissions: FULL })
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    fireEvent.change(screen.getByLabelText('Guardian full name'), { target: { value: 'Nadia Cherif' } })
    // P-07: the Arabic field is entered, never derived from the Latin one.
    fireEvent.change(screen.getByLabelText('اسم الولي بالعربية'), { target: { value: 'نادية شريف' } })
    fireEvent.change(screen.getByLabelText('Guardian phone'), { target: { value: '0770000000' } })
    fireEvent.click(screen.getByRole('button', { name: 'Register and select' }))

    await waitFor(() => expect(res.selections).toHaveLength(1))
    const post = registerCalls(res.calls)[0]
    expect(post.url).toBe('/guardians')
    expect(post.body).toEqual({ full_name: 'Nadia Cherif', full_name_ar: 'نادية شريف', phone: '0770000000' })
    expect(res.selections[0]!.full_name).toBe('Nadia Cherif')
    expect(screen.getByText('Guardian Nadia Cherif registered and selected')).toBeTruthy()
  })

  it('sends null rather than an empty string for the optional fields', async () => {
    // §18.4 makes the Arabic name and the phone optional and nullable. A blank
    // box is absence, not an empty value.
    const res = await renderPicker({ permissions: FULL })
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    fireEvent.change(screen.getByLabelText('Guardian full name'), { target: { value: 'Solo Guardian' } })
    fireEvent.click(screen.getByRole('button', { name: 'Register and select' }))
    await waitFor(() => expect(registerCalls(res.calls)).toHaveLength(1))
    expect(registerCalls(res.calls)[0].body)
      .toEqual({ full_name: 'Solo Guardian', full_name_ar: null, phone: null })
  })

  it('is never blocked by what the search just found', async () => {
    // Registration and reuse are two equal choices (§18.10 item 1): finding an
    // identical row does not gate the form or pre-empt the operator.
    const res = await renderPicker({ permissions: FULL, results: [KARIM] })
    await searchFor('Karim Benali')
    expect(await screen.findByRole('button', { name: 'Use this guardian' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    fireEvent.change(screen.getByLabelText('Guardian full name'), { target: { value: 'Karim Benali' } })
    fireEvent.change(screen.getByLabelText('Guardian phone'), { target: { value: '0661111111' } })
    const submit = screen.getByRole('button', { name: 'Register and select' })
    expect(submit.hasAttribute('disabled')).toBe(false)
    fireEvent.click(submit)
    await waitFor(() => expect(res.selections).toHaveLength(1))
    expect(screen.queryByText(/already exists|duplicate/i)).toBeNull()
  })

  it('requires a name locally and does not post an empty one', async () => {
    const res = await renderPicker({ permissions: FULL })
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    fireEvent.change(screen.getByLabelText('Guardian full name'), { target: { value: '   ' } })
    fireEvent.click(screen.getByRole('button', { name: 'Register and select' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('A guardian name is required.'))
    expect(registerCalls(res.calls)).toHaveLength(0)
  })

  it('keeps the draft on the screen when the backend rejects it', async () => {
    const res = await renderPicker({ permissions: FULL, failRegister: true })
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    fireEvent.change(screen.getByLabelText('Guardian full name'), { target: { value: 'Nadia Cherif' } })
    fireEvent.click(screen.getByRole('button', { name: 'Register and select' }))
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Guardian name is required'))
    expect((screen.getByLabelText('Guardian full name') as HTMLInputElement).value).toBe('Nadia Cherif')
    expect(res.selections).toEqual([])
  })

  it('bounds the three fields to the ratified widths', async () => {
    // §18.4: full_name 150, full_name_ar 150, phone 30 — and the search term is
    // matched against a 150-wide name, so it is bounded the same way.
    await renderPicker({ permissions: FULL })
    expect(screen.getByLabelText('Guardian search').getAttribute('maxlength')).toBe('150')
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    expect(screen.getByLabelText('Guardian full name').getAttribute('maxlength')).toBe('150')
    expect(screen.getByLabelText('اسم الولي بالعربية').getAttribute('maxlength')).toBe('150')
    expect(screen.getByLabelText('Guardian phone').getAttribute('maxlength')).toBe('30')
  })

  it('renders the Arabic field right-to-left and tagged as Arabic', async () => {
    await renderPicker({ permissions: FULL })
    fireEvent.click(screen.getByRole('button', { name: 'Register a new guardian' }))
    const ar = screen.getByLabelText('اسم الولي بالعربية')
    expect(ar.getAttribute('dir')).toBe('rtl')
    expect(ar.getAttribute('lang')).toBe('ar')
  })
})

describe('GuardianPicker — the claims it rides on (§18.9, zero new codes)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('says what cannot be done instead of leaving a dead search box, without students.view', async () => {
    const res = await renderPicker({ permissions: ['students.create'] })
    // REPAIR-03: the refusal is stated in operator language. The gate itself is
    // unchanged — what changes is that its code no longer reaches the page.
    expect(screen.getByText("You don't have permission to view students.")).toBeTruthy()
    expect(document.body.textContent).not.toContain('students.view')
    expect(screen.queryByLabelText('Guardian search')).toBeNull()
    expect(guardianCalls(res.calls)).toHaveLength(0)
    // Registration is a separate claim and is still offered.
    expect(screen.getByRole('button', { name: 'Register a new guardian' })).toBeTruthy()
  })

  it('offers no registration without students.create', async () => {
    await renderPicker({ permissions: ['students.view'] })
    expect(screen.getByLabelText('Guardian search')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Register a new guardian' })).toBeNull()
  })

  it('asks for no guardian-specific permission code', async () => {
    // §18.9 releases zero new permission codes, so nothing may name one.
    await renderPicker({ permissions: [] })
    const text = document.body.textContent ?? ''
    for (const code of ['guardians.view', 'guardians.create', 'guardians.update', 'guardians.delete', 'students.delete']) {
      expect(text).not.toContain(code)
    }
  })
})

describe('GuardianPicker — what must not exist here', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('shows no delete, no merge and no money', async () => {
    await renderPicker({ permissions: FULL, results: [KARIM, KARIM_TWIN] })
    await searchFor('Karim')
    await screen.findAllByRole('button', { name: 'Use this guardian' })
    // §18.10 item 2 retains an unlinked guardian and leaves deletion undecided,
    // and no MergeGuardians command exists — so neither control does.
    const controls = screen.getAllByRole('button').map((b) => b.textContent ?? '')
    expect(controls.some((c) => /delete|merge|remove/i.test(c))).toBe(false)
    // §18.7 ships the party model with no payer field, and family billing and
    // the sibling discount stay NOT_DECIDED (OD-8, GD-12, E-14, GOV-10).
    const text = document.body.textContent ?? ''
    for (const forbidden of [/payer/i, /billing/i, /balance/i, /discount/i, /invoice/i, / DA\b/]) {
      expect(text).not.toMatch(forbidden)
    }
  })

  it('shows no id as a label — a guardian is a name, not a uuid (P-06)', async () => {
    const uuid = { id: 'aaaaaaaa-1111-2222-3333-444444444444', school_id: 't1', full_name: 'Karim Benali', full_name_ar: null, phone: null }
    await renderPicker({ permissions: FULL, results: [uuid] })
    await searchFor('Karim')
    await screen.findByRole('button', { name: 'Use this guardian' })
    expect(document.body.textContent ?? '').not.toMatch(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i)
  })
})

describe('GuardianPicker — allowRegister={false} (ACT-27, §18.10 item 9)', () => {
  beforeEach(() => vi.restoreAllMocks())

  it('hides every registration affordance even with students.create', async () => {
    await renderPicker({ permissions: FULL, allowRegister: false })
    expect(screen.queryByRole('button', { name: 'Register a new guardian' })).toBeNull()
    expect(screen.queryByLabelText('Guardian full name')).toBeNull()
    // …and does not promise one in the blurb either.
    expect(screen.getByText(/Search for an existing guardian and reuse it\./)).toBeTruthy()
    expect(document.body.textContent ?? '').not.toMatch(/register/i)
  })

  it('keeps search and reuse fully working — the decided half stays', async () => {
    const res = await renderPicker({ permissions: FULL, allowRegister: false })
    await searchFor('Karim')
    fireEvent.click(await screen.findByRole('button', { name: 'Use this guardian' }))
    expect(res.selections).toEqual([KARIM])
    expect(registerCalls(res.calls)).toHaveLength(0)
  })

  it('leaves the default on, so the Students screens are unchanged', async () => {
    await renderPicker({ permissions: FULL })
    expect(screen.getByRole('button', { name: 'Register a new guardian' })).toBeTruthy()
  })
})
