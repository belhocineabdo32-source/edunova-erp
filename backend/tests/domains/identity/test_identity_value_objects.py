from __future__ import annotations

import pytest

from app.domains.identity.identifiers import (
    CredentialId,
    RefreshTokenId,
    RoleAssignmentId,
    SessionId,
)
from app.domains.identity.value_objects.email import Email
from app.domains.identity.value_objects.password_hash import PasswordHash
from app.domains.identity.value_objects.permission_code import PermissionCode
from app.domains.identity.value_objects.username import Username


class TestEmail:
    def test_valid_email(self):
        email = Email(value="student@example.com")
        assert email.value == "student@example.com"
        assert str(email) == "student@example.com"

    def test_valid_email_subdomain(self):
        assert Email(value="first.last+tag@sub.domain.org").value == "first.last+tag@sub.domain.org"

    def test_equality_by_value(self):
        assert Email(value="a@b.com") == Email(value="a@b.com")
        assert Email(value="a@b.com") != Email(value="c@d.com")
        assert hash(Email(value="a@b.com")) == hash(Email(value="a@b.com"))

    def test_empty_rejected(self):
        with pytest.raises(Exception):
            Email(value="   ")

    def test_missing_at_rejected(self):
        with pytest.raises(ValueError):
            Email(value="notanemail")

    def test_missing_domain_rejected(self):
        with pytest.raises(ValueError):
            Email(value="a@b")

    def test_invalid_tld_rejected(self):
        with pytest.raises(ValueError):
            Email(value="a@b.c")

    def test_too_long_rejected(self):
        with pytest.raises(ValueError):
            Email(value=f"{'a' * 250}@example.com")


class TestUsername:
    def test_valid_username(self):
        username = Username(value="alice.smith")
        assert username.value == "alice.smith"
        assert str(username) == "alice.smith"

    def test_equality_by_value(self):
        assert Username(value="alice") == Username(value="alice")
        assert hash(Username(value="alice")) == hash(Username(value="alice"))

    def test_too_short_rejected(self):
        with pytest.raises(ValueError):
            Username(value="ab")

    def test_too_long_rejected(self):
        with pytest.raises(ValueError):
            Username(value="a" * 51)

    def test_empty_rejected(self):
        with pytest.raises(Exception):
            Username(value="")

    def test_invalid_characters_rejected(self):
        with pytest.raises(ValueError):
            Username(value="alice smith!")


class TestPasswordHash:
    VALID = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$c29tZWhhc2h2YWx1ZWhlcmU"

    def test_valid_hash(self):
        assert PasswordHash(value=self.VALID).value == self.VALID

    def test_bcrypt_hash_accepted(self):
        bcrypt = "$2b$12$abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOP"
        assert PasswordHash(value=bcrypt).value == bcrypt

    def test_equality_by_value(self):
        assert PasswordHash(value=self.VALID) == PasswordHash(value=self.VALID)

    def test_empty_rejected(self):
        with pytest.raises(Exception):
            PasswordHash(value="")

    def test_plaintext_rejected(self):
        with pytest.raises(ValueError):
            PasswordHash(value="plaintext-password")

    def test_too_short_rejected(self):
        with pytest.raises(ValueError):
            PasswordHash(value="$abc123")

    def test_whitespace_rejected(self):
        with pytest.raises(ValueError):
            PasswordHash(value="$argon2id$v=19$m=1 $hashed value here")


class TestPermissionCode:
    def test_valid_code(self):
        code = PermissionCode(value="student.program.create")
        assert code.value == "student.program.create"

    def test_module_property(self):
        assert PermissionCode(value="student.program.create").module == "student"

    def test_action_property(self):
        assert PermissionCode(value="student.program.create").action == "program.create"

    def test_minimal_two_segments(self):
        assert PermissionCode(value="finance.pay").value == "finance.pay"

    def test_equality_by_value(self):
        assert PermissionCode(value="finance.pay") == PermissionCode(value="finance.pay")

    def test_single_segment_rejected(self):
        with pytest.raises(ValueError):
            PermissionCode(value="finance")

    def test_uppercase_segment_rejected(self):
        with pytest.raises(ValueError):
            PermissionCode(value="Finance.pay")

    def test_empty_rejected(self):
        with pytest.raises(Exception):
            PermissionCode(value="")


class TestIdentityIdentifiers:
    @pytest.mark.parametrize("identifier_cls", [SessionId, CredentialId, RoleAssignmentId, RefreshTokenId])
    def test_identifier_accepts_value(self, identifier_cls):
        identifier = identifier_cls("id-123")
        assert identifier.value == "id-123"
        assert str(identifier) == "id-123"

    @pytest.mark.parametrize("identifier_cls", [SessionId, CredentialId, RoleAssignmentId, RefreshTokenId])
    def test_identifier_rejects_empty(self, identifier_cls):
        with pytest.raises(Exception):
            identifier_cls("")

    @pytest.mark.parametrize("identifier_cls", [SessionId, CredentialId, RoleAssignmentId, RefreshTokenId])
    def test_identifier_equality_by_type_and_value(self, identifier_cls):
        assert identifier_cls("x") == identifier_cls("x")
        assert identifier_cls("x") != identifier_cls("y")
        assert hash(identifier_cls("x")) == hash(identifier_cls("x"))

    def test_identifiers_of_different_types_are_distinct(self):
        assert SessionId("x") != CredentialId("x")
