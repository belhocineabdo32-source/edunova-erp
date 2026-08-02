from __future__ import annotations

from uuid import uuid4

from sqlalchemy import delete, insert, select, update
from sqlalchemy.orm import Session

from app.domains.attendance.entities.session_attendance import SessionAttendance
from app.domains.attendance.repositories import AttendanceRepository
from app.domains.shared.exceptions import ConflictError
from app.infrastructure.persistence.attendance.attendance_mapper import (
    entry_to_row,
    history_to_row,
    row_to_entry,
    row_to_history,
    row_to_session,
    session_to_row,
)
from app.infrastructure.persistence.attendance.attendance_table import (
    attendance_entries_table,
    attendance_entry_history_table,
    attendance_sessions_table,
)


class SqlAlchemyAttendanceRepository(AttendanceRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        return str(uuid4())

    def add(self, session_obj: SessionAttendance) -> None:
        self._session.execute(
            insert(attendance_sessions_table).values(**session_to_row(session_obj))
        )
        self._save_entries(session_obj)

    def get_by_id(self, session_id: str) -> SessionAttendance | None:
        row = (
            self._session.execute(
                select(attendance_sessions_table).where(
                    attendance_sessions_table.c.id == session_id
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None

        session_obj = row_to_session(row)
        self._load_entries(session_obj)
        return session_obj

    def exists_by_id(self, id: str) -> bool:
        result = self._session.execute(
            select(attendance_sessions_table.c.id).where(attendance_sessions_table.c.id == id)
        ).first()
        return result is not None

    def update(self, session_obj: SessionAttendance) -> None:
        expected_version = session_obj._base_token.version
        result = self._session.execute(
            update(attendance_sessions_table)
            .where(attendance_sessions_table.c.id == session_obj.id)
            .where(attendance_sessions_table.c.version == expected_version)
            .values(**session_to_row(session_obj))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise ConflictError(
                entity_type="SessionAttendance",
                detail=f"Attendance session {session_obj.id} was modified by another transaction",
            )

        self._delete_entries(session_obj.id)
        self._save_entries(session_obj)

    def list_all(self) -> list[SessionAttendance]:
        rows = (
            self._session.execute(
                select(attendance_sessions_table).order_by(
                    attendance_sessions_table.c.date
                )
            )
            .mappings()
            .all()
        )
        sessions = [row_to_session(r) for r in rows]
        for s in sessions:
            self._load_entries(s)
        return sessions

    def list_by_group(self, group_id: str) -> list[SessionAttendance]:
        rows = (
            self._session.execute(
                select(attendance_sessions_table)
                .where(attendance_sessions_table.c.group_id == group_id)
                .order_by(attendance_sessions_table.c.date)
            )
            .mappings()
            .all()
        )
        sessions = [row_to_session(r) for r in rows]
        for s in sessions:
            self._load_entries(s)
        return sessions

    def list_by_status(self, status: str) -> list[SessionAttendance]:
        rows = (
            self._session.execute(
                select(attendance_sessions_table)
                .where(attendance_sessions_table.c.status == status)
                .order_by(attendance_sessions_table.c.date)
            )
            .mappings()
            .all()
        )
        sessions = [row_to_session(r) for r in rows]
        for s in sessions:
            self._load_entries(s)
        return sessions

    def list_by_lesson(self, lesson_id: str) -> list[SessionAttendance]:
        rows = (
            self._session.execute(
                select(attendance_sessions_table)
                .where(attendance_sessions_table.c.lesson_id == lesson_id)
                .order_by(attendance_sessions_table.c.date)
            )
            .mappings()
            .all()
        )
        sessions = [row_to_session(r) for r in rows]
        for s in sessions:
            self._load_entries(s)
        return sessions

    def get(self, object_id: str) -> SessionAttendance | None:
        return self.get_by_id(object_id)

    def remove(self, session_obj: SessionAttendance) -> None:
        self._delete_entries(session_obj.id)
        self._session.execute(
            delete(attendance_sessions_table).where(
                attendance_sessions_table.c.id == session_obj.id
            )
        )

    def exists(self, **filters: object) -> bool:
        query = select(attendance_sessions_table.c.id)
        for key, value in filters.items():
            column = getattr(attendance_sessions_table.c, key, None)
            if column is not None:
                query = query.where(column == value)
            else:
                msg = f"Unknown filter column: {key}"
                raise ValueError(msg)
        result = self._session.execute(query).first()
        return result is not None

    def _load_entries(self, session_obj: SessionAttendance) -> None:
        rows = (
            self._session.execute(
                select(attendance_entries_table)
                .where(attendance_entries_table.c.session_id == session_obj.id)
                .order_by(attendance_entries_table.c.student_id)
            )
            .mappings()
            .all()
        )
        for row in rows:
            entry = row_to_entry(row)
            history_rows = (
                self._session.execute(
                    select(attendance_entry_history_table)
                    .where(attendance_entry_history_table.c.entry_id == entry.id)
                    .order_by(attendance_entry_history_table.c.created_at)
                )
                .mappings()
                .all()
            )
            for hr in history_rows:
                entry.history.append(row_to_history(hr))
            session_obj.entries[entry.student_id] = entry

    def _save_entries(self, session_obj: SessionAttendance) -> None:
        for entry in session_obj.entries.values():
            self._session.execute(
                insert(attendance_entries_table).values(**entry_to_row(entry, session_obj.id))
            )
            for snapshot in entry.history:
                self._session.execute(
                    insert(attendance_entry_history_table).values(
                        **history_to_row(entry.id, snapshot)
                    )
                )

    def _delete_entries(self, session_id: str) -> None:
        entry_ids = [
            r["id"]
            for r in self._session.execute(
                select(attendance_entries_table.c.id).where(
                    attendance_entries_table.c.session_id == session_id
                )
            ).mappings().all()
        ]
        for eid in entry_ids:
            self._session.execute(
                delete(attendance_entry_history_table).where(
                    attendance_entry_history_table.c.entry_id == eid
                )
            )
        self._session.execute(
            delete(attendance_entries_table).where(
                attendance_entries_table.c.session_id == session_id
            )
        )
