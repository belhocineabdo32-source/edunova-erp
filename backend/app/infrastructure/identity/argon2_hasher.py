from __future__ import annotations

from pwdlib import PasswordHash as PwdlibPasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher as PwdlibArgon2Hasher

from app.application.identity.services.password_service import (
    IPasswordHasher,
    IPasswordVerifier,
)
from app.domains.identity.value_objects.password_hash import PasswordHash


class Argon2Hasher(IPasswordHasher, IPasswordVerifier):
    """Argon2id password hashing + verification (pwdlib).

    The hashing algorithm is replaceable by construction: this class is one
    implementation of the ``IPasswordHasher`` / ``IPasswordVerifier``
    abstractions and can be swapped for a bcrypt/scrypt implementation without
    touching domain or application code.

    Argon2id verification is inherently constant-time (the library performs a
    full computation regardless of whether the supplied secret matches).
    """

    def __init__(self, hasher: PwdlibPasswordHash | None = None) -> None:
        # Default: Argon2id with pwdlib's recommended parameters.
        self._hasher = hasher or PwdlibPasswordHash([PwdlibArgon2Hasher()])

    def hash(self, plaintext: str) -> PasswordHash:
        return PasswordHash(value=self._hasher.hash(plaintext))

    def needs_rehash(self, password_hash: PasswordHash) -> bool:
        try:
            return bool(
                self._hasher.current_hasher.check_needs_rehash(str(password_hash))
            )
        except Exception:
            # Unidentifiable hash — treat as needing a rehash so the caller can
            # replace it on next successful authentication.
            return True

    def verify(self, plaintext: str, password_hash: PasswordHash) -> bool:
        try:
            return bool(self._hasher.verify(plaintext, str(password_hash)))
        except Exception:
            # Malformed / unsupported hash format. Return False rather than
            # raising so the verifier never leaks hash-format details.
            return False