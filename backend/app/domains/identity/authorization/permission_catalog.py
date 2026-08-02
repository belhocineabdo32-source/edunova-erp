from __future__ import annotations

"""Well-known authorization constants.

Super-admin is a *data-driven* concept: a principal is a super admin when they
hold the ``super_admin`` system role (a global, ``tenant_id IS NULL`` role).
It is deliberately decoupled from ``ICurrentUser.is_system`` so that background
/ CLI identities are not implicitly super admins.
"""

SUPER_ADMIN_ROLE_NAME = "super_admin"

SYSTEM_ROLES: frozenset[str] = frozenset({SUPER_ADMIN_ROLE_NAME, "sys_admin"})
