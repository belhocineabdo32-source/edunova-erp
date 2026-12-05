// REPAIR-03 — operator-facing permission language.
//
// The application gates on canonical permission codes (`curricula.view`,
// `finance.contract_create`, …). Those codes are the authorization contract and
// this module does not touch them: it is a PRESENTATION map, in the same spirit
// as `STATUS_LABELS` in components/ui.tsx — canonical token in, operator
// sentence out. Nothing here reads or decides authorization; the gate has
// already said no by the time any of these functions is called.
//
// Two leak paths existed before this module and both now come through here:
//
//   1. STATIC — screens hardcoded the code into prose:
//        "You need enrollments.view to view enrollments."
//   2. DYNAMIC — the backend's own 403 body is rendered verbatim. FastAPI's
//      `require_permission` raises `Permission required: teaching.view`, the
//      API client lifts that string into `error.message`, and ~190 call sites
//      render it. `humanizeAuthorizationError` rewrites it at the one boundary
//      where the wire message becomes UI text, so no screen has to know.
//
// The rule for an unrecognised code is not "transform it" but "say nothing
// about it": an operator who reads `foo.bar` has learnt nothing, so an unknown
// code degrades to GENERIC_DENIAL rather than leaking the identifier.

/**
 * One canonical permission code, as an operator would say it.
 *
 * Split into `action` + `object` rather than a single sentence so several
 * codes compose into real English: three `*.view` codes become
 * "view subjects, programs and levels", not three repeated clauses.
 */
export interface PermissionPhrase {
  action: string
  object?: string
}

export const GENERIC_DENIAL = "You don't have permission to perform this action."

/**
 * "School Admin" is the canonical role name the platform actually seeds
 * (backend/scripts/seed_identity_roles.py), so that is what an operator is
 * told to look for — no invented job title.
 */
export const CONTACT_HINT = 'Contact a School Admin if you need access.'

/**
 * Every permission code the frontend gates on, in EduNova's own vocabulary.
 *
 * Codes are canonical and unmodified — this is a lookup table, not a rename.
 * `curricula.view` and `curriculum.view` are two distinct shipped codes that
 * mean the same thing to an operator, so both map to the same phrase; that is
 * a presentation fact about the two codes, not a merge of them.
 */
