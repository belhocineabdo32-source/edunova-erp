# EDUNOVA — FRONTEND V2 VISUAL AUDIT

**Deliverable:** PHASE 0 of *EDUNOVA — FRONTEND V2 VISUAL TRANSFORMATION* (mandate §1, §24).
**Date:** 2026-08-30
**Status:** AUDIT COMPLETE — NO APPLICATION CODE MODIFIED
**Scope:** frontend visual / UX only. No business model, no API contract, no RBAC, no schema.

---

## 0. What this document is, and what it is not

The mandate requires, verbatim:

> Write:
> verification/EDUNOVA_FRONTEND_V2_VISUAL_AUDIT.md
> before implementation.
> The audit must map:
> Reference visual pattern → EduNova component/screen
> Do not modify application code during the audit.

This document is that map. It records (a) what the nine reference screenshots
actually contain, (b) what the EduNova frontend actually contains today —
measured, not remembered — and (c) the pattern-by-pattern decision to **adopt**,
**adapt** or **reject** each reference pattern, with the governing constraint
named in every case.

It is not a redesign of the product. Per §0 the business model, Product Truth
V4, and D-1 / D-2 / D-3A stay closed, and every deferred module stays deferred.
The references are a **visual-language donor only**; their business domain (a
Tourist Management System) is explicitly not imported.

---

## 1. File-safety capture (§27)

Captured before any inspection. No mutating git command was run at any point.

| Command | Result |
| --- | --- |
| `git log -1` | `b506d9d feat(frontend): add UX-03 reception workspace` |
| `git status --short \| wc -l` | **491** entries |
| `git diff --stat` (tail) | **179 files changed, 26682 insertions(+), 1950 deletions(-)** |
| `git diff --cached --stat` | **empty — nothing staged** |

There is substantial pre-existing dirty work in the tree. Per §27 no `reset`,
`clean`, `stash`, `checkout` or `revert` was run and none will be. Only files
required for the frontend transformation will be touched; the 491 pre-existing
dirty entries are left exactly as found.

---

## 2. Reference inventory (§1 — every image inspected)

`frontend/references/frontend-design/` — 9 images, all read:

| File | Screen shown | Patterns it contributes |
| --- | --- | --- |
| `1000126224.webp` | Bookings list | page header + KPI strip, underline tabs, filter chips, dense table with two-line cells, status pills, kebab row menu, "Showing X to Y of Z" + numbered pagination |
| `1000126225.webp` | Payments | money-column table, method chips, KPI strip carrying currency values, right-rail summary card |
| `1000126226.webp` | Travelers (directory) | the canonical directory: 3 KPI cards, card-titled table with one primary action, tabs, two filter selects + Reset, avatar+name cell, status pill, kebab, footer count + pager, right rail (donut + recent list + "View All ›") |
| `1000126227.webp` | Hotels (directory) | thumbnail cell, inline progress-bar cell (occupancy), rating/meta cells, card-grid alternative |
| `1000126228.webp` | Dashboard | 4 pastel KPI cards with delta + icon bubble, 3-card chart row (area chart with tooltip, donut with centre total + legend, ranked horizontal-bar list), bottom split of table card + activity feed, footer "View All ›" links |
| `1000126229.webp` | Reports | filter / date-range bar, KPI row, chart containers, tabular report block, export-style action card |
| `1000126230.webp` | Tour Packages | catalog card grid: media header, title, meta row, emphasised price, tag chips, card footer actions |
| `1000126231.webp` | Guides (staff directory) | staff cards + directory table hybrid, assignment/skill chips, availability status |
| `1000126232.webp` | Login | split auth layout: illustration/brand panel + centred form card, one full-width primary submit |

Common chrome appears in **all eight** in-app screens (everything except the
login): the same sidebar, the same topbar, the same page-header block, the same
card vocabulary. That consistency is the most valuable thing the references
teach — and it is precisely what EduNova lacks most today (§4.2, §4.3).

---

## 3. Extracted reference design language

### 3.1 Layout skeleton
Fixed left sidebar (~240–250px) + fluid main column. The main column is a
sticky topbar over a generously padded content well on a near-white page
background. The well repeats one vertical rhythm:
`page header → KPI strip → primary card (tabs + filters + table) → secondary`.
Wide screens split the primary row into roughly **2:1 main + right rail**.

