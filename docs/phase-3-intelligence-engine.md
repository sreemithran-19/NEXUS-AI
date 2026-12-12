# Phase 3 — Central Intelligence Engine v1

## Implemented in this increment
- Deterministic request classification into direct or planned handling.
- Complexity and risk labels with transparent lexical signals.
- Bounded, typed plans with dependencies and acceptance criteria.
- Existing provider adapter remains the sole model-call boundary.
- Simple questions remain on the direct path.

## Deliberate boundaries
- No autonomous agent delegation yet (Phase 4).
- No MCP discovery, arbitrary tool execution, or external side effects (Phase 5).
- Risk labels are routing metadata, not a safety decision or permission grant.
- No user profile or project context is assumed to exist; add those only after verified implementations are present.
- One provider call maximum per chat request in this version.

## Next work
1. Persist run records and expose run history/detail APIs.
2. Add project selection and ambiguity handling once Project Intelligence exists.
3. Introduce Planner and Critic specialist contracts in Phase 4.
4. Add allow-listed tool preparation and approval queue in Phase 5.
5. Add evidence-based evaluation and user-reviewed improvement proposals in Phase 6.
6. Add authentication and per-user ownership before public multi-user deployment.

## Validation
Run backend tests with python -m pytest -q from the backend directory and check migrations against a disposable PostgreSQL database. This increment is backend-only.


## Latest Phase 3 hardening
- The chat workspace now displays the latest persisted intelligence trace, including route, complexity, risk signal, plan steps, status, and outcome summary.
- The trace is planning metadata only. It does not represent specialist execution, a safety approval, or external tool activity.
- Request-signal matching ignores clear nearby negation (for example, "I do not want to deploy") to reduce false-positive risk and planning labels.
- CI covers backend tests, PostgreSQL migration application, frontend TypeScript checking, and production build.