export const PERMISSION_PHRASES: Readonly<Record<string, PermissionPhrase>> = {
  'academic_years.view': { action: 'view', object: 'academic years' },
  'academic_years.create': { action: 'add', object: 'academic years' },
  'academic_years.update': { action: 'edit', object: 'academic years' },

  'admission.view': { action: 'view', object: 'admissions' },
  'admission.create': { action: 'create', object: 'admission requests' },
  'admission.cancel': { action: 'cancel', object: 'admission requests' },
  'admission.decide': { action: 'decide on', object: 'admission requests' },
  'admission.enroll': { action: 'enroll a student from an admission' },

  'assessment.view': { action: 'view', object: 'assessments' },
  'assessment.create': { action: 'create', object: 'assessments' },
  'assessment.update': { action: 'edit', object: 'assessments' },
  'assessment.grade': { action: 'grade', object: 'assessments' },
  'assessment.result': { action: 'record', object: 'assessment results' },

  'attendance.view': { action: 'view', object: 'attendance' },
  'attendance.create': { action: 'create', object: 'learning sessions' },
  'attendance.record': { action: 'record', object: 'attendance' },

  'books.view': { action: 'view', object: 'books' },
  'books.manage': { action: 'manage', object: 'books' },

  'certificate.view': { action: 'view', object: 'certificates' },
  'certificate.issue': { action: 'issue', object: 'certificates' },
  'certificate.reissue': { action: 'reissue', object: 'certificates' },
  'certificate.revoke': { action: 'revoke', object: 'certificates' },
  'certificate.download': { action: 'download', object: 'certificates' },

  'classes.view': { action: 'view', object: 'classes' },
  'classes.create': { action: 'add', object: 'classes' },
  'classes.update': { action: 'edit', object: 'classes' },

  'curricula.view': { action: 'view', object: 'curricula' },
  'curriculum.view': { action: 'view', object: 'curricula' },
  'curriculum.create': { action: 'add', object: 'curricula' },
  'curriculum.update': { action: 'edit', object: 'curricula' },
  'curriculum.delete': { action: 'delete', object: 'curricula' },

  'document.view': { action: 'view', object: 'documents' },
  'document.generate': { action: 'generate', object: 'documents' },
  'document.download': { action: 'download', object: 'documents' },

  'enrollments.view': { action: 'view', object: 'enrollments' },
  'enrollments.create': { action: 'enroll', object: 'students' },
  'enrollments.update': { action: 'update', object: 'enrollments' },
  'enrollments.delete': { action: 'delete', object: 'enrollments' },

  'finance.contract_view': { action: 'view', object: 'contracts' },
  'finance.contract_create': { action: 'create', object: 'contracts' },
  'finance.contract_cancel': { action: 'cancel', object: 'contracts' },
  'finance.invoice_view': { action: 'view', object: 'invoices' },
  'finance.invoice_create': { action: 'create', object: 'invoices' },
  'finance.payment_view': { action: 'view', object: 'payments' },
  'finance.payment_record': { action: 'record', object: 'payments' },
  'finance.refund_view': { action: 'view', object: 'refunds' },
  'finance.refund_create': { action: 'issue', object: 'refunds' },
  'finance.book_sale_view': { action: 'view', object: 'book sales' },
  'finance.book_sale_create': { action: 'record', object: 'book sales' },
  'finance.billing_account_view': { action: 'view', object: 'billing accounts' },
  'finance.billing_account_create': { action: 'manage', object: 'billing accounts' },
  'finance.billing_account_close': { action: 'close', object: 'billing accounts' },
  'finance.payment_allocate': { action: 'allocate', object: 'payments' },
  'finance.allocation_view': { action: 'view', object: 'allocations' },

  'groups.view': { action: 'view', object: 'groups' },
  'groups.create': { action: 'create', object: 'groups' },
  'groups.update': { action: 'edit', object: 'groups' },
  'groups.delete': { action: 'delete', object: 'groups' },

  'levels.view': { action: 'view', object: 'levels' },
  'levels.create': { action: 'add', object: 'levels' },
  'levels.update': { action: 'edit', object: 'levels' },
  'levels.delete': { action: 'delete', object: 'levels' },

  'operational_form.view': { action: 'view', object: 'operational forms' },
  'operational_form.create': { action: 'add', object: 'operational forms' },
  'operational_form.update': { action: 'edit', object: 'operational forms' },
  'operational_form.generate': { action: 'generate', object: 'operational forms' },

  'programs.view': { action: 'view', object: 'programs' },
  'programs.create': { action: 'add', object: 'programs' },
  'programs.update': { action: 'edit', object: 'programs' },
  'programs.delete': { action: 'delete', object: 'programs' },

  'receipt.view': { action: 'view', object: 'receipts' },
  'receipt.generate': { action: 'generate', object: 'receipts' },
  'receipt.download': { action: 'download', object: 'receipts' },

  'report.view': { action: 'view', object: 'reports' },
  'report.create': { action: 'add', object: 'reports' },
  'report.update': { action: 'edit', object: 'reports' },
  'report.generate': { action: 'generate', object: 'reports' },
  'report.export': { action: 'export', object: 'reports' },

  'scopes.view': { action: 'view', object: 'scopes' },
  'scopes.create': { action: 'add', object: 'scopes' },
  'scopes.update': { action: 'edit', object: 'scopes' },
  'scopes.delete': { action: 'delete', object: 'scopes' },

  'students.view': { action: 'view', object: 'students' },
  'students.create': { action: 'add', object: 'students' },
  'students.update': { action: 'edit', object: 'students' },

  'subjects.view': { action: 'view', object: 'subjects' },
  'subjects.create': { action: 'add', object: 'subjects' },
  'subjects.update': { action: 'edit', object: 'subjects' },

  'teachers.view': { action: 'view', object: 'teachers' },
  'teachers.create': { action: 'add', object: 'teachers' },
  'teachers.update': { action: 'edit', object: 'teachers' },
  'teachers.compensation.view': { action: 'view', object: 'teacher compensation' },

  'teaching.view': { action: 'view', object: 'the schedule' },
  'teaching.create': { action: 'schedule', object: 'lessons' },
  'teaching.update': { action: 'update', object: 'lessons' },
  'teaching.record_attendance': { action: 'record', object: 'attendance' },

  'template.view': { action: 'view', object: 'templates' },
  'template.create': { action: 'add', object: 'templates' },
  'template.update': { action: 'edit', object: 'templates' },
  'template.publish': { action: 'publish', object: 'templates' },
  'template.retire': { action: 'retire', object: 'templates' },
}

