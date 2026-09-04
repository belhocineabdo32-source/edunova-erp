"""MAS Academic Content Knowledge Base — domain exceptions."""
from __future__ import annotations


class AcademicContentError(Exception):
    """Base error for the MAS Academic Content KB domain."""


class InvalidAcademicContentError(AcademicContentError):
    """Raised when a KB aggregate/entity fails its invariant."""