### 3.2 Sidebar
White surface, no heavy border. Brand = circular mark + two-line wordmark. Nav
items are **pill-shaped rows** (~12px radius, generous vertical padding), icon +
label, one per line — a deliberately low-density list. Active item = tinted
indigo/lavender fill with indigo label; inactive = transparent with muted slate
label. The reference has a single flat list of 8 destinations; EduNova has ~26
across 8 groups, so its grouped sidebar is the better structure and is kept
(§4.3). A decorative illustration anchors the sidebar bottom.

### 3.3 Topbar
Left: hamburger that collapses the sidebar. Centre-left: wide search input with
a leading magnifier and a trailing `⌘K` hint chip. Right: notification bell with
count badge, then avatar + name + role + chevron menu.

### 3.4 Page header
Very large bold title (~34–38px, dark navy), one muted subtitle line beneath,
and a right-aligned control — in every reference a **date-range picker**.

### 3.5 KPI / metric cards
Three or four across. Pastel tinted background (blue / violet / green / amber),
uppercase letterspaced micro-label, large bold value, a delta row (`↑ 12.5%`
green, `↓ 5.6%` red) with a muted comparison caption, and a circular white icon
bubble on the right.

### 3.6 Tabs
Underline tabs sit directly under a card title (`All · Verified · New`). Active
= accent text plus accent underline. They filter the same collection; they do
not navigate elsewhere.

### 3.7 Filter bar
A row of compact select "chips" with chevrons plus a ghost `⟳ Reset`. It sits
between the tabs and the table, inside the same card.

### 3.8 Tables
Inside a card, edge to edge. Uppercase micro-caps muted column headers, no
vertical rules, hairline row separators, tall rows (~56–64px). The cell
vocabulary is the reusable part:

- **identity cell** — avatar + bold name, optional muted second line
- **two-line cell** — primary value with leading icon + muted secondary
- **status cell** — pill badge, colour by semantic state
- **progress cell** — label + thin rounded bar + percentage (Hotels)
- **thumbnail cell** — small rounded image (Hotels, Packages)
- **money cell** — tabular figures (Payments)
- **action cell** — kebab `⋮` opening a row menu

### 3.9 Pagination
Card footer: left `Showing 1 to 5 of 5 travelers`, right `‹ [1] ›` with the
active page as a filled accent square.

### 3.10 Right rail
Narrow stacked cards: a donut summary with centre total and a legend list with
right-aligned percentages, then a "recent items" list. Each ends in a centred
`View All … ›` link.

### 3.11 Charts
Area/line with hover tooltip and a range selector; donut with centre total and
an external legend carrying percentage and count; ranked horizontal bars with
right-aligned percentages; one decorative choropleth. All are chrome-light — no
gridline clutter, soft accent fills.

### 3.12 Activity lists
Rounded-square tinted icon tile, two-line text (event + actor/context),
right-aligned relative timestamp, hairline separators.

### 3.13 Status badges
Pill, tinted background with saturated text: green = settled/verified, amber =
pending/attention, red = needs review/failed, grey = neutral.

### 3.14 Buttons
Primary = solid accent, ~10px radius, optional leading `+`. Secondary = white
with hairline border. Ghost/link for tertiary. One primary per card, top-right.

### 3.15 Forms
Single-column, label above input, ~10px radius, hairline border, comfortable
height; full-width submit on the auth card.

### 3.16 Catalog card grid
Tour Packages and Guides use a responsive card grid: media or avatar header,
title, muted meta row, emphasised figure, tag chips, footer actions.

### 3.17 Auth screen
Split layout — left illustration/brand panel, right centred form card with brand
mark, title, stacked fields, full-width primary submit.

### 3.18 Empty / loading / error
**Not shown in any reference** — every reference frame is fully populated. So
EduNova's existing `EmptyState` / `LoadingState` / `ErrorState` remain the source
of truth for these three states. Nothing is inferred here.

### 3.19 Responsive
Only desktop frames are provided. The topbar hamburger is the sole responsive
affordance visible, implying sidebar → drawer. Every other responsive decision
(table strategy, grid reflow, form stacking) must be made by EduNova under §19,
not copied from a frame that does not exist.

