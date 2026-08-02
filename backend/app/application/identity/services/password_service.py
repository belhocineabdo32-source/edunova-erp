from __future__ import annotations

from abc import ABC, abstractmethod

from app.domains.identity.value_objects.password_hash import PasswordHash


class IPasswordHasher(ABC):
    """Abstraction for password hashing.

    The hashing algorithm is replaceable — impose a new implementation
    (e.g. bcrypt → argon2id) without touching domain or application logic.
    """

    @abstractmethod
    def hash(self, plaintext: str) -> PasswordHash:
        """Produce an algorithmic, opaque PasswordHash from a plaintext secret.

        The returned value MUST contain an algorithm-tagged prefix (e.g.
        ``$argon2id$...``) — the ``PasswordHash`` VO enforces this invariant.
        """

    @abstractmethod
    def needs_rehash(self, password_hash: PasswordHash) -> bool:
        """Return ``True`` when the stored hash uses a weaker algorithm or
        parameters and should be upgraded on next successful authentication.
        """


class IPasswordVerifier(ABC):
    """Abstraction for password verification.

    Verification MUST use constant-time comparison.
    Plaintext secrets MUST never be logged, persisted, or exposed.
    """

    @abstractmethod
    def verify(self, plaintext: str, password_hash: PasswordHash) -> bool:
        """Return ``True`` when *plaintext* matches the stored *password_hash*.

        Uses constant-time comparison.
        """