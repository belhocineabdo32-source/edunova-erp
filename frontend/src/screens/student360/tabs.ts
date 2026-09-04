import { lazy } from 'react'
import type { ComponentType } from 'react'
import type { Enrollment, Student } from '../../api/client'

// ACT-14 — the Student 360 tab registry.
//
// S360-2 records the tabbed, deep-linkable, lazy-loaded workspace as DECIDED
// but not implemented; P-10 records "route is state" the same way. Both are
// satisfied here: the tab id lives in the URL (``?tab=``), and each panel is a
// separate lazily-imported module, so opening the workspace loads the shell and
// ONE tab instead of fanning out across every section at once.
//
// Adding a tab is a product decision, not a layout one. In particular there is
// deliberately no Books tab (S360-5 is MISSING and unauthorized as a
// capability) and no Progress tab (AS-4, NOT_DECIDED).
//
// The Guardians tab below is the one exception to what this comment used to
// say. Until ADR-037 §18 (Amendment A1) was ratified there was no party model
// and no rule, so a guardian or sibling tab would have been an inference GOV-02
// and OD-8 forbid. §18 now rules guardian identity into the Students BC and
// derives siblings from the link table, which makes the tab authorized —
// gated by `students.view`, because §18.9 releases **zero new permission
// codes**. What is still unauthorized is anything financial behind it: family
// billing and the sibling discount remain NOT_DECIDED (OD-8, GD-12, E-14,
// GOV-10), so the panel shows structure and no money.

export interface Student360TabProps {
  studentId: string
  student: Student
  enrollments: Enrollment[]
  /** Surface a success message in the shell, above the tab bar. */
  onNotice: (message: string) => void
  /** Re-read the shell's enrollment list after a write. */
  onEnrollmentsChanged: () => void | Promise<void>
}

export interface Student360Tab {
  id: string
  label: string
  /** The claim this panel's data needs. A principal without it never sees the
   *  tab in the bar, and gets a named placeholder if they deep-link to it. */
  permission: string
  Component: ComponentType<Student360TabProps>
}

export const STUDENT_360_TABS: Student360Tab[] = [
  {
    id: 'enrollments',
    label: 'Enrollments',
    permission: 'enrollments.view',
    Component: lazy(() => import('./EnrollmentsTab')),
  },
  // ACT-29 — the step BEFORE the enrollment, which the workspace never showed.
  // Authorized as a read of an existing endpoint under an existing permission
  // (ADR-033 §19.5 already stores the forward link this panel follows), so it
  // adds no capability: no decision control, no placement, no new column.
  {
    id: 'admission',
    label: 'Admission',
    permission: 'admission.view',
    Component: lazy(() => import('./AdmissionTab')),
  },
  {
    id: 'attendance',
    label: 'Attendance',
    permission: 'attendance.view',
    Component: lazy(() => import('./AttendanceTab')),
  },
  {
    id: 'finance',
    label: 'Finance',
    permission: 'finance.contract_view',
    Component: lazy(() => import('./FinanceTab')),
  },
  {
    id: 'assessments',
    label: 'Assessments',
    permission: 'assessment.view',
    Component: lazy(() => import('./AssessmentsTab')),
  },
  {
    id: 'guardians',
    label: 'Guardians',
    permission: 'students.view',
    Component: lazy(() => import('./GuardiansTab')),
  },
  {
    id: 'certificates',
    label: 'Certificates',
    permission: 'certificate.view',
    Component: lazy(() => import('./CertificatesTab')),
  },
]

export const DEFAULT_TAB_ID = 'enrollments'

export function findTab(id: string): Student360Tab | undefined {
  return STUDENT_360_TABS.find((t) => t.id === id)
}

/**
 * Which tab a URL asks for.
 *
 * An unknown id falls back to the default rather than rendering nothing — a
 * stale or hand-edited link should still open the workspace. A KNOWN id the
 * principal cannot use is returned as-is, so the panel can say which permission
 * is missing instead of silently showing them a different tab than the link
 * named.
 */
export function resolveTabId(raw: string | null, permissions: string[]): string {
  const requested = raw?.trim().toLowerCase() ?? ''
  if (findTab(requested)) return requested
  if (permissions.includes('enrollments.view')) return DEFAULT_TAB_ID
  return STUDENT_360_TABS.find((t) => permissions.includes(t.permission))?.id ?? DEFAULT_TAB_ID
}

export function visibleTabs(permissions: string[]): Student360Tab[] {
  return STUDENT_360_TABS.filter((t) => permissions.includes(t.permission))
}
