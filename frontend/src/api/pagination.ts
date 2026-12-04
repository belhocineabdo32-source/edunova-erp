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
