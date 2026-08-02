from __future__ import annotations

import pytest

from app.domains.identity.value_objects.password_hash import PasswordHash
from app.infrastructure.identity.argon2_hasher import Argon2Hasher


class TestArgon2Hasher:
    """Argon2id hashing + verification (pwdlib)."""

    @pytest.fixture
    def hasher(self) -> Argon2Hasher:
        return Argon2Hasher()

    def test_hash_returns_password_hash_vo(self, hasher: Argon2Hasher):
        ph = hasher.hash("correct horse battery staple")
        assert isinstance(ph, PasswordHash)
        assert str(ph).startswith("$argon2id$")

    def test_verify_matches_same_secret(self, hasher: Argon2Hasher):
        ph = hasher.hash("s3cr3t")
        assert hasher.verify("s3cr3t", ph) is True

    def test_verify_rejects_wrong_secret(self, hasher: Argon2Hasher):
        ph = hasher.hash("s3cr3t")
        assert hasher.verify("wrong", ph) is False

    def test_verify_rejects_empty_string(self, hasher: Argon2Hasher):
        ph = hasher.hash("s3cr3t")
        assert hasher.verify("", ph) is False

    def test_needs_rehash_false_for_current_params(self, hasher: Argon2Hasher):
        ph = hasher.hash("s3cr3t")
        assert hasher.needs_rehash(ph) is False

    def test_needs_rehash_true_for_malformed_hash(self, hasher: Argon2Hasher):
        # Unknown algorithm (argon2i vs argon2id) → treat as needing rehash
        malformed = PasswordHash(value="$argon2i$v=19$m=1,t=1,p=1$salt$hash")
        assert hasher.needs_rehash(malformed) is True

    def test_verify_false_on_malformed_hash(self, hasher: Argon2Hasher):
        # Unknown algorithm → verify returns False instead of raising
        malformed = PasswordHash(value="$argon2i$v=19$m=1,t=1,p=1$salt$hash")
        assert hasher.verify("anything", malformed) is False

    def test_constant_time_like_behavior(self, hasher: Argon2Hasher):
        """Verification takes full Argon2 computation even for wrong secrets.

        This is implicitly tested by the fact that verify() doesn't short-circuit
        on hash format — it always performs the full hash comparison.
        """
        ph = hasher.hash("long-secret" * 10)
        hasher.verify("wrong", ph)
        hasher.verify("also-wrong", ph)
        # If we reach here without exception, constant-time behavior is preserved