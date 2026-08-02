from __future__ import annotations

import pytest

from app.domains.shared.concurrency_token import ConcurrencyToken
from app.domains.shared.exceptions import ValidationError


class TestConcurrencyTokenCreation:
    def test_default_version_is_one(self):
        token = ConcurrencyToken()
        assert token.version == 1

    def test_creates_with_custom_version(self):
        token = ConcurrencyToken(version=5)
        assert token.version == 5

    def test_initial_returns_version_one(self):
        token = ConcurrencyToken.initial()
        assert token.version == 1

    def test_initial_is_new_instance(self):
        a = ConcurrencyToken.initial()
        b = ConcurrencyToken.initial()
        assert a is not b
        assert a == b

    def test_creates_with_version_one_explicit(self):
        token = ConcurrencyToken(version=1)
        assert token.version == 1


class TestConcurrencyTokenIncrement:
    def test_increment_returns_new_instance(self):
        original = ConcurrencyToken(version=1)
        incremented = original.increment()
        assert incremented is not original

    def test_increment_increases_version_by_one(self):
        token = ConcurrencyToken(version=1)
        result = token.increment()
        assert result.version == 2

    def test_increment_from_five(self):
        token = ConcurrencyToken(version=5)
        result = token.increment()
        assert result.version == 6

    def test_increment_preserves_original(self):
        original = ConcurrencyToken(version=3)
        original.increment()
        assert original.version == 3

    def test_multiple_increments(self):
        token = ConcurrencyToken(version=1)
        token = token.increment()
        token = token.increment()
        token = token.increment()
        assert token.version == 4

    def test_increment_chain(self):
        result = ConcurrencyToken(version=1).increment().increment()
        assert result.version == 3

    def test_increment_from_initial(self):
        token = ConcurrencyToken.initial()
        result = token.increment()
        assert result.version == 2

    def test_increment_large_number(self):
        token = ConcurrencyToken(version=999999)
        result = token.increment()
        assert result.version == 1000000

    def test_increment_does_not_mutate_default(self):
        a = ConcurrencyToken(version=1)
        b = a.increment()
        assert a.version == 1
        assert b.version == 2


class TestConcurrencyTokenCompatibility:
    def test_same_version_is_compatible(self):
        a = ConcurrencyToken(version=3)
        b = ConcurrencyToken(version=3)
        assert a.is_compatible_with(b)

    def test_different_versions_not_compatible(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=2)
        assert not a.is_compatible_with(b)

    def test_initial_is_compatible_with_default(self):
        a = ConcurrencyToken.initial()
        b = ConcurrencyToken()
        assert a.is_compatible_with(b)

    def test_incremented_not_compatible_with_original(self):
        original = ConcurrencyToken(version=1)
        incremented = original.increment()
        assert not original.is_compatible_with(incremented)

    def test_self_is_compatible(self):
        token = ConcurrencyToken(version=5)
        assert token.is_compatible_with(token)


class TestConcurrencyTokenEquality:
    def test_equal_with_same_version(self):
        a = ConcurrencyToken(version=3)
        b = ConcurrencyToken(version=3)
        assert a == b

    def test_not_equal_with_different_version(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=2)
        assert a != b

    def test_default_and_initial_are_equal(self):
        a = ConcurrencyToken()
        b = ConcurrencyToken.initial()
        assert a == b

    def test_incremented_not_equal_to_original(self):
        a = ConcurrencyToken(version=1)
        b = a.increment()
        assert a != b

    def test_not_equal_to_non_concurrency_token(self):
        token = ConcurrencyToken(version=1)
        assert token != "1"
        assert token != 1
        assert token != None


class TestConcurrencyTokenHashing:
    def test_same_version_produces_same_hash(self):
        a = ConcurrencyToken(version=3)
        b = ConcurrencyToken(version=3)
        assert hash(a) == hash(b)

    def test_different_version_produces_different_hash(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=2)
        assert hash(a) != hash(b)

    def test_can_use_in_set(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=1)
        s = {a, b}
        assert len(s) == 1

    def test_can_use_as_dict_key(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=1)
        d = {a: "value"}
        assert d[b] == "value"

    def test_dict_with_different_versions(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=2)
        d = {a: "first", b: "second"}
        assert len(d) == 2
        assert d[a] == "first"
        assert d[b] == "second"

    def test_set_with_incremented_token(self):
        original = ConcurrencyToken(version=1)
        incremented = original.increment()
        s = {original, incremented}
        assert len(s) == 2


class TestConcurrencyTokenImmutability:
    def test_cannot_mutate_version(self):
        token = ConcurrencyToken(version=1)
        with pytest.raises(Exception):
            token.version = 2  # type: ignore[misc]

    def test_is_frozen_dataclass(self):
        import dataclasses
        token = ConcurrencyToken(version=1)
        assert dataclasses.is_dataclass(token)
        with pytest.raises(dataclasses.FrozenInstanceError):
            token.version = 2

    def test_increment_returns_new_not_mutated(self):
        token = ConcurrencyToken(version=1)
        _ = token.increment()
        assert token.version == 1


class TestConcurrencyTokenValidation:
    def test_rejects_zero(self):
        with pytest.raises(ValidationError):
            ConcurrencyToken(version=0)

    def test_rejects_negative(self):
        with pytest.raises(ValidationError):
            ConcurrencyToken(version=-1)

    def test_rejects_large_negative(self):
        with pytest.raises(ValidationError):
            ConcurrencyToken(version=-100)

    def test_accepts_one(self):
        token = ConcurrencyToken(version=1)
        assert token.version == 1

    def test_accepts_large_positive(self):
        token = ConcurrencyToken(version=1000000)
        assert token.version == 1000000

    def test_initial_does_not_raise(self):
        token = ConcurrencyToken.initial()
        assert token.version == 1


class TestConcurrencyTokenSerialization:
    def test_repr_contains_version(self):
        token = ConcurrencyToken(version=5)
        r = repr(token)
        assert "ConcurrencyToken" in r
        assert "5" in r

    def test_str_contains_version(self):
        token = ConcurrencyToken(version=3)
        s = str(token)
        assert "3" in s

    def test_repr_of_default(self):
        token = ConcurrencyToken()
        r = repr(token)
        assert "ConcurrencyToken" in r
        assert "1" in r


class TestConcurrencyTokenEdgeCases:
    def test_increment_chain_of_ten(self):
        token = ConcurrencyToken(version=1)
        for _ in range(10):
            token = token.increment()
        assert token.version == 11

    def test_is_compatible_with_self_after_increment_chain(self):
        token = ConcurrencyToken(version=1)
        for _ in range(5):
            token = token.increment()
        assert token.is_compatible_with(token)

    def test_no_framework_imports(self):
        import inspect
        source = inspect.getsource(ConcurrencyToken)
        assert "sqlalchemy" not in source.lower()
        assert "fastapi" not in source.lower()
        assert "postgres" not in source.lower()
        assert "psycopg" not in source.lower()


class TestConcurrencyTokenValueSemantics:
    def test_is_dataclass(self):
        import dataclasses
        assert dataclasses.is_dataclass(ConcurrencyToken)

    def test_has_value_semantics(self):
        a = ConcurrencyToken(version=1)
        b = ConcurrencyToken(version=1)
        assert a.__class__ is b.__class__
        assert hash(a) == hash(b)
        assert a == b
