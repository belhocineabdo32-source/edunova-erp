from __future__ import annotations

from app.domains.shared.guard import Guard
from app.domains.shared.identifier import Identifier


class AdmissionRequestId(Identifier[str]):
    """Strongly typed admission-request identifier (ADR-033 §5.2).

    Local subclass of the Shared Kernel ``Identifier`` (ADR-024) — zero
    Shared Kernel changes (ADR-031/032 precedent).
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionRequestId")
        super().__init__(value)


class AdmissionNoteId(Identifier[str]):
    """Strongly typed admission-note identifier (ADR-033 §5.3)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionNoteId")
        super().__init__(value)


class AdmissionRequestStatusHistoryEntryId(Identifier[str]):
    """Strongly typed status-history identifier (ADR-033 §19.5 —
    ``admission_request_status_history``, append-only)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionRequestStatusHistoryEntryId")
        super().__init__(value)


class AdmissionContactAttemptId(Identifier[str]):
    """Strongly typed contact-attempt identifier (ADR-033 §19.5 —
    ``admission_contact_attempts``, append-only)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionContactAttemptId")
        super().__init__(value)


class AdmissionManagementDecisionId(Identifier[str]):
    """Strongly typed management-decision identifier (ADR-033 §19.5 —
    ``admission_management_decisions``, append-only).

    Recording a decision executes nothing (§19.5, §19.9), so the row it
    identifies is a business record and never a command target.
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "AdmissionManagementDecisionId")
        super().__init__(value)


class PlacementTestId(Identifier[str]):
    """Strongly typed placement-test identifier (ADR-033 §20.6 item 2 —
    ``admission_placement_tests``).

    The name is released for the **Admission** BC only (§20.8). ADR-034 §13
    keeps ``placement_test`` forbidden as an Assessment-BC name, so no
    ``assessment``-side identifier may reuse it.
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PlacementTestId")
        super().__init__(value)


class PlacementResultId(Identifier[str]):
    """Strongly typed placement-result identifier (ADR-033 §20.6 item 3 —
    ``admission_placement_results``, at most one row per test)."""

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PlacementResultId")
        super().__init__(value)


class PlacementLevelOverrideId(Identifier[str]):
    """Strongly typed placement-level-override identifier (ADR-033 §20.6
    item 4 — ``admission_placement_level_overrides``, append-only).

    The row it identifies is a business record and never a command target:
    §20.6 forbids an UPDATE and a DELETE path at every layer.
    """

    def __init__(self, value: str) -> None:
        Guard.against_empty(value, "PlacementLevelOverrideId")
        super().__init__(value)