// EduNova Frontend Pilot — API client.
// Consumes the certified v2.0.0 backend REST API. The frontend NEVER
// supplies tenant_id as an authority — tenant is resolved server-side
// from the JWT. Authorization is enforced by the backend; the client
// only surfaces backend errors.

import { humanizeAuthorizationError } from '../auth/permissionMessages'

export interface ApiError {
  code: string
  message: string
  details?: Record<string, unknown> | null
  /**
   * REPAIR-03 — the untranslated wire message, kept for developers only when
   * `message` was rewritten into operator language. Nothing renders this: a
   * 403 body naming `teaching.view` is useful in a console and meaningless in
   * a school office.
   */
  wireMessage?: string
}

export interface ApiResult<T> {
  ok: boolean
  data?: T
  error?: ApiError
  status: number
}

const API_BASE: string = (import.meta.env.VITE_API_URL as string | undefined) ?? ''

// --- Route mapping (H-1, verified against backend app/main.py) ---
// The identity routers (auth/users/roles/sessions/authorization/tenants) are
// mounted under the /api/v1 prefix; every business router (students, groups,
// enrollments, attendance, sessions, lessons, …) is mounted at the root.
// resolvePath maps the frontend's logical paths to the actual backend routes
// centrally — no per-screen path hacks.
const IDENTITY_API_PREFIX = '/api/v1'

// REPAIR-01 — the identity route FAMILIES that live under /api/v1. These are
// the six routers registered with prefix="/api/v1" in app/main.py:125-130
// (auth, users, roles, sessions, authorization → /permissions, tenants).
// The earlier mapping enumerated five individual PATHS instead of the families,
// so every other registered identity route (roles, permissions, user create /
// lookup / detail, user sessions, tenant list) had its prefix stripped and
// 404'd at the root. Backend routes are unchanged — only reachability.
const IDENTITY_ROUTE_FAMILIES = ['/auth', '/users', '/roles', '/permissions', '/tenants'] as const

// ``sessions`` is the one name both planes use, and neither backend route is
// renamed by this repair. Identity mounts user-session reads under
// /api/v1/sessions (identity/sessions.py — /user/{id}, /user/{id}/active,
// /{session_id}); the Teaching BC mounts LEARNING sessions at the ROOT
// (attendance.py, no prefix — GET|POST /sessions and
// POST /sessions/{id}/attendance). The client keeps the two apart by matching
// the learning-session shapes explicitly; anything else under /sessions is
// identity.
const LEARNING_SESSION_ROUTE = /^\/sessions(?:\/[^/]+\/attendance)?$/

function isIdentityRoute(route: string): boolean {
  if (route === '/sessions' || route.startsWith('/sessions/')) {
    return !LEARNING_SESSION_ROUTE.test(route)
  }
  return IDENTITY_ROUTE_FAMILIES.some((f) => route === f || route.startsWith(`${f}/`))
}

export function resolvePath(path: string): string {
  if (!path.startsWith(IDENTITY_API_PREFIX)) return path
  const rest = path.slice(IDENTITY_API_PREFIX.length)
  // get() appends the query string before this runs — classify on the route
  // only, then return the untouched path (identity) or the stripped one.
  const route = rest.split('?')[0]
  return isIdentityRoute(route) ? path : rest
}

// REPAIR-03 — the single boundary where a wire error body becomes UI text.
// An authorization denial arrives as the backend wrote it, `Permission
// required: teaching.view`, and roughly 190 call sites render `error.message`
// straight into an alert or an empty state. Translating here means no screen
// has to know a permission code exists, and nothing about the failure itself
// changes: `status` stays 403 and `code` stays FORBIDDEN, so every existing
// status check keeps working. Non-403 messages are returned untouched.
function toApiError(
  status: number,
  code: string,
  message: string,
  details: Record<string, unknown> | null | undefined,
): ApiError {
  const humanized = humanizeAuthorizationError(status, message)
  return humanized === message
    ? { code, message, details }
    : { code, message: humanized, details, wireMessage: message }
}

export class ApiClient {
  private token: string | null = null
  private refresh: string | null = null

  setTokens(access: string, refreshToken: string): void {
    this.token = access
    this.refresh = refreshToken
  }

  clearTokens(): void {
    this.token = null
    this.refresh = null
  }

  hasToken(): boolean {
    return this.token !== null
  }

  getAccessToken(): string | null {
    return this.token
  }

  getRefreshToken(): string | null {
    // Refresh flow is wired here (ADR-043): the token is held in memory and
    // exchanged transparently when an access token expires.
    return this.refresh
  }

  private refreshing: Promise<boolean> | null = null
  private authFailureHandler: (() => void) | null = null

  /** ADR-043 / PA-01 P1-3 — the auth layer registers this so a rejected
   * refresh can drop the cached user. Clearing the token alone would leave the
   * React tree believing a session still exists. */
  setAuthFailureHandler(handler: (() => void) | null): void {
    this.authFailureHandler = handler
  }

  private withAuth(headers?: HeadersInit): Record<string, string> {
    const merged: Record<string, string> = {}
    if (headers instanceof Headers) {
      headers.forEach((value, key) => {
        merged[key] = value
      })
    } else if (Array.isArray(headers)) {
      for (const [key, value] of headers) merged[key] = value
    } else if (headers) {
      Object.assign(merged, headers)
    }
    if (this.token) merged.Authorization = `Bearer ${this.token}`
    return merged
  }

  /** Exchange the stored refresh token exactly once at a time. Refresh tokens
   * rotate with replay protection, so parallel 401s must not each spend the
   * same token: every caller awaits the one in-flight exchange. */
  private async refreshAccessToken(): Promise<boolean> {
    if (this.refreshing) return this.refreshing
    const refreshToken = this.refresh
    if (!refreshToken) return false
    this.refreshing = (async () => {
      try {
        // Bare fetch — the refresh endpoint must never recurse through
        // fetchWithAuth and trigger a second refresh on its own 401.
        const response = await fetch(`${API_BASE}${resolvePath('/api/v1/auth/refresh')}`, {
          method: 'POST',
          headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        })
        if (!response.ok) {
          // Only a refused refresh ends the session. A 5xx or a network fault
          // leaves the tokens in place so a later request can try again.
          if (response.status === 401 || response.status === 403) {
            this.clearTokens()
            this.authFailureHandler?.()
          }
          return false
        }
        const payload = (await response.json()) as { access_token?: unknown; refresh_token?: unknown }
        if (typeof payload.access_token !== 'string' || typeof payload.refresh_token !== 'string') {
          this.clearTokens()
          this.authFailureHandler?.()
          return false
        }
        this.setTokens(payload.access_token, payload.refresh_token)
        return true
      } catch {
        return false
      } finally {
        this.refreshing = null
      }
    })()
    return this.refreshing
  }

  /** fetch() with the bearer token and one transparent replay after a 401. */
  private async fetchWithAuth(path: string, init: RequestInit): Promise<Response> {
    const send = () =>
      fetch(`${API_BASE}${resolvePath(path)}`, { ...init, headers: this.withAuth(init.headers) })
    const response = await send()
    if (response.status === 401 && this.refresh) {
      if (await this.refreshAccessToken()) return send()
    }
    return response
  }

