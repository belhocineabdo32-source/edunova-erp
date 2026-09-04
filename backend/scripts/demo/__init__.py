"""ACT-16 — realistic demo dataset modules.

DEMO DATA ONLY (owner authorization ACT-16 §1). This package is data
seeding, not application feature development: every row is written through
an already-certified application handler, and no module here adds a
business capability, a rule, a permission code or a state.

The single entry point stays ``scripts/seed_demo_data.py`` — this package
holds the per-area seed steps it calls, so there is exactly ONE demo
initialization path (§5: no parallel database initialization architecture).
"""
