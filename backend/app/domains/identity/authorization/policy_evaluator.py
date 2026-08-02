from __future__ import annotations

from app.domains.identity.authorization.context import AuthorizationContext
from app.domains.identity.authorization.decision import (
    AuthorizationDecision,
    AuthorizationFailure,
    AuthorizationResult,
)
from app.domains.identity.authorization.policies import AuthorizationPolicy


class PolicyEvaluator:
    """Evaluates a policy against a context and maps a DENY to a structured
    :class:`AuthorizationFailure`. Stateless and pure.
    """

    def evaluate(
        self, policy: AuthorizationPolicy, context: AuthorizationContext
    ) -> AuthorizationResult:
        decision = policy.evaluate(context)
        if decision is AuthorizationDecision.ALLOW:
            return AuthorizationResult.allow()
        return AuthorizationResult.deny(
            AuthorizationFailure(
                code=policy.failure_code(),
                message=(
                    f"Authorization denied by {policy.policy_name()}: "
                    f"{policy.description()}"
                ),
                policy=policy.policy_name(),
            )
        )