  private async request<T>(
    method: string,
    path: string,
    body?: unknown,
    extraHeaders?: Record<string, string>,
  ): Promise<ApiResult<T>> {
    const headers: Record<string, string> = {
      Accept: 'application/json',
      ...extraHeaders,
    }
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
    }
    let response: Response
    try {
      response = await this.fetchWithAuth(path, {
        method,
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      })
    } catch {
      return { ok: false, status: 0, error: { code: 'NETWORK', message: 'Network error — backend unreachable' } }
    }

    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      // empty or non-JSON body
    }

    if (response.ok) {
      return { ok: true, status: response.status, data: payload as T }
    }

    // Structured error envelope — the platform's http_exception_handler emits
    // the {code,message,details} object at the TOP level for every HTTP
    // exception; a few identity paths nest it under {detail: {...}}; pydantic
    // 422s and legacy paths may send a plain string / array. Parse all three
    // so the real business message (e.g. an enrollment conflict) reaches the
    // user instead of 'Request failed (N)'.
    const raw = (payload ?? {}) as { code?: unknown; message?: unknown; details?: unknown; detail?: unknown }
    const nested =
      raw.detail && typeof raw.detail === 'object' && !Array.isArray(raw.detail)
        ? (raw.detail as { code?: unknown; message?: unknown; details?: unknown })
        : null
    const detailStr = typeof raw.detail === 'string' ? raw.detail : undefined
    const code =
      (typeof raw.code === 'string' ? raw.code : undefined) ??
      (typeof nested?.code === 'string' ? nested.code : undefined) ??
      'HTTP_ERROR'
    const message =
      (typeof raw.message === 'string' ? raw.message : undefined) ??
      (typeof nested?.message === 'string' ? nested.message : undefined) ??
      detailStr ??
      `Request failed (${response.status})`
    const details =
      (raw.details as Record<string, unknown> | null | undefined) ??
      (nested?.details as Record<string, unknown> | null | undefined) ??
      null
    return { ok: false, status: response.status, error: toApiError(response.status, code, message, details) }
  }

  get<T>(path: string, params?: Record<string, string | number | undefined>): Promise<ApiResult<T>> {
    const qs = params
      ? Object.entries(params)
          .filter(([, v]) => v !== undefined && v !== '')
          .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
          .join('&')
      : ''
    return this.request<T>('GET', qs ? `${path}?${qs}` : path)
  }

  /** No-op success result (empty data) for permission-gated fetch slots. */
  noop<T>(): Promise<ApiResult<T>> {
    return Promise.resolve({ ok: true, status: 200, data: [] as unknown as T })
  }

  post<T>(path: string, body?: unknown): Promise<ApiResult<T>> {
    return this.request<T>('POST', path, body)
  }

  put<T>(path: string, body?: unknown): Promise<ApiResult<T>> {
    return this.request<T>('PUT', path, body)
  }

  // ADR-045 Phase 1 — configuration-surface deletions (curricula/levels/scopes).
  delete(path: string): Promise<ApiResult<undefined>> {
    return this.request<undefined>('DELETE', path)
  }

  // ADR-045 T1 — binary output (PDF). Mirrors request() but returns a Blob.
  async postBinary(path: string, body?: unknown): Promise<ApiResult<Blob>> {
    const headers: Record<string, string> = { Accept: 'application/pdf' }
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    let response: Response
    try {
      response = await this.fetchWithAuth(path, {
        method: 'POST',
        headers,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      })
    } catch {
      return { ok: false, status: 0, error: { code: 'NETWORK', message: 'Network error — backend unreachable' } }
    }
    if (response.ok) {
      return { ok: true, status: response.status, data: await response.blob() }
    }
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      // non-JSON error body
    }
    const err = (payload as { detail?: { code?: string; message?: string; details?: Record<string, unknown> | null } })
    const code = err?.detail?.code ?? 'HTTP_ERROR'
    const message = err?.detail?.message ?? `Request failed (${response.status})`
    return { ok: false, status: response.status, error: toApiError(response.status, code, message, err?.detail?.details) }
  }

  // ADR-045 T3 — binary retrieval (official-document download).
  async getBinary(path: string): Promise<ApiResult<Blob>> {
    const headers: Record<string, string> = { Accept: 'application/octet-stream' }
    let response: Response
    try {
      response = await this.fetchWithAuth(path, { method: 'GET', headers })
    } catch {
      return { ok: false, status: 0, error: { code: 'NETWORK', message: 'Network error — backend unreachable' } }
    }
    if (response.ok) {
      return { ok: true, status: response.status, data: await response.blob() }
    }
    let payload: unknown = null
    try {
      payload = await response.json()
    } catch {
      // non-JSON error body
    }
    const err = (payload as { detail?: { code?: string; message?: string; details?: Record<string, unknown> | null } })
    const code = err?.detail?.code ?? 'HTTP_ERROR'
    const message = err?.detail?.message ?? `Request failed (${response.status})`
    return { ok: false, status: response.status, error: toApiError(response.status, code, message, err?.detail?.details) }
  }

  // Teacher BC (canonical trailing-slash routes — app/api/v1/teachers.py).
  listTeachers(params?: { page?: number; page_size?: number }): Promise<ApiResult<TeacherListResponse>> {
    return this.get<TeacherListResponse>('/api/v1/teachers/', params)
  }

  getTeacher(teacherId: string): Promise<ApiResult<Teacher>> {
    return this.get<Teacher>(`/api/v1/teachers/${teacherId}`)
  }

  createTeacher(body: TeacherPayload): Promise<ApiResult<Teacher>> {
    return this.post<Teacher>('/api/v1/teachers/', body)
  }

  updateTeacher(teacherId: string, body: TeacherUpdatePayload): Promise<ApiResult<Teacher>> {
    return this.put<Teacher>(`/api/v1/teachers/${teacherId}`, body)
  }

  // Guardian BC (ACT-26/ACT-27 — GET /guardians). Both browse and search use
  // the same GET /guardians endpoint; q presence toggles search mode. Limit
  // defaults are applied by the backend (20 browse, 50 search when q present).
  listGuardians(params?: { q?: string; limit?: number; offset?: number }): Promise<ApiResult<Guardian[]>> {
    return this.get<Guardian[]>('/api/v1/guardians', params)
  }

  // Enrollment lifecycle actions (all enrollments.update; bodies per the
  // certified DTOs — extra=forbid).
  activateEnrollment(id: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/activate`)
  }

  pauseEnrollment(id: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/pause`)
  }

  resumeEnrollment(id: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/resume`)
  }

  completeEnrollment(id: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/complete`)
  }

  cancelEnrollment(id: string, reason?: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/cancel`, { reason: reason?.trim() ? reason.trim() : null })
  }

  withdrawEnrollment(id: string, reason?: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/withdraw`, { reason: reason?.trim() ? reason.trim() : null })
  }

  failEnrollment(id: string, reason?: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/fail`, { reason: reason?.trim() ? reason.trim() : null })
  }

  promoteEnrollment(id: string, nextLevelCode: string, nextLevelName: string): Promise<ApiResult<Enrollment>> {
    return this.post<Enrollment>(`/api/v1/enrollments/${id}/promote`, { next_level_code: nextLevelCode, next_level_name: nextLevelName })
  }

  // Group lifecycle (POST /groups/{id}/status — matrix-gated name-tokens).
  transitionGroup(id: string, status: GroupStatusValue): Promise<ApiResult<Group>> {
    return this.post<Group>(`/api/v1/groups/${id}/status`, { status })
  }

  // CAP-04 — read-only occupancy fact for one group (OD-G7). The count is the
  // number of ACTIVE enrollments whose current_group_id is this group. No new
  // permission is introduced; `groups.view` gates the read.
  getGroupOccupancy(groupId: string): Promise<ApiResult<GroupOccupancy>> {
    return this.get<GroupOccupancy>(`/api/v1/groups/${groupId}/occupancy`)
  }

  // ACT-28 (GOV-11) — teacher assignment. All four are gated `groups.*` on the
  // backend: `groups.view` to read, `groups.update` to write. There is NO
  // delete method here, and none may be added: "unassign" is closing an
  // interval (`endGroupTeacher`), which keeps the answer to "who taught it
  // before?" (R4/R5).
  listGroupTeachers(groupId: string, params?: { limit?: number; offset?: number }): Promise<ApiResult<GroupTeacherAssignment[]>> {
    return this.get<GroupTeacherAssignment[]>(`/api/v1/groups/${groupId}/teachers`, params)
  }

  assignGroupTeacher(groupId: string, body: AssignGroupTeacherPayload): Promise<ApiResult<GroupTeacherAssignment>> {
    return this.post<GroupTeacherAssignment>(`/api/v1/groups/${groupId}/teachers`, body)
  }

  endGroupTeacher(groupId: string, assignmentId: string, effectiveTo: string): Promise<ApiResult<GroupTeacherAssignment>> {
    return this.post<GroupTeacherAssignment>(
      `/api/v1/groups/${groupId}/teachers/${assignmentId}/end`,
      { effective_to: effectiveTo },
    )
  }

  listTeacherGroups(teacherId: string, params?: { limit?: number; offset?: number }): Promise<ApiResult<GroupTeacherAssignment[]>> {
    return this.get<GroupTeacherAssignment[]>(`/api/v1/teachers/${teacherId}/groups`, params)
  }

  // Lesson lifecycle actions (teaching.update; certified DTOs).
  cancelLesson(id: string, reason?: string): Promise<ApiResult<Lesson>> {
    return this.post<Lesson>(`/api/v1/lessons/${id}/cancel`, { reason: reason?.trim() ? reason.trim() : null })
  }

  postponeLesson(id: string, reason?: string): Promise<ApiResult<Lesson>> {
    return this.post<Lesson>(`/api/v1/lessons/${id}/postpone`, { reason: reason?.trim() ? reason.trim() : null })
  }

  rescheduleLesson(id: string, date: string, startTime: string): Promise<ApiResult<Lesson>> {
    return this.post<Lesson>(`/api/v1/lessons/${id}/reschedule`, {
      date: new Date(date).toISOString(),
      start_time: new Date(startTime).toISOString(),
    })
  }

  replaceLessonTeacher(id: string, substituteTeacherId: string, substituteTeacherName: string): Promise<ApiResult<Lesson>> {
    return this.put<Lesson>(`/api/v1/lessons/${id}/teacher`, {
      substitute_teacher_id: substituteTeacherId,
      substitute_teacher_name: substituteTeacherName,
    })
  }

  addLessonNote(id: string, note: string): Promise<ApiResult<Lesson>> {
    return this.post<Lesson>(`/api/v1/lessons/${id}/note`, { note })
  }

  // Academic Years (canonical /academic-years/ trailing slash).
  listAcademicYears(): Promise<ApiResult<AcademicYear[]>> {
    return this.get<AcademicYear[]>('/api/v1/academic-years')
  }

  getAcademicYear(id: string): Promise<ApiResult<AcademicYear>> {
    return this.get<AcademicYear>(`/api/v1/academic-years/${id}`)
  }

  createAcademicYear(body: AcademicYearPayload): Promise<ApiResult<AcademicYear>> {
    return this.post<AcademicYear>('/api/v1/academic-years', body)
  }

  updateAcademicYear(id: string, body: Partial<AcademicYearPayload>): Promise<ApiResult<AcademicYear>> {
    return this.put<AcademicYear>(`/api/v1/academic-years/${id}`, body)
  }

  // Classes (canonical /classes/ trailing slash).
  listClasses(): Promise<ApiResult<ClassItem[]>> {
    return this.get<ClassItem[]>('/api/v1/classes')
  }

  getClass(id: string): Promise<ApiResult<ClassItem>> {
    return this.get<ClassItem>(`/api/v1/classes/${id}`)
  }

  createClass(body: ClassPayload): Promise<ApiResult<ClassItem>> {
    return this.post<ClassItem>('/api/v1/classes', body)
  }

  updateClass(id: string, body: ClassUpdatePayload): Promise<ApiResult<ClassItem>> {
    return this.put<ClassItem>(`/api/v1/classes/${id}`, body)
  }

  // Admission BC (root-mounted /admission-requests).
  listAdmissions(): Promise<ApiResult<AdmissionRequest[]>> {
    return this.get<AdmissionRequest[]>('/api/v1/admission-requests')
  }

  getAdmission(id: string): Promise<ApiResult<AdmissionRequest>> {
    return this.get<AdmissionRequest>(`/api/v1/admission-requests/${id}`)
  }

  createAdmission(body: AdmissionCreatePayload): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>('/api/v1/admission-requests', body)
  }

  cancelAdmission(id: string): Promise<ApiResult<AdmissionRequest>> {
    // The certified cancel endpoint takes NO body (no reason field).
    return this.post<AdmissionRequest>(`/api/v1/admission-requests/${id}/cancel`)
  }

  // ACT-22: the §19.4 Confirm transition (CONTACTED/WAITING/NEW… → CONFIRMED,
  // gated by `admission.decide`). Exposed here because §19.4 narrowed the
  // enrollment request to the single edge CONFIRMED → ENROLLED: without a way
  // to reach CONFIRMED the enrollment control below is unreachable. Defer,
  // decline, queue-for-follow-up and the contact-attempt writes remain part of
  // the pipeline UI that ACT-17 field 8 deferred, and are not exposed here.
  confirmAdmissionRequest(id: string, reason?: string | null): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(
      `/api/v1/admission-requests/${id}/confirm`,
      reason ? { reason } : {},
    )
  }

  // ACT-22 (ADR-033 §8/§19.4): Admission *requests* the enrollment and the
  // Enrollment BC creates it, so the body is empty. The operator no longer has
  // to create an enrollment on the Enrollment surface first and hand its id
  // back — that inverted ordering is what this call used to require.
  //
  // ACT-01: `student_id` is sent only when the request captured none, which is
  // now the exceptional case. A request confirmed through the ACT-01 intake
  // already carries the Student that confirmation materialized, so the normal
  // enrollment is an empty body and the receptionist never searches the
  // Students dataset. The route also still accepts an `enrollment_id` to
  // confirm a row that already exists; this client does not send one, since the
  // documented direction is to ask.
  requestAdmissionEnrollment(id: string, body: { student_id?: string; subject_id?: string } = {}): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(`/api/v1/admission-requests/${id}/enroll`, body)
  }

  // ACT-01 (OWNER DECISION 3) — materialize the Student for a CONFIRMED
  // request that has none. Two callers, one route:
  //
  //   * a request captured through the ACT-01 intake needs no body at all, and
  //     confirmation has usually already done this — calling it again returns
  //     the same Student rather than creating a second one (idempotent);
  //   * a request CONFIRMED before ACT-01 is missing intake data, which the
  //     operator supplies here. Nothing is backfilled or guessed: the fields
  //     the request still owes are named in `missing_intake_data`, and omitting
  //     one is refused with a message that names it.
  //
  // The `students` row is written by the Student BC's own application surface
  // behind this route (E-1), never by an admission router.
  materializeAdmissionStudent(
    id: string,
    body: StudentMaterializationPayload = {},
  ): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(`/api/v1/admission-requests/${id}/student`, body)
  }

  addAdmissionNote(id: string, content: string): Promise<ApiResult<AdmissionNote>> {
    return this.post<AdmissionNote>(`/api/v1/admission-requests/${id}/notes`, { content })
  }

  // ACT-06's read half, surfaced by ACT-13. Add-only history (OD-1: never
  // edited, never deleted), served created_at ascending — the order is the
  // server's and this client does not re-sort it. `admission.view` gates the
  // route, so a principal without it gets a 403 rather than an empty list, and
  // the caller must distinguish "nothing recorded" from "not allowed to look".
  listAdmissionNotes(id: string): Promise<ApiResult<AdmissionNote[]>> {
    return this.get<AdmissionNote[]>(`/api/v1/admission-requests/${id}/notes`)
  }

  // ACT-21 (ADR-033 §19.5): the management-decision record. Recording a
  // decision EXECUTES NOTHING — it opens no group, writes no enrollment and
  // moves no status — so there is no follow-up call to make after it, and the
  // request does not need reloading for its own sake.
  recordAdmissionManagementDecision(
    id: string,
    body: AdmissionManagementDecisionPayload,
  ): Promise<ApiResult<AdmissionManagementDecision>> {
    return this.post<AdmissionManagementDecision>(
      `/api/v1/admission-requests/${id}/management-decisions`,
      body,
    )
  }

  // The record's only read surface, gated on admission.view — the table is
  // append-only, so there is no update and no delete method to expose.
  listAdmissionManagementDecisions(id: string): Promise<ApiResult<AdmissionManagementDecision[]>> {
    return this.get<AdmissionManagementDecision[]>(
      `/api/v1/admission-requests/${id}/management-decisions`,
    )
  }

  // -------------------------------------------------------------------------
  // ADR-033 §19.4/§19.5 — the rest of the nine-state pipeline. ACT-17 field 8
  // deferred the UI for these, not the routes: all seven have existed on
  // `app/api/v1/admission.py` since ACT-17/18/19, and the Admission V2
  // workspace is what finally calls them.
  //
  // Permission split, straight from §19.7 and not softened here: the three
  // reception writes (queue-for-follow-up, schedule-contact, record-contact)
  // are `admission.create` — the desk recording its own work — while defer and
  // decline are `admission.decide`, the same single code as confirm. Reads are
  // `admission.view`. No route below borrows the other column's code.
  //
  // There is no update and no delete method for any of them, and none may be
  // added: a corrected follow-up date is a NEW attempt, rescheduling is a NEW
  // scheduled attempt (§19.6 released `Reschedule` as redundant), and neither
  // the status log nor the attempt log is ever rewritten (OD-1 item 5).
  // -------------------------------------------------------------------------

  /** WAITING — "we will call them back". Legal from NEW, CONTACT_SCHEDULED,
   *  CONTACTED and DEFERRED (§19.4). A request may stay in WAITING
   *  indefinitely (BR-107): nothing expires it and no auto-defer exists. */
  queueAdmissionForFollowUp(
    id: string,
    body: AdmissionTransitionPayload = {},
  ): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(
      `/api/v1/admission-requests/${id}/queue-for-follow-up`,
      body,
    )
  }

  /** DEFERRED — **not** terminal (OD-1 item 4): the applicant stays in history
   *  and may be requeued. `admission.decide`. */
  deferAdmissionRequest(
    id: string,
    body: AdmissionTransitionPayload = {},
  ): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(
      `/api/v1/admission-requests/${id}/defer`,
      body,
    )
  }

  /** DECLINED — terminal, and there is **no reopen edge** (OD-1 item 5): a
   *  declined applicant who returns is a NEW request, which preserves the
   *  earlier record instead of overwriting it. `admission.decide`. */
  declineAdmissionRequest(
    id: string,
    body: AdmissionTransitionPayload = {},
  ): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(
      `/api/v1/admission-requests/${id}/decline`,
      body,
    )
  }

  /** The permanent transition log, `changed_at` ascending. This client does not
   *  re-sort it: the order is the server's. */
  listAdmissionStatusHistory(
    id: string,
  ): Promise<ApiResult<AdmissionStatusHistoryEntry[]>> {
    return this.get<AdmissionStatusHistoryEntry[]>(
      `/api/v1/admission-requests/${id}/status-history`,
    )
  }

  /** CONTACT_SCHEDULED — appends the attempt and projects its date onto the
   *  request in one unit of work (ACT-19). `admission.create`. */
  scheduleAdmissionContact(
    id: string,
    body: AdmissionContactSchedulePayload,
  ): Promise<ApiResult<AdmissionContactAttempt>> {
    return this.post<AdmissionContactAttempt>(
      `/api/v1/admission-requests/${id}/schedule-contact`,
      body,
    )
  }

  /** CONTACTED — appends the attempt with its result. §19.4 has no self-edge,
   *  so calling this twice in a row is a 409: the authorized cycle is
   *  CONTACTED → CONTACT_SCHEDULED → CONTACTED (or back through WAITING), and
   *  each pass appends its own row (BR-109). `admission.create`. */
  recordAdmissionContact(
    id: string,
    body: AdmissionContactRecordPayload,
  ): Promise<ApiResult<AdmissionContactAttempt>> {
    return this.post<AdmissionContactAttempt>(
      `/api/v1/admission-requests/${id}/record-contact`,
      body,
    )
  }

  /** The BR-105/109 contact history, `attempted_at` ascending. Not the note
   *  history: notes are free text on `/notes` and never appear here. */
  listAdmissionContactAttempts(
    id: string,
  ): Promise<ApiResult<AdmissionContactAttempt[]>> {
    return this.get<AdmissionContactAttempt[]>(
      `/api/v1/admission-requests/${id}/contact-attempts`,
    )
  }

  /** ACT-19 — "call these parents today": the requests whose current open
   *  follow-up date **equals** `dueOn` (YYYY-MM-DD).
   *
   *  `due_on` is required by the server on purpose, and this wrapper keeps it
   *  required: "today" is a business-day judgment and no school timezone is
   *  ratified, so the caller states the day it means rather than letting the
   *  server guess. Equality, not "on or before" — see `admissionFollowUpBucket`
   *  for how the workspace assembles overdue/upcoming from these reads without
   *  the server inventing a bucket vocabulary (§19.6, blocked by GOV-07). */
  listAdmissionFollowUps(
    dueOn: string,
  ): Promise<ApiResult<AdmissionRequest[]>> {
    return this.get<AdmissionRequest[]>(
      '/api/v1/admission-requests/follow-ups',
      { due_on: dueOn },
    )
  }

  // ACT-24 (ADR-033 §20.6): placement. Six methods for three append-shaped
  // resources — schedule/list tests, record/read the one result, append/list the
  // override trail. There is deliberately no update and no delete method on any
  // of them: the result table takes exactly one row per test, and the override
  // table has "no UPDATE and no DELETE path at any layer".
  //
  // `admission.create` schedules and records, `admission.view` reads,
  // `admission.decide` overrides — zero new permission codes (§20.9).
  schedulePlacementTest(
    requestId: string,
    body: PlacementTestCreatePayload = {},
  ): Promise<ApiResult<PlacementTest>> {
    return this.post<PlacementTest>(
      `/api/v1/admission-requests/${requestId}/placement-tests`,
      body,
    )
  }

  listPlacementTests(requestId: string): Promise<ApiResult<PlacementTest[]>> {
    return this.get<PlacementTest[]>(
      `/api/v1/admission-requests/${requestId}/placement-tests`,
    )
  }

  // Recording a result completes the test and NOTHING else: it writes no
  // enrollment, changes no group and does not move the request's status. The
  // recommended level is advice (OD-2), so there is no follow-up call to apply.
  recordPlacementResult(
    placementTestId: string,
    body: PlacementResultCreatePayload,
  ): Promise<ApiResult<PlacementResult>> {
    return this.post<PlacementResult>(
      `/api/v1/placement-tests/${placementTestId}/result`,
      body,
    )
  }

  // 404 while the test is still SCHEDULED — one test has at most one result, and
  // an unrecorded one has none.
  getPlacementResult(placementTestId: string): Promise<ApiResult<PlacementResult>> {
    return this.get<PlacementResult>(
      `/api/v1/placement-tests/${placementTestId}/result`,
    )
  }

  // Records that management chose a different level. It does not rewrite
  // `recommended_level_id` — re-read the result afterwards and it still returns
  // what placement recommended.
  overridePlacementLevel(
    placementResultId: string,
    body: PlacementLevelOverrideCreatePayload,
  ): Promise<ApiResult<PlacementLevelOverride>> {
    return this.post<PlacementLevelOverride>(
      `/api/v1/placement-results/${placementResultId}/level-overrides`,
      body,
    )
  }

  listPlacementLevelOverrides(
    placementResultId: string,
  ): Promise<ApiResult<PlacementLevelOverride[]>> {
    return this.get<PlacementLevelOverride[]>(
      `/api/v1/placement-results/${placementResultId}/level-overrides`,
    )
  }

  // Assessment BC (root-mounted /assessments). ACT-30: the three server-side
  // filters that already exist on GET /assessments (status | group_id |
  // student_id — an if/elif chain server-side, so they do not combine) are now
  // reachable from the client instead of being filtered in the browser.
  listAssessments(params?: {
    status?: string
    group_id?: string
    student_id?: string
  }): Promise<ApiResult<Assessment[]>> {
    return this.get<Assessment[]>('/api/v1/assessments', params)
  }

  getAssessment(id: string): Promise<ApiResult<Assessment>> {
    return this.get<Assessment>(`/api/v1/assessments/${id}`)
  }

  createAssessment(body: AssessmentCreatePayload): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>('/api/v1/assessments', body)
  }

  startAssessment(id: string): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/start`)
  }

  completeAssessment(id: string): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/complete`)
  }

  publishAssessment(id: string): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/publish`)
  }

  rescheduleAssessment(id: string, scheduledDate?: string | null): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/reschedule`, { scheduled_date: scheduledDate ?? null })
  }

  reopenAssessment(id: string): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/reopen`)
  }

  recordAssessmentResult(id: string, body: AssessmentResultPayload): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/results`, body)
  }

  addAssessmentNote(id: string, content: string): Promise<ApiResult<Assessment>> {
    return this.post<Assessment>(`/api/v1/assessments/${id}/notes`, { content })
  }

  // Finance BC (root-mounted /finance/...).
  listContracts(): Promise<ApiResult<FinanceContract[]>> {
    return this.get<FinanceContract[]>('/api/v1/finance/contracts')
  }

  createContract(body: FinanceContractPayload): Promise<ApiResult<FinanceContract>> {
    return this.post<FinanceContract>('/api/v1/finance/contracts', body)
  }

  getContract(id: string): Promise<ApiResult<FinanceContract>> {
    return this.get<FinanceContract>(`/api/v1/finance/contracts/${id}`)
  }

  cancelContract(id: string): Promise<ApiResult<FinanceContract>> {
    return this.post<FinanceContract>(`/api/v1/finance/contracts/${id}/cancel`)
  }

  getContractByEnrollment(enrollmentId: string): Promise<ApiResult<FinanceContract>> {
    return this.get<FinanceContract>(`/api/v1/finance/enrollments/${enrollmentId}/contract`)
  }

  // ACT-11: the per-contract money roll-up, aggregated server-side. It
  // replaces the client join over ``listContracts()`` nested invoices.
  listStudentAccounts(): Promise<ApiResult<StudentAccount[]>> {
    return this.get<StudentAccount[]>('/api/v1/finance/student-accounts')
  }

  listInvoices(): Promise<ApiResult<FinanceInvoice[]>> {
    return this.get<FinanceInvoice[]>('/api/v1/finance/invoices')
  }

  issueBillingPeriod(period: string, dryRun: boolean): Promise<ApiResult<BillingPeriodResult>> {
    return this.post<BillingPeriodResult>(
      `/api/v1/finance/billing-periods/${period}/invoices`,
      { dry_run: dryRun },
    )
  }

  getInvoice(id: string): Promise<ApiResult<FinanceInvoice>> {
    return this.get<FinanceInvoice>(`/api/v1/finance/invoices/${id}`)
  }

  recordPayment(invoiceId: string, body: FinancePaymentPayload): Promise<ApiResult<FinancePayment>> {
    return this.post<FinancePayment>(`/api/v1/finance/invoices/${invoiceId}/payments`, body)
  }

  listInvoicePayments(invoiceId: string): Promise<ApiResult<FinancePayment[]>> {
    return this.get<FinancePayment[]>(`/api/v1/finance/invoices/${invoiceId}/payments`)
  }

  createRefund(body: FinanceRefundPayload): Promise<ApiResult<FinanceRefund>> {
    return this.post<FinanceRefund>('/api/v1/finance/refunds', body)
  }

  listInvoiceRefunds(invoiceId: string): Promise<ApiResult<FinanceRefund[]>> {
    return this.get<FinanceRefund[]>(`/api/v1/finance/invoices/${invoiceId}/refunds`)
  }

  // S5 (F-DP-04) — books sold on an existing enrollment contract. The sale
  // becomes one BOOKS-only invoice; the unit price travels in the request.
  recordBookSale(body: FinanceBookSalePayload): Promise<ApiResult<FinanceBookSale>> {
    return this.post<FinanceBookSale>('/api/v1/finance/book-sales', body)
  }

  listBookSales(enrollmentId?: string): Promise<ApiResult<FinanceBookSale[]>> {
    const qs = enrollmentId ? `?enrollment_id=${encodeURIComponent(enrollmentId)}` : ''
    return this.get<FinanceBookSale[]>(`/api/v1/finance/book-sales${qs}`)
  }

  getBookSale(id: string): Promise<ApiResult<FinanceBookSale>> {
    return this.get<FinanceBookSale>(`/api/v1/finance/book-sales/${id}`)
  }

  // ADR-049 / ADR-050 (S2 + S3) — billing accounts and payment allocation.
  listBillingAccounts(): Promise<ApiResult<BillingAccount[]>> {
    return this.get<BillingAccount[]>('/api/v1/finance/accounts')
  }

  createBillingAccount(body: BillingAccountPayload): Promise<ApiResult<BillingAccount>> {
    return this.post<BillingAccount>('/api/v1/finance/accounts', body)
  }

  getBillingAccount(id: string): Promise<ApiResult<BillingAccount>> {
    return this.get<BillingAccount>(`/api/v1/finance/accounts/${id}`)
  }

  addBillingAccountMember(accountId: string, studentId: string): Promise<ApiResult<BillingAccount>> {
    return this.post<BillingAccount>(`/api/v1/finance/accounts/${accountId}/members`, {
      student_id: studentId,
    })
  }

  removeBillingAccountMember(accountId: string, studentId: string): Promise<ApiResult<undefined>> {
    return this.delete(
      `/api/v1/finance/accounts/${accountId}/members/${encodeURIComponent(studentId)}`,
    )
  }

  closeBillingAccount(accountId: string): Promise<ApiResult<BillingAccount>> {
    return this.post<BillingAccount>(`/api/v1/finance/accounts/${accountId}/close`)
  }

  recordAccountPayment(accountId: string, body: FinancePaymentPayload): Promise<ApiResult<FinancePayment>> {
    return this.post<FinancePayment>(`/api/v1/finance/accounts/${accountId}/payments`, body)
  }

  getAllocationProposal(accountId: string): Promise<ApiResult<AllocationProposal>> {
    return this.get<AllocationProposal>(`/api/v1/finance/accounts/${accountId}/allocation-proposal`)
  }

  allocateAccountPayment(accountId: string, body: PaymentAllocationPayload): Promise<ApiResult<PaymentAllocation>> {
    return this.post<PaymentAllocation>(`/api/v1/finance/accounts/${accountId}/allocations`, body)
  }

  listAccountAllocations(accountId: string): Promise<ApiResult<PaymentAllocation[]>> {
    return this.get<PaymentAllocation[]>(`/api/v1/finance/accounts/${accountId}/allocations`)
  }

  reverseAllocation(allocationId: string, reason: string): Promise<ApiResult<PaymentAllocation>> {
    return this.post<PaymentAllocation>(`/api/v1/finance/allocations/${allocationId}/reverse`, {
      reason,
    })
  }
}

export const api = new ApiClient()

// --- Shared DTO shapes (mirroring the certified backend DTOs) ---

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user_id: string
  username?: string | null
  tenant_id?: string | null
  roles?: string[]
  permissions?: string[]
}

export interface CurrentUser {
  user_id: string
  username?: string | null
  roles: string[]
  permissions: string[]
  tenant_id?: string | null
}

// --- Identity administration DTOs (existing backend contracts —
// app/api/v1/identity/schemas.py; super_admin-gated writes per the identity
// security hardening act) ---

export interface IdentityUser {
  id: string
  email: string
  username?: string | null
  person_id?: string | null
  status: string // PENDING / ACTIVE / SUSPENDED / LOCKED / TERMINATED
  password_version: number
  created_at?: string | null
  updated_at?: string | null
}

export interface RoleInfo {
  id: string
  name: string
  tenant_id?: string | null
  description?: string | null
  is_system: boolean
  permissions: string[]
  created_at?: string | null
}

export interface RoleListResponse {
  roles: RoleInfo[]
}

export interface RoleAssignmentInfo {
  id: string
  user_id: string
  role_id: string
  tenant_id?: string | null
  is_active: boolean
  valid_from?: string | null
  valid_until?: string | null
  revoked_at?: string | null
}

// GET /api/v1/permissions — the CALLER's effective permissions (there is no
// global permission-catalog endpoint; role definitions carry their codes).
export interface EffectivePermissions {
  user_id: string
  tenant_id?: string | null
  permissions: string[]
}

export interface TenantMembership {
  tenant_id: string
  role_ids: string[]
  role_names: string[]
}

export interface TenantListResponse {
  tenants: TenantMembership[]
}

export interface SwitchTenantResponse {
  access_token: string
  token_type: string
  expires_in: number
  tenant_id?: string | null
  roles: string[]
  permissions: string[]
}

export interface Student {
  id: string
  school_id?: string
  student_code: string
  first_name: string
  last_name: string
  // GO — EXECUTE — Arabic Name Fields (2026-08-20): optional Arabic
  // identity attributes (الاسم بالعربية / اللقب بالعربية).
  first_name_ar?: string | null
  last_name_ar?: string | null
  email?: string | null
  phone?: string | null
  address?: string | null
  gender?: string | null
  birth_date?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  enrollment_date?: string | null
  status?: string
  created_at?: string | null
  updated_at?: string | null
}

// ACT-01 (OWNER DECISION 1) — the two `students.gender` labels, PG
// name-tokens verbatim (ADR-037 §5 / R-8). Declared once and shared by the
// Student payload and the Admission intake so the two surfaces cannot drift.
//
// There is deliberately **no** third member and **no** default export of a
// "fallback" value: the column is NOT NULL, the mandate forbids making it
// nullable, forbids a default and forbids inference, and it names the old
// `empty -> MALE` frontend behaviour as INVALID. A screen that does not know
// the gender must ask, not choose.
export type GenderValue = 'MALE' | 'FEMALE'

/** Presentation order only — neither label is a default. */
export const GENDERS: GenderValue[] = ['MALE', 'FEMALE']

// POST /students body (StudentCreate — extra=forbid; no status; created
// students land ACTIVE). PUT /students/{id} accepts the same fields,
// all optional (StudentUpdate) — the edit form sends the full field set.
export interface StudentPayload {
  student_code: string
  first_name: string
  last_name: string
  first_name_ar?: string | null
  last_name_ar?: string | null
  gender: GenderValue
  birth_date?: string | null
  email?: string | null
  phone?: string | null
  address?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  enrollment_date?: string | null
}

export interface Group {
  id: string
  code: string
  name: string
  subject_id?: string | null
  program_id?: string | null
  level_id?: string | null
  // S4 (F-DP-03) — the assigned book package at this group's level (the
  // logical entity id; null means no package assignment).
  book_package_id?: string | null
  branch?: string | null
  segment?: string | null
  min_capacity?: number
  max_capacity?: number
  status?: string
  is_active?: boolean
  school_id?: string
  created_at?: string | null
  updated_at?: string | null
}

// CAP-04 — the read-only occupancy fact for one group (OD-G7). Exactly two
// fields: the group and its occupied-seat count. No available-seats, no
// capacity comparison, no percentage.
export interface GroupOccupancy {
  group_id: string
  occupied_count: number
}

export type GroupStatusValue = 'PLANNING' | 'OPEN' | 'ACTIVE' | 'PAUSED' | 'COMPLETED' | 'ARCHIVED'

export type EducationalSegmentValue = 'K' | 'T' | 'S' | 'GA'

// POST /groups body (GroupCreate — extra=forbid; subject required;
// program/level optional (D2 optional academic depth); status default
// PLANNING; min<=max validated; segment K/T/S/GA optional — when present
// the server generates the immutable operational code and preserves
// `code` as legacy_source_code). PUT /groups/{id} (GroupUpdate) accepts
// the same fields all-optional.
export interface GroupPayload {
  // D2/segment: when an Educational Segment is supplied the server generates the
  // operational code, so a manual code is optional and becomes legacy_source_code.
  code?: string
  name: string
  branch?: string | null
  segment?: EducationalSegmentValue | null
  min_capacity?: number
  max_capacity?: number
  status?: GroupStatusValue
  is_active?: boolean
  // Required by POST /groups, but optional in the shared payload because
  // PUT /groups/{id} accepts partial updates.
  subject_id?: string
  program_id?: string | null
  level_id?: string | null
  book_package_id?: string | null
}

export interface Enrollment {
  id: string
  student_id: string
  subject_id?: string | null
  // D2: program/level are optional academic depth, not placeholders.
  program_id?: string | null
  level_id?: string | null
  level_code?: string | null
  level_name?: string | null
  enrollment_number?: string | null
  group_id?: string | null
  current_group_id?: string | null
  status?: string
  version?: number
}

// POST /enrollments body (EnrollmentCreate — extra=forbid;
// student/subject ids required; program/level optional (D2 optional
// academic depth); level_code/level_name required when level_id present;
// group_id optional; initial_status PENDING|WAITING_PLACEMENT|WAITING_PAYMENT).
export interface EnrollmentPayload {
  student_id: string
  subject_id: string
  program_id?: string | null
  level_id?: string | null
  level_code?: string
  level_name?: string
  group_id?: string | null
  initial_status?: 'PENDING' | 'WAITING_PLACEMENT' | 'WAITING_PAYMENT'
}

export interface ReferenceItem {
  id: string
  code: string
  name: string
  // R-2.3: the reference endpoints this shape is read from (/programs,
  // /curricula, /subjects, /levels) all return the lifecycle flag; the shape
  // simply did not declare it, so creation selectors could not tell an active
  // record from a deactivated one. Optional because the shape is shared with
  // endpoints that carry no lifecycle at all — ``undefined`` means "unknown,
  // therefore offerable", never "inactive".
  is_active?: boolean
}

// ADR-045 T1 — Template Management + Preview types.
export interface TemplateItem {
  id: string
  school_id: string
  code: string
  name: string
  is_active: boolean
  created_at: string | null
  updated_at: string | null
  latest_version?: number
}

export interface TemplatePayload {
  code: string
  name: string
  is_active?: boolean
}

export interface TemplateVersionItem {
  id: string
  school_id: string
  template_id: string
  number: number
  status: 'DRAFT' | 'PUBLISHED' | 'RETIRED'
  effective_from: string | null
  definition_id: string | null
  definition: {
    id: string
    version_id: string
    body_html: string
    allowed_schema: Record<string, unknown>
    bindings: Record<string, string>
    output_capabilities: string[]
    asset_refs: string[]
    localization_variants: Record<string, { direction: string; labels?: Record<string, string>; default?: boolean }>
  } | null
}

// ADR-045 T2 — Report / Operational Form configuration.
export interface ReportConfig {
  id: string
  category: 'report' | 'operational_form'
  school_id: string
  code: string
  name: string
  data_source_code: string
  template_id: string
  template_version: number
  default_parameters: Record<string, unknown>
  excel_schema: unknown | null
  is_active: boolean
  created_at: string | null
  updated_at: string | null
}

export interface ReportConfigPayload {
  code: string
  name: string
  data_source_code: string
  template_id: string
  template_version: number
  default_parameters?: Record<string, unknown> | null
  excel_schema?: unknown
  is_active?: boolean
}

// ADR-045 T3 — generic Official Document (business-neutral foundation).
export interface OfficialDocument {
  id: string
  school_id: string
  document_type: string
  source_ref: string | null
  snapshot_id: string | null
  artifact_storage_key: string
  sha256: string
  mime: string
  size: number
  lifecycle: 'GENERATED' | 'FINAL'
  retention_class: string
  retention_policy_ref: string | null
  replaces_document_id: string | null
  generated_at: string | null
  generated_by: string | null
  finalized_at: string | null
  finalized_by: string | null
  created_at: string | null
}

// ADR-045 T5 — Payment Receipt types.
export interface ReceiptItem {
  id: string
  school_id: string
  document_type: string
  source_ref: string | null
  snapshot_id: string | null
  sha256: string
  mime: string
  size: number
  lifecycle: 'GENERATED' | 'FINAL'
  generated_at: string | null
  generated_by: string | null
  finalized_at: string | null
  finalized_by: string | null
  created_at: string | null
}

export interface ReceiptConfig {
  id: string
  school_id: string
  template_id: string
  template_version: number
  locale: string | null
  numbering_enabled: boolean
  numbering_prefix: string
  next_sequence: number
}

// ADR-045 T4 — Certificates / Attestations.
export interface CertificateItem {
  id: string
  school_id: string
  achievement_context_type: string
  context_ref: string
  student_id: string | null
  policy_id: string | null
  certificate_number: string | null
  lifecycle: 'DRAFT' | 'ISSUED' | 'REVOKED'
  official_document_id: string | null
  snapshot_id: string | null
  reissued_from_id: string | null
  reissued_to_id: string | null
  mime?: string
  size?: number
  issued_at: string | null
  issued_by: string | null
  revoked_at: string | null
  revoked_by: string | null
  created_at: string | null
  updated_at: string | null
}

export interface CertificateConfig {
  id: string
  school_id: string
  template_id: string
  template_version: number
  locale: string | null
  numbering_enabled: boolean
  numbering_prefix: string
  next_sequence: number
  eligible_level_ids: string[]
  active_policy_id: string | null
}

export interface CompletionPolicy {
  id: string
  code: string
  name: string
  criteria: Array<Record<string, unknown>>
  is_active: boolean
  version: number
}

export interface EligibilityResult {
  eligible: boolean
  policy_id: string | null
  criteria_results: Array<{ type: string; passed: boolean; detail: string }>
}

// Subject BC (ADR-036) — Subject = the academic subject/domain taught.
// Backend contract: SubjectCreate (code/name required; description,
// display_order, color, icon optional; NO is_active on create — created
// active) / SubjectUpdate (all optional incl. is_active; deactivation
// replaces delete, R-1 — no DELETE endpoint).
export interface Subject {
  id: string
  school_id: string
  code: string
  name: string
  description: string | null
  display_order: number
  color: string | null
  icon: string | null
  is_active: boolean
  created_at: string | null
  updated_at: string | null
}

export interface SubjectPayload {
  code: string
  name: string
  description?: string | null
  display_order?: number
  color?: string | null
  icon?: string | null
}

// Program BC (ADR-031) — Program = teaching program / method / methodology.
// Backend contract: ProgramCreate/ProgramUpdate (code, name, description,
// display_order, is_active; no status enum).
export interface Program {
  id: string
  school_id: string
  code: string
  name: string
  description: string | null
  display_order: number
  is_active: boolean
  // ACT-23 (ADR-033 §20.6/§20.8): the program declares whether it requires a
  // placement test. Required here because the backend response always carries
  // it (BOOLEAN NOT NULL). The flag declares *whether*, never *how* — there is
  // no policy, score, band, grade or fee field, and none may be added.
  requires_placement_test: boolean
  // R-2.2 (migration t3c4d5e6f7a8): the authoritative Subject → Program
  // reference. ``null`` means "not recorded" — a first-class value, never a
  // reason to hide the Program from a catalog or a selector, and never
  // reconstructed from ``name`` by a hardcoded frontend map (which is exactly
  // the PA-01 defect this replaces).
  subject_id: string | null
  created_at: string
  updated_at: string
}

export interface ProgramPayload {
  code: string
  name: string
  description?: string | null
  display_order?: number
  is_active?: boolean
  // Optional on the wire: omitting it means false on create and "leave
  // untouched" on update (the backend forwards only the keys that were sent).
  requires_placement_test?: boolean
  // Same contract: omitted leaves the reference untouched, explicit ``null``
  // retracts it.
  subject_id?: string | null
}

// ADR-044 Phase 1 — Academic configuration chain:
// Program → Curriculum → Level → Scope.
export interface Curriculum {
  id: string
  school_id: string
  program_id: string
  code: string
  name: string
  description: string | null
  display_order: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface CurriculumPayload {
  code: string
  name: string
  description?: string | null
  display_order?: number
  is_active?: boolean
}

export interface LevelRef {
  id: string
  code: string
  name: string
  curriculum_id: string
  // R-2.3: ``LevelResponse`` has always carried this (BOOLEAN NOT NULL) — the
  // type was simply narrower than the contract, which is why every Level
  // selector offered deactivated Levels for new operations. Declared optional
  // so the many fixtures that predate it stay valid; ``undefined`` is read as
  // "lifecycle unknown, therefore offerable" and never as inactive.
  is_active?: boolean
}

export interface Scope {
  id: string
  school_id: string
  level_id: string
  code: string
  name: string
  description: string | null
  display_order: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ScopePayload {
  code: string
  name: string
  description?: string | null
  display_order?: number
  is_active?: boolean
}

// ADR-044 Phase 2 — Books Configuration.
// Permissions (Q-B8 resolved by the Implementation Authorization Act):
// books.view (read) + books.manage (all configuration operations).
// Products/packages are VERSIONED: a logical entity (entity_id) has one row
// per version; resolution is deterministic (greatest active effective_from
// <= today) and effective versions are immutable. There is no delete action.
export interface SourceBook {
  id: string
  school_id: string
  title: string
  publisher_ref: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SourceBookPayload {
  title: string
  publisher_ref?: string | null
}

export interface SourceBookUpdate {
  title?: string
  publisher_ref?: string | null
  is_active?: boolean
}

export interface BookProductVersion {
  id: string
  entity_id: string
  school_id: string
  level_id: string
  source_book_id: string
  source_title: string | null
  name: string
  code: string
  display_order: number
  scope_id: string | null
  effective_from: string
  status: string
  is_current: boolean
  created_at: string
  updated_at: string
}

export interface BookProductPayload {
  level_id: string
  source_book_id: string
  name: string
  code: string
  display_order?: number
  scope_id?: string | null
  effective_from: string
}

export interface PackageItemRequest {
  product_entity_id: string
}

export interface PackageItemRef {
  product_entity_id: string
  product_version_id: string
}

export interface BookPackageVersion {
  id: string
  entity_id: string
  school_id: string
  level_id: string
  name: string
  code: string
  description: string | null
  display_order: number
  // S4 (F-DP-03) — the version price; null means configuration-only.
  price_amount: number | string | null
  currency: string | null
  effective_from: string
  status: string
  is_current: boolean
  items: PackageItemRef[]
  created_at: string
  updated_at: string
}

export interface BookPackagePayload {
  level_id: string
  name: string
  code: string
  description?: string | null
  display_order?: number
  // Both omitted = configuration-only; a priced version always carries
  // its currency (server-enforced).
  price_amount?: number | null
  currency?: string | null
  effective_from: string
  items?: PackageItemRequest[]
}

export interface BookPackageVersionPayload extends BookPackagePayload {
  // Explicit full composition: required on the version endpoint (may be []).
  items: PackageItemRequest[]
}

export interface TeacherRef {
  id: string
  first_name: string
  last_name: string
  employee_code?: string
}

// Certified Teacher BC contracts (app/schemas/teacher.py — extra=forbid;
// canonical routes carry the trailing slash /teachers/).
export interface Teacher {
  id: string
  user_id: string
  employee_code: string
  first_name: string
  last_name: string
  email: string
  phone?: string | null
  specialization?: string | null
  qualification?: string | null
  hire_date?: string | null
  salary?: number | string | null
  is_active: boolean
  created_at?: string | null
}

// ACT-28 (GOV-11) — the Group-owned teacher assignment.
//
// The payload is the whole authorized surface: no `version` (never crosses the
// boundary — ADR-028 P4) and NO compensation field of any kind. Compensation
// stays out because GD-6 is unruled and T-8 is a live defect; a new surface
// must not widen it. `teacher_id` is an id, not a name: P-06 name resolution
// happens client-side behind `teachers.view` (GOV-11 §4.4).
export type AssignmentRoleValue = 'PRIMARY' | 'CO_TEACHER' | 'SUBSTITUTE'

export interface GroupTeacherAssignment {
  id: string
  school_id: string
  group_id: string
  teacher_id: string
  role: AssignmentRoleValue
  effective_from: string
  effective_to?: string | null
  notes?: string | null
  created_at?: string | null
  updated_at?: string | null
}

// POST body (AssignGroupTeacherRequest — extra=forbid).
export interface AssignGroupTeacherPayload {
  teacher_id: string
  effective_from: string
  effective_to?: string | null
  role?: AssignmentRoleValue
  notes?: string | null
}

export interface TeacherListResponse {
  items: Teacher[]
  page: number
  page_size: number
  total: number
  pages: number
}

// POST /teachers/ body (TeacherCreate — extra=forbid; created teachers
// land is_active=true; the backend owns user_id/tenant_id/is_active).
export interface TeacherPayload {
  first_name: string
  last_name: string
  email: string
  phone?: string | null
  password: string
  employee_code: string
  specialization?: string | null
  qualification?: string | null
  hire_date?: string | null
  salary?: number | null
}

// PUT /teachers/{id} body (TeacherUpdate — extra=forbid; email/password
// are NOT updatable; is_active is the ONLY lifecycle edge).
export interface TeacherUpdatePayload {
  first_name?: string
  last_name?: string
  phone?: string | null
  specialization?: string | null
  qualification?: string | null
  hire_date?: string | null
  salary?: number | null
  is_active?: boolean
}

// POST /lessons body (LessonCreate — extra=forbid).
export interface LessonPayload {
  group_id: string
  lesson_number: number
  level_code: string
  program_code: string
  teacher_id: string
  teacher_name: string
  unit_number?: number | null
  date?: string | null
  start_time?: string | null
}

// POST /sessions body (LearningSessionCreate — extra=forbid).
export interface SessionPayload {
  group_id: string
  starts_at: string
  duration_minutes: number
  room?: string | null
  lesson?: string | null
  homework?: string | null
  notes?: string | null
}

export interface Lesson {
  id: string
  group_id: string
  lesson_number: number
  unit_number?: number | null
  level_code?: string
  program_code?: string
  teacher_id?: string
  teacher_name?: string
  date?: string | null
  start_time?: string | null
  end_time?: string | null
  topic?: string | null
  materials_covered?: string | null
  status?: string
  teacher_notes?: string | null
  postponement_reason?: string | null
  cancellation_reason?: string | null
  substitute_teacher_id?: string | null
  substitute_teacher_name?: string | null
}

export interface LearningSession {
  id: string
  group_id: string
  starts_at: string
  duration_minutes: number
  room?: string | null
  lesson?: string | null
  homework?: string | null
  notes?: string | null
}

export interface AttendanceRecord {
  id: string
  enrollment_id: string
  session_id: string
  status: string
  recorded_at?: string | null
}
// The backend's legacy schema boundary serializes the domain name-tokens
// (PRESENT/LATE/ABSENT/EXCUSED) as lowercase (app/models/attendance.py
// AttendanceStatus = present/late/absent/excused; app/api/v1/attendance.py
// `_to_attendance_response` — the only value-level mapping, ADR-032 §10).
export type AttendanceStatusValue = 'present' | 'late' | 'absent' | 'excused'

export const ATTENDANCE_STATUSES: ReadonlyArray<{ value: AttendanceStatusValue; label: string }> = [
  { value: 'present', label: 'Present' },
  { value: 'late', label: 'Late' },
  { value: 'absent', label: 'Absent' },
  { value: 'excused', label: 'Excused' },
]

export function attendanceStatusLabel(status: string): string {
  return ATTENDANCE_STATUSES.find((s) => s.value === status)?.label ?? status
}

// --- Academic Years / Classes / lifecycle action types ---

export type AYStatusValue = 'ACTIVE' | 'PLANNED' | 'ARCHIVED'

export interface AcademicYear {
  id: string
  school_id?: string
  name: string
  start_date: string
  end_date: string
  status?: AYStatusValue
  is_current?: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface AcademicYearPayload {
  name: string
  start_date: string
  end_date: string
  is_current: boolean
}

export interface ClassItem {
  id: string
  school_id?: string
  code: string
  name: string
  description?: string | null
  capacity: number
  display_order: number
  is_active: boolean
  program_id?: string
  academic_year_id?: string
}

export interface ClassPayload {
  code: string
  name: string
  description?: string | null
  capacity: number
  display_order: number
  program_id: string
  academic_year_id: string
}

export interface ClassUpdatePayload {
  code?: string
  name?: string
  description?: string | null
  capacity?: number
  display_order?: number
  program_id?: string
  academic_year_id?: string
  is_active?: boolean
}

// --- Assessment BC (app/api/v1/assessment.py + app/schemas/assessment.py;
// root-mounted /assessments — no trailing slash; ADR-034).
// Lifecycle: SCHEDULED → IN_PROGRESS → COMPLETED → PUBLISHED (terminal);
// IN_PROGRESS→SCHEDULED (reschedule) and COMPLETED→IN_PROGRESS (reopen).
export type AssessmentStatusValue = 'SCHEDULED' | 'IN_PROGRESS' | 'COMPLETED' | 'PUBLISHED'

export interface AssessmentResult {
  id: string
  school_id?: string
  assessment_id: string
  student_id: string
  overall_score?: number | string | null
  overall_grade?: string | null
  pass_fail?: string | null
  teacher_comments?: string | null
  recorded_by?: string | null
  recorded_at?: string | null
}

export interface AssessmentNote {
  id: string
  school_id?: string
  assessment_id: string
  content: string
  created_by?: string | null
  created_at?: string | null
}

export interface Assessment {
  id: string
  school_id?: string
  // D2-C: subject_id is the Subject-only academic anchor; program_id/level_id
  // are optional for Subject-only assessments.
  subject_id?: string | null
  program_id?: string | null
  level_id?: string | null
  status: AssessmentStatusValue
  group_id?: string | null
  scheduled_date?: string | null
  created_at?: string | null
  updated_at?: string | null
  results: AssessmentResult[]
  notes: AssessmentNote[]
}

// POST /assessments body (extra=forbid; student_ids min 1; D2-C optional
// academic depth — at least one of subject_id or program_id required;
// level_id requires program_id).
export interface AssessmentCreatePayload {
  subject_id?: string | null
  program_id?: string | null
  level_id?: string | null
  student_ids: string[]
  group_id?: string | null
  scheduled_date?: string | null
}

// POST /assessments/{id}/results body (AssessmentResultRecord — extra=forbid;
// overall_score Decimal(6,2); overall_grade <= 2 chars; pass_fail PASS|FAIL).
export interface AssessmentResultPayload {
  student_id: string
  overall_score?: number | null
  overall_grade?: string | null
  pass_fail?: 'PASS' | 'FAIL' | null
  teacher_comments?: string | null
}

// --- Finance BC (app/api/v1/finance.py + app/schemas/finance.py;
// root-mounted /finance/...; ADR-035 + BCMP-014 refunds ADR-040).
// Contract: ACTIVE -> CANCELLED only. Invoice: PENDING ->
// PARTIALLY_PAID -> PAID (terminal). Refund status: RECORDED.
export interface FinancePayment {
  id: string
  school_id?: string
  invoice_id: string
  amount: number | string
  method: string
  reference?: string | null
  paid_at?: string | null
}

export interface FinanceInvoiceLine {
  id: string
  school_id?: string
  invoice_id: string
  line_type: string
  description?: string | null
  amount: number | string
  created_at?: string | null
}

export interface FinanceInvoice {
  id: string
  school_id?: string
  contract_id: string
  number: string
  due_date: string
  amount: number | string
  balance: number | string
  status: string
  created_at?: string | null
  // ADR-048 — the calendar billing period (monthly contracts only).
  period_start?: string | null
  period_end?: string | null
  payments: FinancePayment[]
  // P2 — the invoice's money components; their sum equals ``amount``.
  lines?: FinanceInvoiceLine[]
}

export interface FinanceContract {
  id: string
  school_id?: string
  enrollment_id: string
  currency: string
  base_amount: number | string
  discount_amount: number | string
  registration_fee: number | string
  // S4 (F-DP-03) — the book-package fee captured at contracting time and
  // the version it came from (null when the group had no priced package).
  book_fee?: number | string | null
  book_package_version_id?: string | null
  // ADR-048 — present means the contract is billed monthly; absent/null
  // keeps the legacy one-shot invoice.
  monthly_amount?: number | string | null
  // P2 — the audited discount (null on legacy rows).
  discount_reason?: string | null
  discount_actor_id?: string | null
  status: string
  created_at?: string | null
  invoices: FinanceInvoice[]
}

// GET /finance/student-accounts (ACT-11) — one row per financial contract,
// with the money already summed. The grain stops at the contract because
// the obligation belongs to the enrollment; there is deliberately no
// per-student or per-family total, and no overdue/ageing figure (GD-1).
// The UNPAID/PARTIALLY_PAID/PAID label stays a client derivation over
// ``paid_amount`` and ``remaining_amount`` — the backend owns no such field.
export interface StudentAccount {
  contract_id: string
  school_id?: string
  enrollment_id: string
  currency: string
  contract_status: string
  total_amount: number | string
  paid_amount: number | string
  remaining_amount: number | string
  invoice_id?: string | null
  invoice_balance?: number | string | null
  created_at?: string | null
}

export interface FinanceRefund {
  id: string
  school_id?: string
  contract_id: string
  invoice_id: string
  payment_id?: string | null
  amount: number | string
  reason: string
  // S7 — the closed-set cause token (null on rows recorded without one)
  // and the API identity that recorded the refund.
  reason_code?: RefundReasonCode | null
  created_by?: string | null
  status: string
  return_method?: string | null
  external_reference?: string | null
  created_at?: string | null
}

// S7 — the closed set ratified with the completion act. Free-text
// ``reason`` stays mandatory; this token is the reportable cause.
export type RefundReasonCode =
  | 'DUPLICATE'
  | 'WITHDRAWAL'
  | 'OVERPAYMENT'
  | 'ERROR'
  | 'GOODWILL'
  | 'OTHER'

// ADR-049 (S2) — a collection account. It stores no balance:
// ``derived_credit`` is computed (payments in minus allocations out) and is
// NOT an Accounts Receivable figure.
export interface BillingAccount {
  id: string
  school_id?: string
  currency: string
  label: string
  status: string
  members: string[]
  derived_credit: number | string
  created_at?: string | null
  closed_at?: string | null
}

export interface BillingAccountPayload {
  label: string
  currency?: string
  members?: string[]
}

// ADR-050 (S3) — one account credit applied to one invoice, or the audited
// reversal row (a new row that references the original; nothing is edited).
export interface PaymentAllocation {
  id: string
  school_id?: string
  billing_account_id: string
  invoice_id: string
  amount: number | string
  actor_id: string
  reason: string
  created_at?: string | null
  reversal_of_id?: string | null
}

export interface PaymentAllocationPayload {
  invoice_id: string
  amount: number
  reason: string
}

// ADR-050 A-7 — the automatic FIFO proposal. Read-only: it writes nothing
// and reserves nothing; confirmation is a separate POST.
export interface AllocationProposalLine {
  invoice_id: string
  number: string
  due_date: string
  balance: number | string
  proposed_amount: number | string
}

export interface AllocationProposal {
  billing_account_id: string
  available_credit: number | string
  remaining_credit: number | string
  lines: AllocationProposalLine[]
}

// POST /finance/contracts (extra=forbid; creates the contract + first
// invoice; currency defaults DZD; total = base - discount + fee >= 0).
export interface FinanceContractPayload {
  enrollment_id: string
  currency?: string
  base_amount: number
  discount_amount?: number
  // P2 — required by the backend when discount_amount > 0.
  discount_reason?: string
  registration_fee?: number
  monthly_amount?: number
  due_date: string
}

// ADR-048 — POST /finance/billing-periods/{period}/invoices (dry_run
// previews without writing; the period is YYYY-MM).
export interface BillingPeriodPreviewInvoice {
  contract_id: string
  number: string
  amount: number | string
  due_date: string
  period_start: string
  period_end: string
}

export interface BillingPeriodResult {
  period: string
  period_start: string
  period_end: string
  dry_run: boolean
  issued: number
  skipped_existing: number
  skipped_not_active: number
  invoices: FinanceInvoice[]
  preview: BillingPeriodPreviewInvoice[]
}

// POST /finance/invoices/{id}/payments (extra=forbid; amount <= balance;
// method CASH|CHEQUE|CARD|BANK_TRANSFER|ONLINE|WALLET).
export interface FinancePaymentPayload {
  amount: number
  method: 'CASH' | 'CHEQUE' | 'CARD' | 'BANK_TRANSFER' | 'ONLINE' | 'WALLET'
  reference?: string | null
}

// POST /finance/refunds (extra=forbid; reason + idempotency_key required;
// recording only — EduNova never executes money movement).
export interface FinanceRefundPayload {
  invoice_id: string
  amount: number
  reason: string
  idempotency_key: string
  // S7 — optional cause token, optional payment anchor (must belong to the
  // invoice; the refundable ceiling is that payment minus its refunds).
  reason_code?: RefundReasonCode | null
  payment_id?: string | null
  return_method?: string | null
  external_reference?: string | null
}

// S5 (F-DP-04) — book sales. One sale is one financial obligation on the
// enrollment's existing ACTIVE contract, expressed as a BOOKS-only invoice.
// The unit price is captured per line from the request (never the
// catalogue); there is no stock movement.
export interface FinanceBookSaleItemPayload {
  product_entity_id: string
  quantity: number
  unit_amount: number
}

export interface FinanceBookSalePayload {
  enrollment_id: string
  items: FinanceBookSaleItemPayload[]
}

export interface FinanceBookSaleItem {
  product_entity_id: string
  product_version_id?: string | null
  product_name: string
  quantity: number
  unit_amount: number | string
  line_amount: number | string
}

export interface FinanceBookSale {
  id: string
  school_id?: string
  student_id: string
  enrollment_id: string
  contract_id: string
  invoice_id: string
  currency: string
  total_amount: number | string
  sold_at: string
  sold_by?: string | null
  created_at?: string | null
  items: FinanceBookSaleItem[]
}

export interface Paginated<T> {
  items: T[]
  total?: number
  limit?: number
  offset?: number
}

// --- Admission BC (app/api/v1/admission.py + app/schemas/admission.py;
// root-mounted /admission-requests — no trailing slash; ADR-033).
// Status: the ADR-033 §19.3 nine-state pipeline (Amendment A1), which
// SUPERSEDES the three-state model — ENROLLED/DECLINED/CANCELLED are
// terminal, WAITING/DEFERRED are not, and there is no reopen edge.
export type AdmissionStatusValue =
  | 'NEW'
  | 'WAITING'
  | 'CONTACT_SCHEDULED'
  | 'CONTACTED'
  | 'CONFIRMED'
  | 'DEFERRED'
  | 'ENROLLED'
  | 'DECLINED'
  | 'CANCELLED'

export interface AdmissionRequest {
  id: string
  school_id?: string
  first_name: string
  last_name: string
  // ACT-04 (§3.3, P-07): the Arabic name as the applicant wrote it. Optional
  // for good — Latin stays the required pair — and NEVER derived from the Latin
  // fields above: P-07 forbids transliteration and auto-fill in terms, so a
  // request may carry Latin only, both, or (server-side) neither Arabic field.
  first_name_ar?: string | null
  last_name_ar?: string | null
  subject_id?: string | null
  program_id: string
  level_id: string
  status: AdmissionStatusValue
  email?: string | null
  phone?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  // ACT-27 (ADR-037 §18.6): the identity-only guardian reference — an id and
  // nothing more. The two free-text columns above are **not** deprecated and
  // are never synchronised with it in either direction: a request may carry
  // one, the other, both or neither. Nullable for good, because making it
  // required would move guardian ownership into Admission (ADR-033 R-4).
  guardian_id?: string | null
  // ACT-01 (OWNER DECISION 2): the relationship of the referenced guardian to
  // the applicant. Belongs to `guardian_id` — the structured reference that
  // becomes a `student_guardians` row — and not to the free-text pair above,
  // which takes part in no link. Null while a request references a guardian
  // whose relationship intake never captured; `missing_intake_data` says so.
  guardian_relationship?: GuardianRelationshipValue | null
  // ACT-01 (OWNER DECISION 1): the applicant's gender, as captured. NOT
  // defaulted anywhere in this client: null means "not captured", never MALE.
  gender?: GenderValue | null
  student_id?: string | null
  // ACT-01 (OWNER DECISION 3): what this request still owes before it can
  // materialize a Student, named field by field. Server-computed and
  // read-only. An empty array means nothing is owed; a non-empty one is the
  // exact list the operator must supply, and is never resolved by a default.
  missing_intake_data?: string[]
  // ACT-05 (ADR-033 §19.5): forward traceability — the enrollment this request
  // ended at. NULL until the request reaches ENROLLED, and read-only: ACT-22
  // populates it from the enrollment the Enrollment BC created on request.
  enrollment_id?: string | null
  // ACT-19 (ADR-033 §19.5): the current OPEN follow-up date — a stored
  // projection of the latest contact attempt, written server-side only by
  // schedule-contact/record-contact. Read-only here: it is absent from
  // AdmissionCreatePayload because a change is a new attempt, never an edit.
  next_follow_up_date?: string | null
  created_at?: string | null
  updated_at?: string | null
}

// POST /admission-requests body (extra=forbid; server writes tenant_id).
export interface AdmissionCreatePayload {
  first_name: string
  last_name: string
  // ACT-13: sent when the operator typed one, omitted-as-null when they did
  // not. The form never fills these from the Latin inputs (P-07).
  first_name_ar?: string | null
  last_name_ar?: string | null
  subject_id?: string | null
  program_id: string
  level_id: string
  email?: string | null
  phone?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  // ACT-27 — the operator's guardian selection, or null. Set by picking an
  // existing guardian; never inferred from `guardian_phone`, and never a
  // guardian object (§18.6 — Admission links, it does not own).
  guardian_id?: string | null
  // ACT-01 (OWNER DECISION 2): the relationship of the guardian named by
  // `guardian_id` to the applicant. Required *by the form* whenever a guardian
  // is referenced, because it becomes `student_guardians.relationship` (NOT
  // NULL) when the Student is materialized. Never inferred — not from the
  // guardian's name, not from the free-text pair, and never defaulted to
  // OTHER. Sending it without `guardian_id` is refused by the server.
  guardian_relationship?: GuardianRelationshipValue | null
  // ACT-01 (OWNER DECISION 1): the applicant's gender. The Admission form
  // requires an explicit choice — `students.gender` is NOT NULL and the
  // mandate forbids a default, so there is no `|| 'MALE'` anywhere on the
  // path from this field to the Student row.
  gender?: GenderValue | null
  student_id?: string | null
}

// ACT-01 — POST /admission-requests/{id}/student body (extra=forbid).
//
// **An empty body is the normal request**: a request captured through the
// ACT-01 intake already holds its gender and relationship, so the caller
// asserts nothing and a retry is a no-op that returns the same Student.
//
// The two fields are OWNER DECISION 3's operator-supply path and nothing else
// — for a request CONFIRMED before ACT-01, whose intake never captured them.
// A value sent here is recorded on the admission request as well as used, so
// the Student's gender always traces back to the Admission row it came from.
// A value that contradicts one already captured is refused, never substituted.
export interface StudentMaterializationPayload {
  gender?: GenderValue | null
  guardian_relationship?: GuardianRelationshipValue | null
}

// ACT-06 (BR-108): one row of the add-only note history. There is no update
// and no delete route behind this shape — a note is a fact that was recorded,
// so `AdmissionDetail` renders it read-only and offers no edit affordance
// (ACT-13 field 12). Ordering is the server's: created_at ascending.
export interface AdmissionNote {
  id: string
  school_id?: string
  admission_request_id: string
  content: string
  created_by?: string | null
  created_at?: string | null
}

// ACT-21 (ADR-033 §19.5): the management-decision record. Six ratified
// values, and NOT the ACT-20 recommendation labels — ADR-033:466 is the
// authority. `reject` records a management judgment; it does NOT decline the
// request, and `delay` does not defer it: those two edges stay reachable only
// through their own §19.4 transitions.
export type AdmissionManagementDecisionValue =
  | 'open_group'
  | 'delay'
  | 'reject'
  | 'merge'
  | 'open_multiple'
  | 'split'

// One recorded decision. Ten fields — the §19.5 set exactly, with no
// `version` (ADR-028 P4) and `school_id` mirroring tenant_id (ADR-027).
export interface AdmissionManagementDecision {
  id: string
  school_id?: string
  admission_request_id: string
  decision: AdmissionManagementDecisionValue
  decided_by?: string | null
  decided_at: string
  rationale?: string | null
  program_id: string
  level_id: string
  // The point-in-time count of unmet demand for this program/level the
  // decision was taken against — a count, with no threshold, label or advice
  // attached (demand aggregation is ACT-20's, and it is blocked).
  pending_demand_count: number
}

// POST body (extra=forbid). Only these two fields: program_id, level_id and
// pending_demand_count are resolved server-side so a client cannot assert its
// own figure, decided_at/decided_by are the server's, and there is no
// recommendation to reference (§19.8) and no side effect to opt into.
export interface AdmissionManagementDecisionPayload {
  decision: AdmissionManagementDecisionValue
  rationale?: string | null
}

// ACT-17 (ADR-033 §19.5): one row of the permanent transition log. Append-only
// — there is no PATCH and no DELETE behind this shape, because waiting,
// deferred and declined applicants remain in history and history is never
// silently deleted (OD-1 items 4 and 5). Ordering is the server's,
// `changed_at` ascending, so the log reads as a record rather than a feed.
//
// `from_status` is null for the row that recorded creation; every later row has
// both ends. Nothing here is derived: the log is written inside the same unit of
// work as the transition it describes, so a status shown on the request and the
// last row of this list cannot disagree.
export interface AdmissionStatusHistoryEntry {
  id: string
  school_id?: string
  admission_request_id: string
  from_status?: AdmissionStatusValue | null
  to_status: AdmissionStatusValue
  changed_by?: string | null
  changed_at: string
  reason?: string | null
}

// ACT-18 (ADR-033 §19.5, BR-105/109): one contact attempt. Append-only, and the
// **source of truth** for the follow-up date — `AdmissionRequest.next_follow_up_date`
// is a stored projection of the latest attempt, never the other way round.
//
// A scheduled attempt has `result: null` (the contact has not happened yet); a
// recorded one carries the operator's free text. There is no vocabulary of
// result values, and none is invented client-side: §19.7 ratified none, so a
// dropdown of outcomes here would be a business rule nobody wrote. BR-109 — "a
// person may be contacted multiple times" — is why this is a list.
export interface AdmissionContactAttempt {
  id: string
  school_id?: string
  admission_request_id: string
  attempted_at: string
  attempted_by?: string | null
  result?: string | null
  notes?: string | null
  next_follow_up_date?: string | null
}

/** POST /{id}/schedule-contact (extra=forbid). The date is required — §19.4:
 *  "a scheduled date is required" — and `result` is deliberately absent,
 *  because the contact has not happened yet. */
export interface AdmissionContactSchedulePayload {
  next_follow_up_date: string
  notes?: string | null
}

/** POST /{id}/record-contact (extra=forbid). `result` is required free text
 *  (no ratified vocabulary), and `next_follow_up_date` is optional: a contact
 *  that needs no further call sets none, and nothing defaults one in. */
export interface AdmissionContactRecordPayload {
  result: string
  notes?: string | null
  next_follow_up_date?: string | null
}

/** POST /{id}/confirm | /defer | /decline | /queue-for-follow-up. The whole
 *  body is optional, and the reason belongs to the transition that happened —
 *  it is never an edit of an earlier row (§19.5). */
export interface AdmissionTransitionPayload {
  reason?: string | null
}

// ACT-24 (ADR-033 §20.6, Amendment A2): placement test, result and recommended
// level. Three tables, three write bodies, three read models — and no score,
// band or grade anywhere among them. §20.6: "`recommended_level_id` is chosen
// by whoever records the result, `raw_outcome` is free text beside it, and **no
// derivation logic may be written** — not a band table, not a threshold
// constant, not a mapping function, not a default."
//
// So these types carry no numeric outcome field on purpose. A `score?: number`
// here would be the client half of a mapping nobody has ratified, and §20.10
// item 2 leaves scoring undecided.
export type PlacementTestStatusValue = 'SCHEDULED' | 'COMPLETED' | 'CANCELLED'

// One scheduled test. Ten fields — the authorized column set minus `version`
// (ADR-028 P4), with `school_id` mirroring tenant_id (ADR-027). The applicant
// is reached through `admission_request_id` and never copied (R-4).
export interface PlacementTest {
  id: string
  school_id?: string
  admission_request_id: string
  // Read off the request server-side, so the anchor cannot disagree with the
  // applicant's own program — not a client input.
  program_id: string
  // The Program flag as it stood at scheduling time (§20.5 rules 2 and 4), not
  // a live read. The two may legitimately disagree and neither overrides the
  // other; no "placement satisfied" field is computed from either, because the
  // gate is a precondition of Confirm (§20.7), not a property of this row.
  requires_flag_at_scheduling: boolean
  status: PlacementTestStatusValue
  scheduled_date?: string | null
  created_by?: string | null
  created_at?: string | null
  updated_at?: string | null
}

// POST body (extra=forbid). One optional field: `scheduled_date` is nullable in
// §20.6 and has no default, since inventing "today" would assert a scheduling
// fact nobody stated. program_id, requires_flag_at_scheduling and status are all
// resolved server-side.
export interface PlacementTestCreatePayload {
  scheduled_date?: string | null
}

// The recorded result. `recommended_level_id` is returned exactly as recorded
// and is never replaced by the level of a later override — an override is
// recorded beside the recommendation, never over it. There is no `applied` or
// `effective_level_id` field: OD-2 makes the recommendation advice, and E-1
// forbids Admission to touch enrollment at all.
export interface PlacementResult {
  id: string
  school_id?: string
  placement_test_id: string
  recommended_level_id: string
  // Free text, bounded at 2000, never parsed — "not a score, not a grade, not
  // a band" (§20.6).
  raw_outcome?: string | null
  recorded_by?: string | null
  recorded_at?: string | null
  created_at?: string | null
  updated_at?: string | null
}

// POST body (extra=forbid). `recommended_level_id` is required: it is the human
// judgment the row exists to record, and §20.6 forbids a default level to fall
// back on when it is absent.
export interface PlacementResultCreatePayload {
  recommended_level_id: string
  raw_outcome?: string | null
}

// One recorded override. Append-only: there is no update payload and no delete
// method, because §20.6 rules that "**No UPDATE and no DELETE path may exist at
// any layer**" — a superseded override stays visible beside the one that
// followed it. The recommended level is deliberately absent from this shape; a
// payload carrying both would read as a diff to apply.
export interface PlacementLevelOverride {
  id: string
  school_id?: string
  placement_result_id: string
  overridden_to_level_id: string
  decided_at: string
  reason?: string | null
  decided_by?: string | null
  created_at?: string | null
}

// POST body (extra=forbid). The recommendation is not an input to its own
// override, and there is no supersession pointer: §20.10 item 5 has not ruled
// whether an override may itself be overridden, so no field asserts that it may.
export interface PlacementLevelOverrideCreatePayload {
  overridden_to_level_id: string
  reason?: string | null
}

// ---------------------------------------------------------------------------
// ACT-26 — guardian identity and the guardian-student link (ADR-037 §18,
// Amendment A1).
//
// The guardian is a **first-class row**, not a pair of free-text columns:
// `students.guardian_name` / `guardian_phone` stay exactly where they are and
// nothing synchronises the two representations in either direction (§18.6).
// Both cardinalities are real — many guardians for one student, many students
// for one guardian (§18.2 ruling 2) — which is why the link has its own shape
// below and its own two list directions.
//
// Withheld on purpose, and not to be added "for later": no `email` on the
// guardian (R-9 names it), no `status`/`is_active` (a guardian has no
// lifecycle), no `is_primary`/`is_emergency_contact`/`can_pick_up` on the link
// (§18.10 item 4 leaves all three undecided), no `family_id`/`household`, and
// nothing financial — no payer, billing, account, balance or discount field
// (§18.7 — OD-8 in terms). `version` never crosses the boundary (ADR-028 P4).
// ---------------------------------------------------------------------------

export type GuardianRelationshipValue = 'FATHER' | 'MOTHER' | 'OTHER'

/** The three ratified labels (§18.5), PG name-tokens verbatim (R-8).
 *  Order here is presentation only — **no label is a rank** (§18.10 item 4). */
export const GUARDIAN_RELATIONSHIPS: GuardianRelationshipValue[] = [
  'FATHER',
  'MOTHER',
  'OTHER',
]

export interface Guardian {
  id: string
  school_id?: string
  full_name: string
  full_name_ar?: string | null
  phone?: string | null
  created_at?: string | null
  updated_at?: string | null
}

/** POST /guardians and PUT /guardians/{id} (extra=forbid). A name is the only
 *  required field; the Arabic name is independent and never derived from
 *  `full_name` (P-07). There is no delete payload — §18.10 item 2 retains an
 *  unlinked guardian — and no merge payload (§18.10 item 1). */
export interface GuardianPayload {
  full_name: string
  full_name_ar?: string | null
  phone?: string | null
}

/** One link row, with its guardian composed in at read time. */
export interface StudentGuardian {
  id: string
  school_id?: string
  student_id: string
  guardian_id: string
  relationship: GuardianRelationshipValue
  guardian?: Guardian | null
  created_by?: string | null
  created_at?: string | null
  updated_at?: string | null
}

/** POST /students/{id}/guardians. Re-posting an existing pair with a different
 *  `relationship` is the in-place correction §18.5 authorizes; with the same
 *  one the server answers 409. */
export interface StudentGuardianLinkPayload {
  guardian_id: string
  relationship: GuardianRelationshipValue
}