/** The phrase for a canonical code, or `null` when the code is unknown. */
export function permissionPhrase(code: string): PermissionPhrase | null {
  return PERMISSION_PHRASES[code] ?? null
}

/** "a", "a and b", "a, b and c" — the serial comma the UI already uses. */
function joinList(parts: readonly string[]): string {
  if (parts.length <= 1) return parts[0] ?? ''
  return `${parts.slice(0, -1).join(', ')} and ${parts[parts.length - 1]}`
}

const asList = (codes: string | readonly string[]): readonly string[] =>
  typeof codes === 'string' ? [codes] : codes

/**
 * The action clause for one or more codes — "view subjects, programs and
 * levels" — or `null` when not one code is recognised.
 *
 * Codes sharing an action collapse onto it, in first-appearance order, so the
 * operator reads a sentence rather than a list of gate names. Unknown codes
 * are dropped: they contribute no meaning and must not appear verbatim.
 */
export function permissionActionText(codes: string | readonly string[]): string | null {
  const byAction = new Map<string, string[]>()
  for (const code of asList(codes)) {
    const phrase = permissionPhrase(code)
    if (!phrase) continue
    const objects = byAction.get(phrase.action) ?? []
    if (phrase.object && !objects.includes(phrase.object)) objects.push(phrase.object)
    byAction.set(phrase.action, objects)
  }
  if (byAction.size === 0) return null
  const clauses = [...byAction].map(([action, objects]) =>
    objects.length > 0 ? `${action} ${joinList(objects)}` : action,
  )
  return joinList(clauses)
}

/**
 * The operator-facing denial sentence for one or more permission codes.
 *
 * Never contains a permission identifier: an unrecognised code yields
 * GENERIC_DENIAL. Pass `contact` where the operator has somewhere to go —
 * a blocked screen — and leave it off for an inline note beside a field.
 */
export function permissionDenied(
  codes: string | readonly string[],
  opts: { contact?: boolean } = {},
): string {
  const action = permissionActionText(codes)
  const core = action ? `You don't have permission to ${action}.` : GENERIC_DENIAL
  return opts.contact ? `${core} ${CONTACT_HINT}` : core
}

/**
 * A short inline note for a value the operator cannot read — the "— name
 * requires levels.view" placeholders that used to sit in table cells.
 *
 * Phrased so it reads as one clause after the separator the call sites already
 * print ("View enrollment — number hidden without permission to view
 * enrollments") and so it holds for a plural noun as well as a singular one.
 */
export function permissionRequiredNote(
  codes: string | readonly string[],
  noun = 'name',
): string {
  const action = permissionActionText(codes)
  return action
    ? `${noun} hidden without permission to ${action}`
    : `${noun} hidden without permission`
}

// The two shapes the backend's own authorization dependencies emit
// (app/api/v1/identity/dependencies.py): `require_permission` and
// `require_any_permission`. Matching the prefix is what makes the rewrite
// precise — every OTHER 403 the platform raises is already written for a
// human ("You do not have access to this group") and passes through untouched.
const WIRE_PREFIX = /^\s*(?:permission required|any of permissions required)\s*:\s*/i
const CODE_TOKEN = /[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+/g

/** True when `text` names a permission code the frontend knows. */
export function containsKnownPermissionCode(text: string): boolean {
  return (text.match(CODE_TOKEN) ?? []).some((token) => token in PERMISSION_PHRASES)
}

/**
 * Rewrite an authorization failure's wire message as operator language.
 *
 * Applied once, where the API client turns an HTTP error body into
 * `error.message`, so every screen that renders that string is covered
 * without changing how any of them handles the 403 itself. The status and
 * the error code are untouched — only the human sentence changes.
 *
 * Non-403 responses and 403s that never mention a permission code are
 * returned verbatim: this narrows what the operator reads, never what the
 * application decides.
 */
export function humanizeAuthorizationError(status: number, message: string): string {
  if (status !== 403) return message
  if (WIRE_PREFIX.test(message)) {
    const codes = message
      .replace(WIRE_PREFIX, '')
      .split(',')
      .map((part) => part.trim())
      .filter(Boolean)
    return permissionDenied(codes, { contact: true })
  }
  if (containsKnownPermissionCode(message)) {
    const codes = (message.match(CODE_TOKEN) ?? []).filter((t) => t in PERMISSION_PHRASES)
    return permissionDenied(codes, { contact: true })
  }
  return message
}
