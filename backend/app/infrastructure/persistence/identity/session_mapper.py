from __future__ import annotations

from sqlalchemy.engine import RowMapping

from app.domains.identity.entities.session import Session
from app.domains.identity.identifiers import RefreshTokenId, SessionId
from app.domains.shared.identifier import UserId
from app.infrastructure.persistence.identity.mapper_common import (
    as_utc,
    audit_info_to_row,
    row_to_audit_info,
    set_version,
    to_utc,
)


def session_to_row(session: Session) -> dict[str, object]:
    row: dict[str, object] = {
        "id": str(session.id),
        "user_id": str(session.user_id),
        "refresh_token_id": str(session.refresh_token_id),
        "refresh_token_hash": session.refresh_token_hash,
        "issued_at": session.issued_at,
        "expires_at": session.expires_at,
        "last_seen_at": session.last_seen_at,
        "revoked_at": session.revoked_at,
        "ip_address": session.ip_address,
        "user_agent": session.user_agent,
        "auth_method": session.auth_method,
        "version": session.version,
    }
    row.update(audit_info_to_row(session.audit_info))
    return row


def row_to_session(row: RowMapping) -> Session:
    session = Session(
        id=SessionId(row["id"]),
        user_id=UserId(row["user_id"]),
        refresh_token_id=RefreshTokenId(row["refresh_token_id"]),
        refresh_token_hash=row["refresh_token_hash"],
        issued_at=to_utc(row["issued_at"]),
        expires_at=to_utc(row["expires_at"]),
        last_seen_at=as_utc(row.get("last_seen_at")),
        revoked_at=as_utc(row.get("revoked_at")),
        ip_address=row.get("ip_address"),
        user_agent=row.get("user_agent"),
        auth_method=row["auth_method"],
        audit_info=row_to_audit_info(row),
    )
    set_version(session, row)
    return session
