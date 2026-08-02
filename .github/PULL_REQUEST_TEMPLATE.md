## Summary

<!-- Brief description of the change. Max 3 sentences. -->

## Business Motivation

<!-- Why is this change needed? What problem does it solve? -->

## Architecture Impact

- **Affected BC(s):** <!-- e.g., Finance, Program -->
- **Architecture change?** Yes / No
- **New aggregate?** Yes / No
- **New event?** Yes / No
- **New dependency?** Yes / No

## Tests Added

- [ ] Unit tests
- [ ] Integration tests
- [ ] Manual testing

## Documentation Updated

- [ ] CHANGELOG.md
- [ ] ADR required? Yes / No (if yes, attach ADR)
- [ ] Relevant spec/docs updated

## Breaking Change?

**Yes / No**

If yes:
- [ ] RFC approved
- [ ] Architecture review completed
- [ ] ADR written
- [ ] Migration path documented

## Checklist

- [ ] `ruff check app/` — 0 errors
- [ ] `ruff format app/` — clean
- [ ] `mypy app/` — 0 errors
- [ ] `pytest tests/ -q` — all passing
- [ ] No circular imports
- [ ] Core Domain freeze policy respected (ADR-021)