---

## 4. Current EduNova frontend — measured facts (§2)

### 4.1 Inventory

| Item | Count / value |
| --- | --- |
| Screens (`src/screens/*.tsx`, non-test) | **79** |
| Student-360 tab modules (`src/screens/student360/`) | 7 + `tabs.ts` |
| Components (`src/components/*.tsx`, non-test) | **7** |
| API modules (`src/api/`) | `client.ts` (2072 lines) + 5 helpers |
| Test files | **45** (562 tests) |
| Stylesheet | `src/styles.css` — **1041** lines, single file |
| Routes declared in `App.tsx` | ~95 |

### 4.2 Existing design system — it exists, and it is sound

`frontend/src/styles.css:1` already opens with a real token block: a colour ramp
(`--color-primary` plus success / warning / danger with `-light` pairs and a
7-step neutral ramp), a type scale (`--text-xs` → `--text-2xl`), a spacing scale
(`--space-1` → `--space-12`), three radii, three shadows, and layout constants
(`--sidebar-width: 240px`, `--topbar-height: 60px`).

Class primitives already shipped: `.card`, `.card-header`, `.card-title`, `.btn`
(+ `-primary` / `-secondary` / `-danger` / `-sm`), `.table`, `.badge` (+ 4
semantics), `.input`, `.select`, `.label`, `.field`, `.alert` (+ 3),
`.empty-state`, `.loading-state`, `.pagination`, `.detail-grid`, `.detail-item`,
`.toolbar`, `.nav-link`, `.brand`, `.linklike` — plus screen-scoped blocks for
Student 360 tabs, Reception, the Schedule week grid, Finance account cards and
the modal.

React primitives already shipped in `frontend/src/components/ui.tsx`:
`LoadingState`, `EmptyState`, `ErrorState`, `StatusBadge`, `DetailItem`,
`PermissionGate`, plus the label maps `STATUS_LABELS` (~50 keys, each justified
in-file against a real backend enum), `GUARDIAN_RELATIONSHIP_LABELS`,
`TEACHER_ASSIGNMENT_ROLE_LABELS` and `teacherRoleLabel()`.

**Consequence for §2 / §17:** a design system exists, and §2 forbids a parallel
one. The work is therefore to **extend the token block and add the missing
primitives** — never to replace `styles.css` and never to introduce a second
styling paradigm (no CSS-in-JS, no utility framework, no new dependency).

The real weakness is not the tokens. It is that screens routinely bypass them
with inline `style={{…}}` objects — `Dashboard.tsx`, the `AppShell` topbar,
`TenantSwitcher` and most list screens all do. §17's "avoid one-off styling"
maps directly onto replacing those inline objects with named classes.

### 4.3 Shell / navigation

`frontend/src/components/AppShell.tsx:31` — `NAV_SECTIONS`: **8 grouped sections**
(Overview, People, Registration, Operations, Finance, Academics, Paper,
Administration) over 26 items. Visibility is computed by `isVisible()`
([AppShell.tsx:186](frontend/src/components/AppShell.tsx:186)) from three honest
gates: a single `permission`, an any-of `permissions[]` (Reception), or the
existing `super_admin` **system-role claim** for the Identity plane. There is no
role-name business branch anywhere in the shell.

Topbar today: an empty title slot, `TopbarSearch`, `username · tenant`,
`QuickActions`, `TenantSwitcher`, Logout. The sidebar is fixed-width and **not
collapsible** — the only responsive behaviour is a 768px query that hides labels
([styles.css:448](frontend/src/styles.css:448)).

### 4.4 Auth + permission model

`frontend/src/auth/AuthContext.tsx` — JWT held in memory only, never
localStorage; claims come from `POST /api/v1/auth/login` then
`GET /api/v1/users/me`. Tenant switching goes through
`POST /api/v1/tenants/switch` and re-fetches claims, and `AppShell` remounts
`<main>` keyed on `tenant_id` so a switch is never a client-side filter.
Permission checks are `user.permissions.includes(code)` — a UX gate only,
exactly as §22 requires.

### 4.5 API client + pagination reality

