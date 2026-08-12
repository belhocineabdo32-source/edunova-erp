from __future__ import annotations

"""Teacher application layer (ADR-041 §11).

Commands / queries / handlers for the ratified Teacher lifecycle
(RT-1…RT-6). The deactivation/reactivation edges coordinate the EXISTING
Identity machinery (DeactivateUserCommand / ReactivateUserCommand) at
this layer — the Teacher BC never writes Identity tables directly
(single-writer discipline, RT-6; ADR-041 §10).
"""
