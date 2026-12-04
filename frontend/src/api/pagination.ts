import { api, type ApiResult } from './client'

// CAP-02: the list endpoints accept ``limit``/``offset`` and default to 20 rows.
// A single call therefore returns a *prefix* of the tenant's rows — correct on a
// small dataset, silently dropping the newest rows once the tenant grows past
// the default. Screens that join those rows by id (finance names, schedule
// groups) then render an honest-looking fallback for data that exists.
//
// Walking the offsets until a short page comes back makes the result
// independent of tenant size. PAGE_SIZE is the endpoint's own maximum: a batch
// size, not a business cap.
export const PAGE_SIZE = 100

export async function fetchAllPages<T>(
  path: string,
  params: Record<string, string | number | undefined> = {},
): Promise<ApiResult<T[]>> {
  const rows: T[] = []
  for (let offset = 0; ; offset += PAGE_SIZE) {
    const page = await api.get<T[]>(path, { ...params, limit: PAGE_SIZE, offset })
    if (!page.ok) return page
    const batch = Array.isArray(page.data) ? page.data : []
    rows.push(...batch)
    if (batch.length < PAGE_SIZE) return { ...page, data: rows }
  }
}

// A few reads page by number instead of offset and answer
// ``{ items, page, pages }`` (the teachers list). The page count is the
// server's own, so the walk stops exactly where the data does; a response that
// omits it is treated as a single page rather than guessed at.
//
// MAX_ITEM_PAGES is a guard against a malformed ``pages`` value, not a
// business cap: 50 × 100 is far past any pilot roll.
const MAX_ITEM_PAGES = 50

export async function fetchAllItemPages<T>(path: string): Promise<ApiResult<T[]>> {
  const rows: T[] = []
  for (let page = 1; page <= MAX_ITEM_PAGES; page += 1) {
    const r = await api.get<{ items?: T[]; pages?: number }>(path, {
      page,
      page_size: PAGE_SIZE,
    })
    if (!r.ok) return { ...r, data: rows }
    const batch = r.data?.items ?? []
    rows.push(...batch)
    const pages = r.data?.pages ?? 0
    if (batch.length === 0 || pages === 0 || page >= pages) {
      return { ...r, data: rows }
    }
  }
  return { ok: true, status: 200, data: rows }
}