`frontend/src/api/client.ts` exposes `get/post/put/patch/delete`, plus
`postBinary` and `getBinary` for the ADR-045 PDF/HTML document surfaces.
Pagination is **not uniform**: most list endpoints take `limit`/`offset`, while
the teacher list takes `page_size`. `GET /api/v1/students` accepts
`limit`/`offset` **only — there is no server-side student search**, which is why
`frontend/src/api/studentSearch.ts` performs a deliberately bounded client-side
scan (5 pages × 100 = 500 rows) and surfaces a `truncated` flag to the user.

**Consequence for §21:** that bounded scan is a documented pre-existing
compromise and stays exactly as it is. The redesign must not add any *new*
client-side filtering of paginated data, must not add a request per row, and
must not introduce polling.

### 4.6 Test net (§23, §25)

45 files / 562 tests. The suites that will catch a functional regression from
this act: `App.routing.test.tsx`, `components/AppShell.test.tsx` (nav permission
visibility), `screens/Teachers.test.tsx` (the D-3B salary gate),
`screens/AttendanceWorkspace.test.tsx`, `screens/Schedule*.test.tsx` (3),
`screens/Admission*.test.tsx` (3), `screens/StudentAccounts*.test.tsx` (2),
`screens/Finance.test.tsx`, and `components/GuardianPicker.test.tsx` — which
asserts the Arabic field's `dir="rtl"` / `lang="ar"` attributes.

### 4.7 Toolchain — three hard limitations

React 18.3.1, react-router-dom 6.26.2, Vite 5.4.3, Vitest 2.0.5, TypeScript
5.5.4, @testing-library/react 16.0.1, Playwright 1.62.1.

| Capability | State |
| --- | --- |
| `npx tsc -b --noEmit` | available |
| `npx vitest run` | available |
| **eslint** | **NOT installed — absent from `devDependencies`, no config file, not in `node_modules/.bin`** |
| **charting library** | **NONE** — no recharts / chart.js / d3 / nivo / echarts / victory |
| **i18n framework** | **NONE** |

`package.json` declares a `lint` script, but the binary it invokes does not
exist, so `npm run lint` cannot succeed. Per §25 lint is reported as
**LINT = UNAVAILABLE**; no dependency will be installed to manufacture a PASS.

Per §28, charts will be either hand-rolled dependency-free SVG/CSS over data
already fetched, or omitted with an honest empty state. No charting dependency
will be added to satisfy a visual.

---

## 5. Reference pattern → EduNova component/screen (the §1 map)

