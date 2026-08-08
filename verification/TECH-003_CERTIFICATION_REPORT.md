# TECH-003 — Identity Capability Integration — Certification Report

- **Review type:** in-sprint certification (Phase-6 gate) — evidence re-executed, claims never trusted
- **Date:** 2026-08-07
- **Baselines:** HEAD (pre-sprint) `3a91ea7` registers / certified Identity platform (ID-007/008) / ADR-025/026/027 frozen
- **Result:** **✓ TECH-003 COMPLETE — 0 findings, 3 INFO**

---

## 1. Scope certified

1. Login/refresh/switch now issue a per-(user, active tenant) **permission snapshot** (tenant, role names, permissions, version) — ADR-027 §9.1 default active tenant implemented.
2. Request-path authorization evaluates **purely from token claims** (`ClaimAuthorizationService`) — zero Identity queries per request (ADR-027 §10).
3. Routers: tenant exclusively from `ICurrentUser.tenant_id`; no client-supplied tenant surface; no ownership drift.
4. Legacy retirement: request-path repository resolver retired; `school_repository.py` deleted (0 importers); retained anchor documented.
5. Zero BC redesign, zero ADR/Constitution changes, zero commits.

## 2. Evidence re-executed (E-01 … E-14)

| ID | Check | Result |
|---|---|---|
| E-01 | Full pytest suite, fresh run | **2,403 passed / 0 failed** (2,382 baseline + 21 new: 11 `test_permission_snapshot.py` + 7 `test_authentication_snapshot.py` + 3 authorization-decorator tests) |
| E-02 | ruff `app/` + `scripts/` | clean; new tests clean (tests/ = 12 pre-existing baseline errors in HEAD-era files only — INFO-1) |
| E-03 | mypy `app/` | 611 files, 0 errors |
| E-04 | compileall + configure_mappers | PASS |
| E-05 | OpenAPI | 85 paths; LoginResponse/RefreshResponse gain `tenant_id` + `snapshot_version` (additive); SwitchTenantResponse unchanged |
| E-06 | alembic | single head; **no migration in this sprint** — dev PG current==head (schema untouched: 34 tables / 11 enums) |
| E-07 | Runtime smoke | openapi.json 200 · /docs 200 · unauthenticated GET /classes /teachers /students → 401 · DELETE /classes/{id} → 405 · POST /classes unauthenticated → 401 |
| E-08 | **Live-PG smoke** (`scripts/t003_pg_smoke.py`, scratch `edunova_t003` rebuilt head + seeded, dropped after) | **PG SMOKE PASS**: fresh login (NO switch) → response `tenant_id="t003-smoke"`, `permissions=["classes.view"]`, `snapshot_version` set; JWT decoded → same tenant, `roles=["TECH_ADMIN"]` (NAMES), permissions, version match; `GET /classes` → **200 from claims**; `GET /students` → **403 from claims**; unauthenticated → 401 |
| E-09 | Default-tenant determinism (ADR-027 §9.1) | unit-verified: sole membership → that tenant; multiple → lexicographically first; global-only → None |
| E-10 | Snapshot version semantics | content-addressed: stable for identical snapshots, flips on permission change and on tenant change (unit-verified) |
| E-11 | Refresh behavior | carries the same tenant/snapshot while membership holds; membership revoked → falls back to default resolution (unit-verified) |
| E-12 | API parity | Login/Refresh/Switch response `roles` remain **role IDs**; claims carry names; `test_response_roles_are_role_ids_for_api_parity` + endpoint-level assertions green |
| E-13 | Permission semantics preserved | decorator matrix re-run: allow-when-held, deny-when-missing, deny-anonymous, role decorator, tenant decorator match/mismatch — all green via claim evaluation; F3 business chain (teacher isolation, cross-tenant 403/404, permission gating) green |
| E-14 | Legacy retirement gate | `school_repository.py` deleted — repo-wide grep = 0 importers before deletion; remaining `user`/`school` model importers = ratified anchor consumers only (teacher_service/teacher_repository + dev scripts + test fixtures) |
| E-15 | Ownership-drift audit | all business routers tenant from `get_current_tenant`; zero `school_id`/`tenant_id` in request bodies/queries; handler tenant comparisons claims-derived |
| E-16 | No-snapshot-stack fallback | service-level construction without resolver stack behaves byte-identically to pre-sprint (empty claims) |
| E-17 | Unauthenticated/system principal evaluation | anonymous → 401/403 paths unchanged; `is_system` never bypasses (BR-AUTHZ-07) — policy tests green |

## 3. Verdict reasoning (key gates)

- **The two pre-sprint defects are demonstrably fixed:** (a) fresh-login token → `tenant_id` set (was `None`) — proven at E-08 and by the updated decorator tests `test_fresh_token_carries_default_tenant_snapshot` / `test_fresh_login_token_has_permissions_without_switch`; (b) request-path authorization performs zero Identity queries — `get_authorization_service` returns `ClaimAuthorizationService` (inspected), claims-only context construction (inspected), and the F3/decorator suites pass against it.
- **Claims semantic change is contained:** `roles` in JWTs = names (snapshot view); response DTOs keep ids (E-12). No consumer of claim role IDs exists outside `InfrastructureCurrentUser` (`has_role` semantics now usable); `get_current_user_admin` has zero consumers.
- **No BC redesign:** Teacher profile anchor (`users` rows) untouched; teachers router/provisioning untouched; certified BCs zero-diff (no migration, no model changes).
- **Strict rules:** zero commits; git status (excl. graphify-out) contains only the TECH-003 file set.

## 4. INFO (no action required)

1. **INFO-1 — tests/ ruff baseline:** the repository's pre-existing 12 ruff errors in HEAD-era test files are untouched; none are in TECH-003 files (matches BCMP-012R INFO-04 pattern).
2. **INFO-2 — `roles` claim semantic shift:** access-token `roles` now carry role NAMES (was IDs). No consumer relied on claim IDs; the documented contract is the snapshot view; response DTOs unchanged. Dev deployments must re-login after upgrade (tokens minted pre-change carry ids; validated claims are not re-interpreted).
3. **INFO-3 — refresh resets to default tenant when membership is revoked:** a user whose carried tenant membership is revoked mid-session falls back to the default active tenant on refresh (ADR-027 §9.1 semantics) instead of failing; documented behavior, unit-verified.

## 5. Certification conclusion

All 17 evidence checks passed with recorded counts. The platform's request path now runs **entirely on Identity snapshots**: tokens are the artifact, authorization is claim-based, tenant resolution is single-sourced from `ICurrentUser.tenant_id`, and the retained legacy anchor is limited to the ratified Business FK row.

> **✓ TECH-003 COMPLETE — 0 findings, 3 INFO.**
