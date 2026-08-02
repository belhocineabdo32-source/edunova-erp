from __future__ import annotations

from abc import ABC, abstractmethod


class Policy(ABC):
    """Base class for domain policies.

    Policies encapsulate business rules that may vary or require
    cross-domain data. Policy methods return boolean (can/cannot)
    rather than void. Policies are injected into domain services
    or aggregate roots.
    """

    @abstractmethod
    def policy_name(self) -> str: ...

    @abstractmethod
    def description(self) -> str: ...
