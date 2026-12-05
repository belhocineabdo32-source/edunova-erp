from __future__ import annotations

from enum import Enum


class InvoiceLineType(str, Enum):
    """P2 — invoice line-item categories (BR-FIN-007).

    ``TUITION`` and ``REGISTRATION`` are the two components every new
    invoice is built from; ``BOOKS`` / ``MATERIALS`` / ``ACTIVITIES`` are
    the remaining documented categories, reserved for the book-sale and
    activity work that is still out of scope. Values are the production
    ``invoicelinetype`` enum tokens verbatim.

    No negative line exists: a discount reduces the tuition component
    before the line is built, and the sum of the lines must equal the
    invoice amount (P2 invariant).
    """

    TUITION = "TUITION"
    REGISTRATION = "REGISTRATION"
    BOOKS = "BOOKS"
    MATERIALS = "MATERIALS"
    ACTIVITIES = "ACTIVITIES"