| # | Reference pattern | EduNova target | Decision | Governing constraint |
| --- | --- | --- | --- | --- |
| 1 | Sidebar pill nav, tinted active state | `AppShell` sidebar + `.nav-link` | **Adapt** — keep the 8 grouped sections | §4 nav = real domains; §22 permission-derived |
| 2 | Sidebar hamburger → drawer | `AppShell` + new sidebar states | **Adopt** | §19 mobile drawer; §20 keyboard + focus |
| 3 | Topbar global search with `⌘K` chip | existing `TopbarSearch` | **Adapt** — restyle only | §3 "if existing capability supports it"; the bounded scan stays (§21) |
| 4 | Topbar notification bell + count badge | — | **REJECT** | no notification API or model exists (§3, §28) |
| 5 | Topbar avatar / role menu | topbar user block + `TenantSwitcher` + Logout | **Adapt (constrained)** — restyle into one account cluster, but **Logout stays directly visible** | `AppShell.test.tsx:49` asserts `getByText('Logout')` with no interaction ("exposes logout"); folding it into a closed dropdown is a real regression, not a stale test (§23, §25) |
| 6 | Topbar language selector | — | **REJECT** | no i18n framework (§3; see §8) |
| 7 | Page header (title / subtitle / action) | new `PageHeader` | **Adopt** | §3 target shell |
| 8 | Page-header date-range picker | — | **REJECT** | no list endpoint accepts a date range (§21, §28) |
| 9 | Pastel KPI cards with icon bubble | new `KpiCard` → Dashboard, Reception, Student Accounts | **Adopt (visual only)** | §5 no fake KPIs — every value must come from an existing API |
| 10 | KPI delta `↑ 12.5% vs last period` | — | **REJECT** | no period-over-period or historical endpoint (§5, §28) |
| 11 | Underline tabs | new `Tabs` → Student 360, Admissions buckets, Schedule | **Adopt** — generalise the existing `.student-360-tabs` | §8 no tab without backing data |
| 12 | Filter chips + `Reset` | new `FilterBar` → Admissions, Students, Groups, Schedule, Attendance | **Adopt** | §21 only filters the server actually supports |
| 13 | Card-wrapped table, micro-caps headers, tall rows | new `DataTable` over the existing `.table` | **Adopt** | §23 identical columns, actions and routes |
| 14 | Avatar identity cell | name cell with monogram initials | **Adapt** — monogram only | no photo/avatar field on any entity (§28) |
| 15 | Thumbnail cell (hotel / package image) | Books, Packages | **REJECT** | no image field exists (§28) |
| 16 | Progress-bar cell (occupancy) | Groups capacity | **Conditional** — only if the API returns both capacity and enrolled count | §10 "do not invent occupancy formulas" |
| 17 | Status pill | existing `StatusBadge` | **Keep** — restyle via CSS only | `STATUS_LABELS` is enum-verified; no key added |
| 18 | Kebab `⋮` row menu | existing inline `.linklike` row actions | **Adapt** — keep actions visible, adopt the spacing not the hiding | §20 semantic buttons; hiding actions behind a menu costs discoverability |
| 19 | `Showing X to Y of Z` + numbered pager | new `Pagination` over `.pagination` | **Adopt** | show a total only where the API returns one |
| 20 | Right rail (donut + recent list) | Dashboard, Student 360, Reception | **Adapt** | §5 real data only |
| 21 | Area / line trend chart | Dashboard | **Conditional** — hand-rolled SVG or omit | no chart library (§4.7); §28 no new dependency |
| 22 | Donut + legend | Dashboard, Reports | **Conditional** — same rule | otherwise an honest empty state (§5) |
| 23 | Ranked horizontal bars | Reports | **Conditional** — the cheapest honest chart (pure CSS) | §16 no invented analytics |
| 24 | Choropleth / world map | — | **REJECT** | decorative, no backing data (§5) |
| 25 | Activity feed | new `ActivityList` → Admission history + contact attempts, Student 360, Dashboard | **Adopt** | §6 preserve the existing history data as-is |
| 26 | Catalog card grid | Academic Catalog / Books (`.book-cards` already exists) | **Adapt** | §15 hierarchy untouched |
| 27 | Split login layout | `Login.tsx` + `.auth-card` | **Adopt** | no change to the auth flow |
| 28 | Confirm dialog | existing `.modal-backdrop` / `.modal-card` | **Adopt** → `ConfirmDialog` | §20 accessible dialog: `role="dialog"`, focus trap, Esc |

**Rejected: 6 of 28.** Every rejection is a missing backend capability, not a
styling preference — which is the §28 boundary working as intended.

---

## 6. Screen-by-screen plan (§5–§16)

