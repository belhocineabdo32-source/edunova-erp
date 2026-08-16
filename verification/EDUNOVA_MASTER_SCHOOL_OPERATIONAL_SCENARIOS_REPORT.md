# EDUNOVA MASTER SCHOOL OPERATIONAL SCENARIOS — COMPLETION REPORT

**Act:** Documentation + business-flow analysis (no application implementation)
**Date:** 2026-08-15
**Baseline:** HEAD `f0793947aaacfcfd28f74dc9b69e0f0cd89db6ff` (v2.0.0) · branch `chore/tech-003-repository-hygiene` · scale 10.79.0

---

## A. Baseline
HEAD `f0793947` (= v2.0.0) · backend 2,563 tests · frontend 97 tests · dev DB head `c2a3b4c5d6e7` · Master Matrix complete (prior act) — the classification authority.

## B. Source Documents Inspected
`governance/EDUNOVA_PRODUCT_CONFIGURATION_MASTER_MATRIX.md` (authoritative classifications) · blueprint `governance/BUSINESS_DECISIONS.md` (BD-001…029) · `governance/MVP_BUSINESS_SCENARIOS.md` (39 blueprint scenarios: 31 implemented-blueprint / 3 partial / 5 planned) · `governance/POLICY_CATALOG.md` · `governance/ADMISSION_PIPELINE.md` + `ADMISSION_STATE_MACHINE.md` · `docs/GROUP_AGGREGATE_SPEC.md` · `docs/PROGRAM_DOMAIN_SPEC.md` · `docs/ATTENDANCE_DOMAIN_SPEC.md` · `docs/finance/FINANCE_ARCHITECTURE_REVIEW.md` · `adr/ADR-002…ADR-021` · erp `ADR_INDEX.md` + ADR-025…041 (030/032/034/035/040 esp.) · erp backend endpoints/schemas/seed (post Attendance-Actor: 56/56/6) · frontend routes/nav evidence · HANDOFF/PROJECT_STATUS/CHANGELOG + prior verification reports.

## C. Number of Scenarios Identified
**54 scenario entries** across 13 categories (A Prospect/Admission 6 · B Student 2 · C Enrollment 8 · D Group 6 · E Books 2 · F Teaching 5 · G Attendance 7 · H Assessment 4 · I Level completion 1 · J Finance 8 · K Teacher 5 + L Roles/permissions + M Configuration as persona/config matrices) + **14 cross-domain scenarios** + **30 school-business questions** + 4 special sections.

## D. Core Lifecycle
Full master lifecycle documented (Prospect→…→History) with per-stage status: IMPLEMENTED (student/enrollment/group/lessons/attendance/assessment/finance) vs DESIGNED (placement/level decision/books/level completion) vs OPEN (repeat, group-price inputs).

## E. Cross-Domain Scenarios (14)
Admission→Enrollment PARTIAL · Enrollment→Group IMPLEMENTED(backend)/UX gap · Group→Teaching PARTIAL · Teaching→Attendance SUPERSEDED (ADR-032 anchor) · Teaching→Assessment DESIGNED · Assessment→Level completion DESIGNED · Level completion→Promotion OPEN · Promotion→New Level PARTIAL · New Level→Book DESIGNED · Enrollment→Finance IMPLEMENTED · Group pricing→Finance DESIGNED/DEFERRED · Student→Finance PARTIAL · Attendance→Finance OPEN · RBAC→Capability IMPLEMENTED.

## F. Configuration Scenarios
Programs/Levels/Groups (capacity/status)/contract amounts/roles-permissions: IMPLEMENTED config surfaces. Group price/schedule/teacher, books, assessment-config: NO surface (BACKEND_MISSING/CONFIGURATION_MISSING).

## G. RBAC Scenarios
Super Admin (56) · School Admin (56) · Teacher (6; attendance view-only — direct record 403 verified) · Reception/Admission via runtime custom role (attendance.view/create/record) · custom tenant roles · finance/cashier: no canonical role (OPEN) · student/parent portals NOT defined (do not invent).

## H. Finance Scenarios
Contracts/invoices/payments (6 methods)/refunds (recording-only): IMPLEMENTED. Group pricing: DESIGNED/DEFERRED. Billing/refund policy params: OPEN. Cash session: SUPERSEDED (ADR-035). Payroll: NOT IMPLEMENTED/DEFERRED.

## I. Attendance Actor Scenario
Current ratified: Reception/Admission records; Teacher view-only. Historical superseded chain documented (ADR-003 → ADR-021/BD-023 → current decision). Corrections machinery: rejected vocabulary (governance required to reintroduce).

## J. Book/Level Scenario
Business requirement (per-Level Book Package, ADR-002) separated from CURRENT CAPABILITY (none — no book tables/sale/price). Classified BACKEND_MISSING + GOVERNANCE_REQUIRED.

## K. Open Business Questions
All 30 questions answered or marked OPEN (not invented): placement/level-decision/prospect→student/repeat/group-price inputs/attendance thresholds/corrections/level completion/promotion params/books/delinquency-credit all OPEN; Mathematics/Cooking/Pastry structure OPEN (explicitly unanswered).

## L. Backend Capability Gaps
Placement/inquiry/waiting pipeline · group price + GroupPriceSet · group schedule/teacher config · teaching progress · level completion · book package/sale · assessment types/triggers · attendance corrections · workflow wiring · reports/analytics/notifications · merge recommendation.

## M. Frontend UX Gaps (UX_ONLY)
enrollment assign/transfer UI · per-contract refunds UI · admission→enrollment link · id-only displays · dashboard counts · misleading search · window.prompt reasons · enrollment history timeline.

## N. Configuration Gaps
pricing/books/schedules/assessment-config surfaces absent.

## O. Policy Gaps
attendance thresholds + justified absence · billing/discount/refund params · promotion/repeat params · placement params · merge criteria (POLICY_UNDEFINED).

## P. Governance-Required Decisions
books/materials/activities capability · payroll/HR BC · attendance corrections · assessment types/triggers · reports/analytics/notifications · cashier canonical role · "zero-or-more Levels" wording vs BR-061 · any reintroduction of rejected vocabulary.

## Q. Files Changed
- NEW `governance/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS.md` (the scenarios document)
- NEW `verification/EDUNOVA_MASTER_SCHOOL_OPERATIONAL_SCENARIOS_REPORT.md` (this report)
- Append-only state docs (PROJECT_STATUS / HANDOFF / CHANGELOG) per convention
- No other files.

## R. Git Audit
See validation below — expected: zero application changes; only the two new artifacts + state docs.

## S. Security Confirmation
No permission/JWT/tenant/API change; no secrets; no application files touched.

## T. No Implementation Performed
Documentation + analysis only; no gap implemented; no OPEN decision resolved.

## U. Final Status

# EDUNOVA MASTER SCHOOL OPERATIONAL SCENARIOS = COMPLETE

**STOP.** No identified gap will be implemented automatically. No further act proceeds without separate authorization.
