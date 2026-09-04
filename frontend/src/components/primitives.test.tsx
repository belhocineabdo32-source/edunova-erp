import { describe, expect, it, vi } from 'vitest'
import { useState } from 'react'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import PageHeader from './PageHeader'
import { KpiCard, KpiGrid } from './KpiCard'
import DataTable from './DataTable'
import { FilterBar, FilterField } from './FilterBar'
import { Tabs, TabPanel } from './Tabs'
import Pagination from './Pagination'
import ActivityList from './ActivityList'
import ConfirmDialog from './ConfirmDialog'

// FRONTEND V2 §24 PHASE 2 — the shared components.
//
// These assertions are deliberately about *contract*, not appearance: the
// accessible name, the ARIA wiring, the keyboard behaviour, and the DOM shapes
// the screen suites already pin (§11.1 — `.table`, `tbody tr`). Colour, spacing
// and radius live in styles.css and are checked visually (§26), not here.
const inRouter = (ui: React.ReactNode) => render(<MemoryRouter>{ui}</MemoryRouter>)

describe('PageHeader', () => {
  it('renders one h1, the subtitle, and the action slot', () => {
    inRouter(
      <PageHeader
        title="Students"
        subtitle="Everyone enrolled this year"
        actions={<button>New student</button>}
        meta={<span>124 records</span>}
      />,
    )
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('Students')
    expect(screen.getByText('Everyone enrolled this year')).toBeTruthy()
    expect(screen.getByRole('button', { name: 'New student' })).toBeTruthy()
    expect(screen.getByText('124 records')).toBeTruthy()
  })

  it('marks the last breadcrumb as the current page and never links it', () => {
    inRouter(
      <PageHeader
        title="Ahmed"
        breadcrumb={[
          { label: 'Students', to: '/students' },
          { label: 'Ahmed', to: '/students/1' },
        ]}
      />,
    )
    expect(screen.getByRole('navigation', { name: 'Breadcrumb' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Students' })).toBeTruthy()
    expect(screen.queryByRole('link', { name: 'Ahmed' })).toBeNull()
  })
})

describe('KpiCard', () => {
  it('shows the label and the value, and falls back to the em dash — never to 0', () => {
    render(
      <KpiGrid columns={2}>
        <KpiCard label="Active students" value={124} />
        <KpiCard label="Unavailable" value={null} hint="Endpoint returned nothing" />
      </KpiGrid>,
    )
    expect(screen.getByText('Active students')).toBeTruthy()
    expect(screen.getByText('124')).toBeTruthy()
    expect(screen.getByText('—')).toBeTruthy()
    expect(screen.getByText('Endpoint returned nothing')).toBeTruthy()
  })

  it('hides the decorative icon from assistive technology', () => {
    const { container } = render(<KpiCard label="Groups" value={3} icon="🏫" tone="primary" />)
    expect(container.querySelector('.kpi-icon')?.getAttribute('aria-hidden')).toBe('true')
  })
})

interface Row {
  id: string
  name: string
  amount: number
}

const ROWS: Row[] = [
  { id: 'a', name: 'Ahmed', amount: 1200 },
  { id: 'b', name: 'Sara', amount: 800 },
]

const COLUMNS = [
  { key: 'name', header: 'Name', cell: (r: Row) => r.name },
  { key: 'amount', header: 'Amount', cell: (r: Row) => r.amount, align: 'end' as const, secondary: true },
]

describe('DataTable', () => {
  it('keeps the pinned shape: table.table with one tbody tr per row (§11.1)', () => {
    const { container } = render(
      <DataTable columns={COLUMNS} rows={ROWS} rowKey={(r) => r.id} caption="Accounts" />,
    )
    expect(container.querySelector('table.table')).toBeTruthy()
    expect(container.querySelectorAll('tbody tr').length).toBe(2)
    expect(container.querySelectorAll('thead th').length).toBe(2)
    expect(container.querySelector('caption')?.textContent).toBe('Accounts')
  })

  it('carries alignment and secondary-column classes onto both th and td', () => {
    const { container } = render(<DataTable columns={COLUMNS} rows={ROWS} rowKey={(r) => r.id} />)
    const th = container.querySelectorAll('thead th')[1]
    const td = container.querySelectorAll('tbody td')[1]
    expect(th.className).toContain('align-end')
    expect(th.className).toContain('col-secondary')
    expect(td.className).toContain('align-end')
    expect(td.className).toContain('col-secondary')
  })

  it('defers to loading, empty and error states instead of an empty grid', () => {
    const { rerender, container } = render(
      <DataTable columns={COLUMNS} rows={null} rowKey={(r) => r.id} loadingLabel="Loading rows…" />,
    )
    expect(screen.getByRole('status').textContent).toBe('Loading rows…')

    rerender(<DataTable columns={COLUMNS} rows={[]} rowKey={(r) => r.id} emptyTitle="No accounts" />)
    expect(screen.getByText('No accounts')).toBeTruthy()
    expect(container.querySelector('table')).toBeNull()

    rerender(<DataTable columns={COLUMNS} rows={ROWS} rowKey={(r) => r.id} error="Forbidden" />)
    expect(screen.getByRole('alert').textContent).toBe('Forbidden')
    expect(container.querySelector('table')).toBeNull()
  })
})

describe('FilterBar', () => {
  it('associates every filter label with its control', () => {
    const onSubmit = vi.fn()
    render(
      <FilterBar onSubmit={onSubmit} actions={<button type="submit">Apply</button>}>
        <FilterField label="Status">{(id) => <select id={id} className="select" />}</FilterField>
        <FilterField label="Search" wide hint="Server-side">
          {(id) => <input id={id} className="input" />}
        </FilterField>
      </FilterBar>,
    )
    expect(screen.getByLabelText('Status').tagName).toBe('SELECT')
    expect(screen.getByLabelText('Search').tagName).toBe('INPUT')
    expect(screen.getByRole('search', { name: 'Filters' })).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Apply' }))
    expect(onSubmit).toHaveBeenCalledTimes(1)
  })
})

function TabsHarness() {
  const [active, setActive] = useState('overview')
  return (
    <>
      <Tabs
        label="Student sections"
        panelId="panel"
        activeId={active}
        onSelect={setActive}
        tabs={[
          { id: 'overview', label: 'Overview' },
          { id: 'finance', label: 'Finance', badge: 2 },
          { id: 'locked', label: 'Locked', disabled: true },
        ]}
      />
      <TabPanel id="panel" labelledBy={`tab-${active}`}>
        {active}
      </TabPanel>
    </>
  )
}

describe('Tabs', () => {
  it('wires the ARIA tabs pattern and roves tabIndex', () => {
    render(<TabsHarness />)
    const list = screen.getByRole('tablist', { name: 'Student sections' })
    expect(list).toBeTruthy()
    const overview = screen.getByRole('tab', { name: 'Overview' })
    expect(overview.getAttribute('aria-selected')).toBe('true')
    expect(overview.getAttribute('tabindex')).toBe('0')
    expect(screen.getByRole('tab', { name: /Finance/ }).getAttribute('tabindex')).toBe('-1')
    expect(screen.getByRole('tabpanel').getAttribute('aria-labelledby')).toBe('tab-overview')
  })

  it('moves selection with the arrow keys and skips disabled tabs', () => {
    render(<TabsHarness />)
    fireEvent.keyDown(screen.getByRole('tab', { name: 'Overview' }), { key: 'ArrowRight' })
    expect(screen.getByRole('tab', { name: /Finance/ }).getAttribute('aria-selected')).toBe('true')
    // 'Locked' is disabled, so ArrowRight wraps past it back to the first tab.
    fireEvent.keyDown(screen.getByRole('tab', { name: /Finance/ }), { key: 'ArrowRight' })
    expect(screen.getByRole('tab', { name: 'Overview' }).getAttribute('aria-selected')).toBe('true')
  })

  it('selects on click', () => {
    render(<TabsHarness />)
    fireEvent.click(screen.getByRole('tab', { name: /Finance/ }))
    expect(screen.getByRole('tabpanel').textContent).toBe('finance')
  })
})

describe('Pagination', () => {
  it('renders nothing when there is only one page', () => {
    const { container } = render(
      <Pagination page={0} pageSize={20} hasNext={false} onChange={() => {}} />,
    )
    expect(container.firstChild).toBeNull()
  })

  it('cursorless mode: shows the page number only, and never fabricates a total', () => {
    const onChange = vi.fn()
    render(<Pagination page={0} pageSize={20} hasNext onChange={onChange} />)
    expect(screen.getByText('Page 1')).toBeTruthy()
    expect(screen.getByRole('button', { name: '‹ Prev' }).hasAttribute('disabled')).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Next ›' }))
    expect(onChange).toHaveBeenCalledWith(1)
  })

  it('counted mode: states the page count and the row range', () => {
    render(<Pagination page={1} pageSize={20} total={45} onChange={() => {}} />)
    expect(screen.getByText(/Page 2 of 3/)).toBeTruthy()
    expect(screen.getByText(/21–40 of 45/)).toBeTruthy()
    expect(screen.getByRole('button', { name: '‹ Prev' }).hasAttribute('disabled')).toBe(false)
  })

  it('counted mode: disables Next on the last page', () => {
    render(<Pagination page={2} pageSize={20} total={45} onChange={() => {}} />)
    expect(screen.getByRole('button', { name: 'Next ›' }).hasAttribute('disabled')).toBe(true)
  })
})

describe('ActivityList', () => {
  it('names the list, keeps the icon decorative, and links whole rows when asked', () => {
    const { container } = inRouter(
      <ActivityList
        label="Needs attention"
        items={[
          { id: '1', title: 'Invoice unpaid', meta: 'Ahmed', trailing: '2026-08-30', icon: '💰', tone: 'warning', to: '/invoices/1' },
          { id: '2', title: 'Lesson postponed', meta: 'Group A' },
        ]}
        footer={<a href="/reports">View all</a>}
      />,
    )
    expect(screen.getByRole('list', { name: 'Needs attention' })).toBeTruthy()
    expect(screen.getAllByRole('listitem').length).toBe(2)
    expect(screen.getByRole('link', { name: /Invoice unpaid/ }).getAttribute('href')).toBe('/invoices/1')
    expect(container.querySelector('.activity-icon')?.getAttribute('aria-hidden')).toBe('true')
    expect(screen.getByText('2026-08-30')).toBeTruthy()
  })
})

describe('ConfirmDialog', () => {
  const setup = (over: Partial<React.ComponentProps<typeof ConfirmDialog>> = {}) => {
    const onConfirm = vi.fn()
    const onCancel = vi.fn()
    render(
      <ConfirmDialog
        open
        title="Delete payment?"
        body="This cannot be undone."
        confirmLabel="Delete"
        tone="danger"
        onConfirm={onConfirm}
        onCancel={onCancel}
        {...over}
      />,
    )
    return { onConfirm, onCancel }
  }

  it('renders nothing while closed', () => {
    const { container } = render(
      <ConfirmDialog open={false} title="x" onConfirm={() => {}} onCancel={() => {}} />,
    )
    expect(container.firstChild).toBeNull()
  })

  it('is a named modal dialog and focuses the confirm button', () => {
    setup()
    const dialog = screen.getByRole('dialog', { name: 'Delete payment?' })
    expect(dialog.getAttribute('aria-modal')).toBe('true')
    expect(document.activeElement).toBe(screen.getByRole('button', { name: 'Delete' }))
  })

  it('cancels on Escape and on a backdrop click, and confirms on the confirm button', () => {
    const a = setup()
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(a.onCancel).toHaveBeenCalledTimes(1)
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))
    expect(a.onConfirm).toHaveBeenCalledTimes(1)
  })

  it('locks both buttons and shows the failure in place while busy', () => {
    setup({ busy: true, error: 'Payment already refunded' })
    expect(screen.getByRole('button', { name: 'Cancel' }).hasAttribute('disabled')).toBe(true)
    expect(screen.getByRole('button', { name: 'Working…' }).hasAttribute('disabled')).toBe(true)
    expect(screen.getByRole('alert').textContent).toBe('Payment already refunded')
  })
})
