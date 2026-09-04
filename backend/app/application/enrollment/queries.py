from app.application.query import Query
from app.domains.shared.identifier import EnrollmentId


class GetEnrollmentByIdQuery(Query):
    def __init__(self, enrollment_id: EnrollmentId) -> None:
        self.enrollment_id = enrollment_id


class ListEnrollmentsQuery(Query):
    pass


class ListEnrollmentsByStatusQuery(Query):
    def __init__(self, status: str) -> None:
        self.status = status


class ListEnrollmentsByStudentQuery(Query):
    def __init__(self, student_id: str) -> None:
        self.student_id = student_id


class ListEnrollmentsByGroupQuery(Query):
    """ACT-10 (E-5): the roster of one group.

    ``group_id`` is the CURRENT group of the enrollment. Membership that a
    later assignment closed is history (``enrollment_group_assignments``
    keeps it) and is never part of a roster.
    """

    def __init__(self, group_id: str) -> None:
        self.group_id = group_id


class ListEnrollmentsPageQuery(Query):
    """CAP-02 — ``GET /enrollments``, resolved as one bounded SQL page.

    Carries the three optional filters the route already resolves and nothing
    else. The route keeps deciding which one applies — they are alternatives,
    first-supplied-wins, in the order ``group_id``, ``status``, ``student_id``
    — so this query only transports the resolved filter: no filter semantics
    move, and none is added.

    ``limit``/``offset`` reach the database as ``LIMIT``/``OFFSET``; this query
    does not describe a Python slice. Tenant scope is deliberately not a field
    — it is the repository's, resolved from the authenticated principal
    (ADR-027), and never a client input.
    """

    def __init__(
        self,
        *,
        status: str | None = None,
        student_id: str | None = None,
        group_id: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> None:
        self.status = status
        self.student_id = student_id
        self.group_id = group_id
        self.limit = limit
        self.offset = offset