| Mandate § | Screen(s) | Visual change | Hard preservation |
| --- | --- | --- | --- |
| §5 | `Dashboard.tsx` | `PageHeader`, `KpiCard` strip, card-wrapped "Today's classes" table, activity cards | the 4 KPIs already derive from 4 real endpoints and are permission-gated; the "no synthetic metrics" footnote stays |
| §6 | `AdmissionsList`, `AdmissionDetail`, `AdmissionForm`, `AdmissionEnroll` | `DataTable` + `FilterBar` + `Tabs` over the follow-up buckets + `ActivityList` for history and contact attempts | the 9-state pipeline unchanged; `admission.decide` stays the boundary; no status added or removed; `admissionFollowUp.ts` untouched |
| §7 | `GuardiansList`, `GuardianDetail`, `GuardianPicker`, `student360/GuardiansTab` | first-class directory styling | `GET /guardians` **requires a search term** — it is a search screen, not a listing; the gate stays `students.view`; no Guardian permission invented; no portal built |
| §8 | `StudentsList`, `StudentDetail` + 7 tab modules | directory pattern + generalised `Tabs` | the tab set stays exactly `student360/tabs.ts`; the bounded 500-row search compromise and its truncation notice stay |
| §9 | `EnrollmentForm`, `EnrollmentsList`, `RegistrationWizard`, `RegistrationConfirm`, `PlacementPanel` | make the hierarchy visible: Admission context → Student / Guardian / Path / Placement → Group → action | no re-entry of data already known from Admission; no auto-create of group, contract, invoice or payment |
| §10 | `GroupsList`, `GroupDetail`, `GroupForm` | operational academic workspace; capacity bar **only** when the API returns both numbers | no invented occupancy formula, no teacher scope, no automatic group creation |
| §11 | `TeachersList`, `TeacherDetail`, `TeacherForm` | directory + detail restyle | **D-3B: salary renders only behind `teachers.compensation.view`** ([TeacherDetail.tsx:30](frontend/src/screens/TeacherDetail.tsx:30)); `teachers.view` never implies salary; `teachers.user_id` not used for identity mapping; D-2 stays blocked |
| §12 | `AttendanceWorkspace`, `SessionForm` | visual only | group-bounded roster, session handoff, session resolution, atomic save, Receptionist recording; recording UI appears only when `attendance.record` is actually granted; no UUID labels, tenant-wide scan, `lesson_id`, recurrence or conflict detection reintroduced |
| §13 | `Schedule`, `LessonsList`, `LessonView`, `LessonForm` | reference calendar language over the existing week grid | the interim implementation is preserved; `lessonTime.ts` / `sessionTime.ts` instant-vs-wall-clock handling untouched; no recurrence, rooms, holidays, conflicts or make-ups |
| §14 | `StudentAccounts`, `Contracts*`, `Invoices*`, `Receipts*` | reference finance language | the existing authorized model only — no family billing, sibling discount, cross-sibling allocation, pricing engine, payroll, expenses or treasury; salary still behind `teachers.compensation.view` |
| §15 | `AcademicCatalog`, `SourceBooks*`, `BookProducts*`, `BookPackages*`, `Programs*`, `Curricula*`, `Levels*`, `Subjects*`, `Scopes*` | catalog card grid + consistent tables | Program → Curriculum → Level → Subject → Book preserved; **Grammar Friends stays a book inside Family & Friends, never a Program** |
| §16 | `ConfigList` / `ConfigForm` / `ConfigRunner` (`category="reports"`), `Documents*`, `Certificates*` | filter bar, chart container, table | reports are template runs, not analytics; the only real export capability is the permission-gated binary download (`document.download`, `certificate.download`, `receipt.download`) plus `window.print()` on a rendered run — **no CSV/XLSX button will be invented** |

---

## 7. Reference capabilities EduNova does not have (§28)

Recorded explicitly so that no visual element silently invents a backend:

| Reference element | Missing capability | Decision |
| --- | --- | --- |
| Notification bell + count | no notification endpoint or model | omit |
| Date-range picker in every page header | no list endpoint accepts a date range | omit |
| KPI period-over-period delta | no historical or aggregate endpoint | omit |
| Avatars, hotel/package thumbnails | no image field on any entity | monogram initials only |
| Monthly-trend area chart | no time-series endpoint | omit, or derive strictly from an already-fetched bounded collection |
| Destination-popularity map | no such data; purely decorative | omit |
| Generic CSV / XLSX export | only permission-gated PDF/HTML download exists | reuse the real download only |
| Language selector | no i18n framework | omit |

Nothing on this list will be added to the backend. Per §28, if one of them later
proves genuinely necessary it is reported separately, not implemented here.

## 8. Arabic / RTL — the actual state (§18)

Measured, not assumed:

- `frontend/index.html` is `<html lang="en">`. There is **no i18n library, no
  translation catalogue and no language switcher** anywhere in `frontend/src`.
- The Arabic support that *does* exist is **field-level data capture**, not UI
  localisation: [GuardianPicker.tsx:233](frontend/src/components/GuardianPicker.tsx:233)
  and [AdmissionForm.tsx:212](frontend/src/screens/AdmissionForm.tsx:212) render
  Arabic name inputs with `dir="rtl" lang="ar"`, Arabic labels
  (`اسم الولي بالعربية`, `الاسم بالعربية`, `اللقب بالعربية`), explicit `maxLength`,
  and values never derived from the Latin pair (P-07).
