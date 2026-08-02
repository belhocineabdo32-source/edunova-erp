# Identity & RBAC — Open Questions

**AUTH-001 — Date: 2026-07-30**

---

## Pending Questions

| # | Question | Impact | Suggested By | Status |
|---|---|---|---|---|
| Q1 | Should the Identity BC own the Person entity, or should there be a separate CRM/People BC? | High — core aggregate design | Analysis | **OPEN** |
| Q2 | How do we handle cross-school user identities? Same email, different schools? | High — identity uniqueness | Analysis | **OPEN** |
| Q3 | Should roles be school-scoped or global? E.g., can a "Teacher" role definition differ between schools? | High — RBAC design | Analysis | **OPEN** |
| Q4 | What is the session token format? JWT? OAuth access token? Custom? | Medium — infrastructure | Constraints | **OPEN** |
| Q5 | How do we handle guest user sessions? Stateless? Temp identity? | Low — guest access | Analysis | **OPEN** |
| Q6 | Is there a need for hierarchical roles (org chart based)? | Medium — role model | Analysis | **OPEN** |
| Q7 | Should permission inheritance follow role hierarchy or be explicit? | Medium — permission model | Analysis | **OPEN** |
| Q8 | What is the max concurrent sessions per user? Unlimited? Configurable? | Low — session policy | Analysis | **OPEN** |
| Q9 | How long should audit logs be retained? 90 days? 1 year? Indefinite? | Low — compliance | Analysis | **OPEN** |
| Q10 | Should we support service accounts (machine-to-machine auth)? | Medium — API design | Analysis | **OPEN** |
| Q11 | What is the passwordless magic link expiry? 15 min? 1 hour? | Low — security | Analysis | **OPEN** |
| Q12 | Should MFA be per-user or per-school policy? | Medium — configuration | Analysis | **OPEN** |

## Assumptions Made

| # | Assumption | Rationale | Risk |
|---|---|---|---|
| A1 | Email is the primary user identifier | Universally supported, already in use | Users may have multiple emails across schools |
| A2 | Schools are the tenant boundary | Existing multi-tenancy model | Cross-school admin needs special handling |
| A3 | Roles are school-scoped | A Teacher at School A is not a Teacher at School B | Some roles (sys_admin) are global |
| A4 | Session format will be JWT-based | Common pattern, stateless, widely supported | Token revocation requires blacklist |
| A5 | Audit log retention = 1 year | Industry standard for educational data | GDPR requires different handling |

## Decisions Needed

| # | Decision | Options | Deadline |
|---|---|---|---|
| D1 | Person vs User aggregate split | (a) Person + User as separate aggregates, (b) User as sole aggregate | Before architectural review |
| D2 | Role scoping model | (a) Global role definitions + per-school assignments, (b) Per-school role definitions | Before architectural review |
| D3 | Session token type | (a) JWT with refresh tokens, (b) OAuth 2.0 access tokens, (c) Custom signed tokens | Before implementation |
| D4 | Password storage | (a) bcrypt (current), (b) Argon2id, (c) Passlib | Before implementation |
| D5 | Audit storage | (a) Database table, (b) Append-only event store, (c) External service (ELK) | Before implementation |
