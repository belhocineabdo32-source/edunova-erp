import { describe, expect, it } from 'vitest'
import {
  filterStudents,
  normalizeQuery,
  searchStudents,
  studentDisplayName,
  STUDENT_SEARCH_PAGE_SIZE,
} from './studentSearch'
import type { Student } from './client'

const base: Student = {
  id: 'id-1',
  student_code: 'STU-001',
  first_name: 'Ali',
  last_name: 'Benali',
  // Neutral defaults so per-student overrides fully control matchability.
  email: 'student@example.com',
  phone: '0000000000',
  status: 'ACTIVE',
}

function make(over: Partial<Student>): Student {
  return { ...base, ...over }
}

describe('studentDisplayName', () => {
  it('joins first and last name', () => {
    expect(studentDisplayName({ first_name: 'Ali', last_name: 'Benali' })).toBe('Ali Benali')
  })
  it('handles a missing last name', () => {
    expect(studentDisplayName({ first_name: 'Ali', last_name: '' })).toBe('Ali')
  })
  it('falls back when both names are absent', () => {
    expect(studentDisplayName({ first_name: '', last_name: '' })).toBe('—')
  })
})

describe('normalizeQuery', () => {
  it('trims, lowercases and collapses whitespace', () => {
    expect(normalizeQuery('  Ali   BENALI ')).toBe('ali benali')
    expect(normalizeQuery('')).toBe('')
  })
})

describe('filterStudents (client-side student search)', () => {
  const students = [
    make({ id: 's1', first_name: 'Ali', last_name: 'Benali', student_code: 'STU-001', email: 'ali@example.com', phone: '0550123456', guardian_name: 'Karim Benali', guardian_phone: '0661111111' }),
    make({ id: 's2', first_name: 'Sara', last_name: 'Haddad', student_code: 'STU-002', email: 'sara@example.com', phone: '0550987654' }),
    make({ id: 's3', first_name: 'Ali', last_name: 'Mansour', student_code: 'STU-003', email: 'ali.m@example.com' }),
  ]

  it('matches by first name (case-insensitive substring)', () => {
    expect(filterStudents(students, 'ali').map((s) => s.id)).toEqual(['s1', 's3'])
  })
  it('matches by full name', () => {
    expect(filterStudents(students, 'sara haddad').map((s) => s.id)).toEqual(['s2'])
  })
  it('matches by student code', () => {
    expect(filterStudents(students, 'stu-002').map((s) => s.id)).toEqual(['s2'])
  })
  it('matches by email', () => {
    expect(filterStudents(students, 'ali@example.com').map((s) => s.id)).toEqual(['s1'])
  })
  it('matches by phone', () => {
    expect(filterStudents(students, '0661').map((s) => s.id)).toEqual(['s1'])
  })
  it('matches by guardian name', () => {
    expect(filterStudents(students, 'karim').map((s) => s.id)).toEqual(['s1'])
  })
  it('returns nothing for a non-matching query', () => {
    expect(filterStudents(students, 'zzz')).toEqual([])
  })
  it('returns the full list for an empty/whitespace query', () => {
    expect(filterStudents(students, '  ')).toHaveLength(3)
  })
})

describe('searchStudents (bounded parallel composition over GET /students)', () => {
  function stubGet(pagesOf: Student[][]) {
    const calls: Array<{ offset: number; limit: number }> = []
    const client = {
      get: async <T,>(_path: string, params?: Record<string, string | number | undefined>) => {
        const offset = Number(params?.offset ?? 0)
        const limit = Number(params?.limit ?? STUDENT_SEARCH_PAGE_SIZE)
        calls.push({ offset, limit })
        const page = pagesOf[Math.floor(offset / (limit || 1))]
        return { ok: true, status: 200, data: (page ?? []) as T }
      },
    }
    return { client, calls }
  }

  it('pages the list endpoint in parallel and filters client-side', async () => {
    const page1 = [
      make({ id: 's1', first_name: 'Ali' }), // matches "ali" (first name)
      make({ id: 's2', first_name: 'Sara', last_name: 'Haddad', student_code: 'STU-002', email: 'sara@example.com' }), // no match
    ]
    const emptyPages = Array.from({ length: 4 }, () => [] as Student[])
    const { client, calls } = stubGet([page1, ...emptyPages])
    const res = await searchStudents(client, 'ali', 5)
    expect(res.matches.map((s) => s.id)).toEqual(['s1'])
    expect(res.scanned).toBe(2)
    expect(res.truncated).toBe(false)
    // Five bounded pages requested in parallel with ascending offsets.
    expect(calls).toEqual([
      { offset: 0, limit: 100 },
      { offset: 100, limit: 100 },
      { offset: 200, limit: 100 },
      { offset: 300, limit: 100 },
      { offset: 400, limit: 100 },
    ])
  })

  it('marks the result truncated when the last scanned page is full', async () => {
    const full = Array.from({ length: STUDENT_SEARCH_PAGE_SIZE }, (_, i) =>
      make({ id: `s${i}`, first_name: 'Full', last_name: `Student${i}` }),
    )
    const { client } = stubGet([full, full, full, full, full])
    const res = await searchStudents(client, 'student', 5)
    expect(res.scanned).toBe(STUDENT_SEARCH_PAGE_SIZE * 5)
    expect(res.truncated).toBe(true)
  })

  it('returns an empty result for a blank query without fetching', async () => {
    const { client, calls } = stubGet([[]])
    const res = await searchStudents(client, '   ', 5)
    expect(res.matches).toEqual([])
    expect(calls).toHaveLength(0)
  })

  it('throws with the backend message when a page fails', async () => {
    const client = {
      get: async () => ({
        ok: false,
        status: 500,
        error: { code: 'SERVER_ERROR', message: 'Ouch' },
      }),
    }
    await expect(searchStudents(client, 'ali', 5)).rejects.toThrow('Ouch')
  })
})