- Two tests lock that contract: `GuardianPicker.test.tsx:318` and
  `Admission.test.tsx:1313` both assert `dir === 'rtl'`.

So §18 "do not break Arabic support" has a precise, verifiable meaning here:
**preserve every `dir="rtl" lang="ar"` field, its Arabic label, and its
independence from the Latin pair.** Building an app-wide RTL mode would be a new
capability rather than a visual transformation, and is outside this act.

To keep that future cheap, the new CSS will prefer logical properties
(`margin-inline`, `padding-inline`, `inset-inline`) and flex/grid ordering over
hard `left`/`right` wherever it costs nothing, so a future `dir="rtl"` on
`<html>` mirrors the shell without a rewrite. This is recorded as a limitation
and a forward-compatibility measure — **not** a claim that RTL is supported.

---

## 9. Design-token plan (§17 — extend, never fork)

`styles.css:1` is kept and extended. Additions only, no renames — every existing
class name is load-bearing for 562 tests:

- **Tint set** for `KpiCard`: pastel surfaces and matching icon-bubble
  backgrounds derived from the existing `--color-*-light` pairs, so no new hue
  enters the palette.
- **Elevation**: keep `--shadow-sm/md/lg`; adopt the reference's "soft shadow +
  hairline border" treatment through the existing `.card`.
- **Radius**: add one larger step (`--radius-xl`) to match the reference's ~16px
  cards; `sm/md/lg` unchanged.
- **Focus**: promote the existing `outline: 2px solid var(--color-primary-light)`
  into a single `--focus-ring` token applied uniformly via `:focus-visible`
  (§20 visible focus).
- **Layout**: keep `--sidebar-width` / `--topbar-height`; add a collapsed-sidebar
  width and a content max-width.
- **Density**: add row-height and cell-padding tokens so tables stop disagreeing
  from screen to screen.

No new dependency, no CSS framework, no CSS-in-JS. `styles.css` remains the
single stylesheet.

## 10. Component plan (§24 PHASE 2)

| Component | Status today | Action |
| --- | --- | --- |
| `PageHeader` | absent — every screen hand-rolls `<h1>` + inline flex | **new** |
| `KpiCard` | three divergent copies (`Dashboard.Kpi`, `.summary-card`, `.attention-card`) | **new**, then converge the three |
| `DataTable` | `.table` class only; markup repeated across ~40 screens | **new** thin wrapper, opt-in per screen — no forced mass migration |
| `FilterBar` | `.toolbar` plus ad-hoc `.schedule-filters` | **new** |
| `StatusBadge` | **exists** ([ui.tsx:129](frontend/src/components/ui.tsx:129)) | keep; restyle via CSS only |
| `Tabs` | exists but hard-coded to Student 360 (`.student-360-tabs`) | **generalise** |
| `EmptyState` / `LoadingState` / `ErrorState` | **exist** ([ui.tsx:4](frontend/src/components/ui.tsx:4)) | keep; restyle only |
| `Pagination` | `.pagination` CSS + per-screen buttons | **new** component |
| `ActivityList` | `.attention-list` plus ad-hoc `<ul>`s | **new** |
| `ConfirmDialog` | `.modal-backdrop` / `.modal-card` CSS, one usage | **new** accessible component (`role="dialog"`, focus trap, Esc) |
| `PermissionGate` | **exists** ([ui.tsx:173](frontend/src/components/ui.tsx:173)) | keep — the only authorization-adjacent primitive |

New components live in `src/components/` alongside `ui.tsx`, and `ui.tsx` keeps
all of its current exports so no existing import breaks.

---

## 11. Functional-contract baseline (§23)

Before a screen is touched its contract row is recorded, and re-verified after:
**route · API calls · query params · mutations · permissions · navigation
targets · URL state · tests.** The baseline sources are `App.tsx` (~95 routes),
`AppShell.tsx:31` (nav permissions), and the 45 test files — which already encode
most of these contracts executably. A screen counts as done only when its own
test file still passes **unmodified**. A test edit is permitted solely under
§25's stale-test rule, and only after the current contract has been verified
against the code.

URL state that must survive the redesign: `?tab=` on Student 360, the Schedule
week/day parameters, and every `:id` route parameter.

