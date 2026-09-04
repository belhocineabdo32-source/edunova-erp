"""Cross-context composition adapters.

An adapter here belongs to **neither** bounded context it joins. It exists so
that one context can ask another to do something without importing it: the
consumer declares a port in its own application layer, the adapter implements
that port by calling the provider's own ratified surface, and the composition
root (the API route) is the only place where the two names meet.

Today this package holds one adapter — ACT-22's enrollment handoff.
"""
