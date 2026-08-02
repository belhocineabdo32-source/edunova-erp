from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import TypeVar, cast

from app.domains.shared.current_user import ICurrentUser
from app.infrastructure.current_user import InfrastructureCurrentUser

T = TypeVar("T")


class CompositionRoot:
    """Minimal composition root for the application.

    Maps shared-kernel abstractions (ICurrentUser) to infrastructure
    implementations. The application layer depends only on abstractions and
    never imports infrastructure — DI supplies the concrete implementation.
    """

    def __init__(self) -> None:
        self._factories: dict[type, Callable[[], object]] = {
            ICurrentUser: InfrastructureCurrentUser.anonymous,
        }

    def register(self, abstraction: type, factory: Callable[[], object]) -> None:
        self._factories[abstraction] = factory

    def resolve(self, abstraction: type[T]) -> T:
        factory = self._factories.get(abstraction)
        if factory is None:
            raise KeyError(f"No binding registered for {abstraction.__name__}")
        return cast(T, factory())


def provide_current_user(
    claims: Mapping[str, object] | None = None,
) -> ICurrentUser:
    """Resolve the current user from framework identity claims.

    This is the DI entry point: the application layer receives an ICurrentUser
    without ever knowing which concrete implementation (or identity provider)
    produced it.
    """
    if claims is None:
        return InfrastructureCurrentUser.anonymous()
    return InfrastructureCurrentUser.from_claims(claims)