### 11.1 Class names and DOM shapes the test suite pins

A subset of the tests assert on CSS classes and element structure directly, so
these are not cosmetic — they are executable contracts. Renaming or restructuring
any of them is a **real regression**, not a stale test:

| Selector / shape | Asserted in |
| --- | --- |
| `.lesson-card`, `.week-day-col`, `.week-day-name`, `.week-day-col.is-today`, `.week-grid`, `.day-list`, and `dt`/`dd` order inside a lesson card | `Schedule.test.tsx:193,212,253,263,349,502,534,549`, `Schedule.act08.test.tsx:125` |
| `.register-bulk`, `.register-total`, `.status-toggle` | `AttendanceWorkspace.test.tsx:173,184,236,372` |
| `.badge` (text content read off the class) | `StudentAccounts.test.tsx:130`, `StudentAccounts.act11.test.tsx:102` |
| `input.input`, `select.select` | `RegistrationWizard.test.tsx:88,96,115` |
| `tbody tr` row counts | `EnrollmentsList.act10.test.tsx:76,88,96`, `GroupDetail.test.tsx:98,133` |
| `label[for=…]` pairing, `input[type="number"]` absence, `<a>`/`<button>` presence per row | `Admission.test.tsx:911,926,1495,1504,1512,1897,1948` |
| `dir="rtl"` on Arabic fields | `GuardianPicker.test.tsx:322`, `Admission.test.tsx:1318,1330`, `AdmissionEnroll.test.tsx:325,329`, `StudentDetail.test.tsx:992` |
| Topbar affordances by exact accessible name: `Logout` (no interaction), `Find a student`, button `New`, brand `EduNova`, nav labels and section titles | `AppShell.test.tsx:49,50,72,91,124,150,166,181,197` |

Practical consequence: the redesign restyles these classes and may **add**
wrappers or classes around them, but never renames or removes them, and never
converts a pinned `<table>`/`<tbody>` into a non-table layout.

## 12. Constraints carried into implementation

The explicit "will not do" list, from §0, §12, §27 and §28:

- No canonical role migration, Person aggregate, teacher identity migration,
  teacher scope, Operations Center, Guardian Portal, Family Billing, new Finance
  architecture or new Scheduling architecture.
- No `if (role === 'Teacher' | 'School Admin' | 'Receptionist')` business branch.
  Permission codes only.
- No backend file modified, no migration, no new endpoint for a visual widget.
- No new npm dependency (which is why charts are hand-rolled or omitted).
- No `reset` / `clean` / `stash` / `checkout` / `revert`; the 491 pre-existing
  dirty entries stay untouched.
- No staging, no commit.

## 13. Verification plan (§25, §26)

After every phase: focused `npx vitest run` on the touched suites, then the full
562, then `npx tsc -b --noEmit`, then a structural review of the touched screens
against §26's ten criteria (hierarchy, spacing, density, navigation, typography,
cards, table, filters, status, responsive). Backend tests run only if API
interaction changes — which it should not, since this act changes no call site's
contract. Lint is reported as **UNAVAILABLE** with the reason, never as PASS.

The target is §26's, verbatim: **SAME DESIGN QUALITY, NOT SAME BUSINESS PRODUCT.**
No attempt is made to be pixel-identical to the references.

---

## 14. Audit sign-off

```
PHASE 0 (VISUAL AUDIT) = COMPLETE

REFERENCE IMAGES INSPECTED   = 9 / 9
REFERENCE PATTERNS MAPPED    = 28
  ADOPT / ADAPT              = 18
  CONDITIONAL (data-gated)   = 4
  REJECT (no backend)        = 6

APPLICATION CODE MODIFIED    = NO
BACKEND MODIFIED             = NO
DEPENDENCY ADDED             = NO
TESTS MODIFIED               = NO

LINT                         = UNAVAILABLE (eslint not installed)
CHART LIBRARY                = NONE (charts hand-rolled or omitted)
I18N FRAMEWORK               = NONE (field-level Arabic only)

STAGED                       = NONE
COMMIT                       = NONE
UNRELATED DIRTY FILES TOUCHED = NO
```

Next authorized step is §24 PHASE 1 — `AppShell`, sidebar, topbar, theme/tokens.
