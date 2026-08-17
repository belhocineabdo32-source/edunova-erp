// EduNova Frontend Pilot — API client.
// Consumes the certified v2.0.0 backend REST API. The frontend NEVER
// supplies tenant_id as an authority — tenant is resolved server-side
// from the JWT. Authorization is enforced by the backend; the client
// only surfaces backend errors.

export interface ApiError {
  code: string
  message: string
  details?: Record<string, unknown> | null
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

// Identity paths that genuinely live under /api/v1.
const IDENTITY_PATHS = new Set<string>([
  '/auth/login',
  '/auth/refresh',
  '/auth/logout',
  '/users/me',
  '/tenants/switch',
])

export function resolvePath(path: string): string {
  if (!path.startsWith(IDENTITY_API_PREFIX)) return path
  const rest = path.slice(IDENTITY_API_PREFIX.length)
  return IDENTITY_PATHS.has(rest) ? path : rest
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
    // Refresh flow is wired at the auth layer (ADR-043); the token is held
    // in memory here for that flow.
    return this.refresh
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
    if (this.token) {
      headers.Authorization = `Bearer ${this.token}`
    }

    let response: Response
    try {
      response = await fetch(`${API_BASE}${resolvePath(path)}`, {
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

    // Structured ErrorResponse convention (identity/exceptions.py)
    const err = (payload as { detail?: { code?: string; message?: string; details?: Record<string, unknown> | null } })
    const code = err?.detail?.code ?? 'HTTP_ERROR'
    const message = err?.detail?.message ?? `Request failed (${response.status})`
    return { ok: false, status: response.status, error: { code, message, details: err?.detail?.details } }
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
    if (this.token) headers.Authorization = `Bearer ${this.token}`
    let response: Response
    try {
      response = await fetch(`${API_BASE}${resolvePath(path)}`, {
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
    return { ok: false, status: response.status, error: { code, message, details: err?.detail?.details } }
  }

  // ADR-045 T3 — binary retrieval (official-document download).
  async getBinary(path: string): Promise<ApiResult<Blob>> {
    const headers: Record<string, string> = { Accept: 'application/octet-stream' }
    if (this.token) headers.Authorization = `Bearer ${this.token}`
    let response: Response
    try {
      response = await fetch(`${API_BASE}${resolvePath(path)}`, { method: 'GET', headers })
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
    return { ok: false, status: response.status, error: { code, message, details: err?.detail?.details } }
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

  confirmAdmissionEnrollment(id: string, enrollmentId: string, studentId?: string | null): Promise<ApiResult<AdmissionRequest>> {
    return this.post<AdmissionRequest>(`/api/v1/admission-requests/${id}/enroll`, {
      enrollment_id: enrollmentId,
      student_id: studentId ?? null,
    })
  }

  addAdmissionNote(id: string, content: string): Promise<ApiResult<{ id: string; school_id?: string; admission_request_id: string; content: string; created_by?: string | null; created_at?: string | null }>> {
    return this.post(`/api/v1/admission-requests/${id}/notes`, { content })
  }

  // Assessment BC (root-mounted /assessments).
  listAssessments(): Promise<ApiResult<Assessment[]>> {
    return this.get<Assessment[]>('/api/v1/assessments')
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

  listInvoices(): Promise<ApiResult<FinanceInvoice[]>> {
    return this.get<FinanceInvoice[]>('/api/v1/finance/invoices')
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

// POST /students body (StudentCreate — extra=forbid; no status; created
// students land ACTIVE). PUT /students/{id} accepts the same fields,
// all optional (StudentUpdate) — the edit form sends the full field set.
export interface StudentPayload {
  student_code: string
  first_name: string
  last_name: string
  gender: 'MALE' | 'FEMALE'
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
  branch?: string | null
  min_capacity?: number
  max_capacity?: number
  status?: string
  is_active?: boolean
  school_id?: string
  created_at?: string | null
  updated_at?: string | null
}

export type GroupStatusValue = 'PLANNING' | 'OPEN' | 'ACTIVE' | 'PAUSED' | 'COMPLETED' | 'ARCHIVED'

// POST /groups body (GroupCreate — extra=forbid; subject/program/level
// required; status default PLANNING; min<=max validated). PUT /groups/{id}
// (GroupUpdate) accepts the same fields all-optional.
export interface GroupPayload {
  code: string
  name: string
  branch?: string | null
  min_capacity?: number
  max_capacity?: number
  status?: GroupStatusValue
  is_active?: boolean
  subject_id?: string
  program_id?: string
  level_id?: string
}

export interface Enrollment {
  id: string
  student_id: string
  subject_id?: string
  program_id?: string
  level_id?: string
  level_code?: string
  level_name?: string
  group_id?: string | null
  current_group_id?: string | null
  status?: string
  version?: number
}

// POST /enrollments body (EnrollmentCreate — extra=forbid;
// student/subject/program/level ids + level_code/level_name required;
// group_id optional; initial_status PENDING|WAITING_PLACEMENT|WAITING_PAYMENT).
export interface EnrollmentPayload {
  student_id: string
  subject_id: string
  program_id: string
  level_id: string
  level_code: string
  level_name: string
  group_id?: string | null
  initial_status?: 'PENDING' | 'WAITING_PLACEMENT' | 'WAITING_PAYMENT'
}

export interface ReferenceItem {
  id: string
  code: string
  name: string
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
  created_at: string
  updated_at: string
}

export interface ProgramPayload {
  code: string
  name: string
  description?: string | null
  display_order?: number
  is_active?: boolean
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
  program_id: string
  level_id: string
  status: AssessmentStatusValue
  group_id?: string | null
  scheduled_date?: string | null
  created_at?: string | null
  updated_at?: string | null
  results: AssessmentResult[]
  notes: AssessmentNote[]
}

// POST /assessments body (extra=forbid; student_ids min 1).
export interface AssessmentCreatePayload {
  program_id: string
  level_id: string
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
  payments: FinancePayment[]
}

export interface FinanceContract {
  id: string
  school_id?: string
  enrollment_id: string
  currency: string
  base_amount: number | string
  discount_amount: number | string
  registration_fee: number | string
  status: string
  created_at?: string | null
  invoices: FinanceInvoice[]
}

export interface FinanceRefund {
  id: string
  school_id?: string
  contract_id: string
  invoice_id: string
  payment_id?: string | null
  amount: number | string
  reason: string
  status: string
  return_method?: string | null
  external_reference?: string | null
  created_at?: string | null
}

// POST /finance/contracts (extra=forbid; creates the contract + first
// invoice; currency defaults DZD; total = base - discount + fee >= 0).
export interface FinanceContractPayload {
  enrollment_id: string
  currency?: string
  base_amount: number
  discount_amount?: number
  registration_fee?: number
  due_date: string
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
  return_method?: string | null
  external_reference?: string | null
}

export interface Paginated<T> {
  items: T[]
  total?: number
  limit?: number
  offset?: number
}

// --- Admission BC (app/api/v1/admission.py + app/schemas/admission.py;
// root-mounted /admission-requests — no trailing slash; ADR-033).
// Status: NEW → ENROLLED (terminal) | CANCELLED (terminal).
export type AdmissionStatusValue = 'NEW' | 'ENROLLED' | 'CANCELLED'

export interface AdmissionRequest {
  id: string
  school_id?: string
  first_name: string
  last_name: string
  program_id: string
  level_id: string
  status: AdmissionStatusValue
  email?: string | null
  phone?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  student_id?: string | null
  created_at?: string | null
  updated_at?: string | null
}

// POST /admission-requests body (extra=forbid; server writes tenant_id).
export interface AdmissionCreatePayload {
  first_name: string
  last_name: string
  program_id: string
  level_id: string
  email?: string | null
  phone?: string | null
  guardian_name?: string | null
  guardian_phone?: string | null
  student_id?: string | null
}
