// EduNova Operational UX (UX-01) — student search composition.
//
// The certified backend exposes NO server-side student search (verified in
// app/api/v1/students.py: `list_students` accepts `limit`/`offset` only).
// Per workstream boundaries we must not add a backend search endpoint, so
// this module composes an HONEST client-side search:
//
//   * page through the existing list endpoint in parallel (bounded),
//   * filter by the fields the API already returns (name/code/email/phone/
//     guardian name/guardian phone),
//   * surface the scan boundary ("first N scanned") instead of pretending
//     the search is exhaustive.
//
// A server-side search endpoint remains a RECORDED BACKEND GAP (see final
// report). This is a correctness-improving transition for school-scale data.

import type { ApiClient, Student } from './client'

// The backend caps list `limit` at 100 (ge=1, le=100). We scan a bounded
// number of pages in parallel so a search session stays predictable.
export const STUDENT_SEARCH_PAGE_SIZE = 100
export const MAX_STUDENT_SEARCH_PAGES = 5
export const STUDENT_SEARCH_SCAN_LIMIT = STUDENT_SEARCH_PAGE_SIZE * MAX_STUDENT_SEARCH_PAGES

export function studentDisplayName(s: Pick<Student, 'first_name' | 'last_name'>): string {
  return [s.first_name, s.last_name].filter(Boolean).join(' ') || '—'
}

/** Trim + lowercase + collapse internal whitespace. */
export function normalizeQuery(query: string): string {
  return query.trim().toLowerCase().replace(/\s+/g, ' ')
}

/**
 * Client-side substring match over fields the API already returns.
 * An empty normalized query matches everything (no-op).
 */
export function filterStudents(students: Student[], query: string): Student[] {
  const q = normalizeQuery(query)
  if (!q) return students
  return students.filter((s) =>
    [
      s.first_name,
      s.last_name,
      `${s.first_name ?? ''} ${s.last_name ?? ''}`.trim(),
      s.student_code,
      s.email,
      s.phone,
      s.guardian_name,
      s.guardian_phone,
    ].some((field) => !!field && field.toLowerCase().includes(q)),
  )
}

export interface StudentSearchResult {
  matches: Student[]
  scanned: number
  truncated: boolean
}

/**
 * Search students using ONLY existing capabilities:
 * parallel bounded pages of GET /students + client-side filtering.
 *
 * `truncated` is true when the last scanned page was full — i.e. there may
 * be more students beyond the scan limit; callers must surface this honestly.
 *
 * Throws an Error with the backend message when any page fails.
 */
export async function searchStudents(
  apiClient: Pick<ApiClient, 'get'>,
  query: string,
  capPages: number = MAX_STUDENT_SEARCH_PAGES,
): Promise<StudentSearchResult> {
  const q = normalizeQuery(query)
  if (!q) return { matches: [], scanned: 0, truncated: false }

  const pages = await Promise.all(
    Array.from({ length: capPages }, (_, i) =>
      apiClient.get<Student[]>('/api/v1/students', {
        limit: STUDENT_SEARCH_PAGE_SIZE,
        offset: i * STUDENT_SEARCH_PAGE_SIZE,
      }),
    ),
  )
  const failed = pages.find((p) => !p.ok)
  if (failed) {
    throw new Error(failed.error?.message ?? 'Failed to load students')
  }
  const fetched = pages.flatMap((p) => p.data ?? [])
  // The last page being full means the dataset extends beyond the scan cap.
  const truncated = (pages[pages.length - 1]?.data?.length ?? 0) >= STUDENT_SEARCH_PAGE_SIZE

  return { matches: filterStudents(fetched, q), scanned: fetched.length, truncated }
}