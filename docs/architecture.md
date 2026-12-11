# NEXUS AI — Architecture Notes

## Current implementation

- FastAPI application shell and health endpoint
- Environment-based settings and centralized logging
- SQLAlchemy 2 async engine/session dependency
- Conversation and Message ORM models
- Alembic initial database schema migration
- Local PostgreSQL/pgvector Docker Compose service
- Provider-independent chat request/response contract
- OpenAI Responses API adapter
- Persistent conversation CRUD/read routes and message generation endpoint
- Bounded recent-message context (20 messages)
- User message persistence before model generation; no fabricated assistant reply on provider failure

The service currently has a single local development user model: authentication and multi-user isolation must be implemented before exposing it beyond localhost.

## Core request flow

1. The client sends a message to the FastAPI backend.
2. The backend validates the request and loads up to the most recent 20 conversation messages.
3. The provider adapter calls the configured model.
4. The backend stores the assistant response after successful generation.
5. The client receives the response and trace metadata.

Implement this as a persistent chat service before adding multi-agent orchestration.

## Planned modules

- **API layer:** HTTP routes, request validation, response schemas.
- **Services:** chat, conversation, memory, project, and approval logic.
- **Provider gateway:** common model interface; provider-specific clients stay isolated.
- **Database:** PostgreSQL, SQLAlchemy async sessions, Alembic migrations, pgvector later.
- **Orchestrator:** task classification and controlled routing to specialist capabilities.
- **Memory service:** retrieval and storage of curated user/project context.
- **Tool registry:** explicit tool schemas, permission levels, and execution records.
- **Frontend:** chat, project spaces, memory review, and action approval.

## Memory data principles

Memory records should carry, where applicable:
- category (profile preference, project fact, decision, or working note)
- content
- source/reference
- created and updated timestamps
- confidence or confirmation state
- project association
- user-editable/deletable state

Do not treat tentative ideas as confirmed decisions. Do not automatically save every message as durable memory.

## Action permission levels

- **Read:** retrieve information from permitted sources.
- **Prepare:** create a draft, proposed change, or execution plan without applying it.
- **Execute:** perform an external or consequential action only after explicit user approval.

Every tool must have a narrow schema and an auditable result. Never expose arbitrary shell execution to a model.

## Security baseline

- Keep API keys and database credentials on the backend.
- Keep secrets out of Git, frontend bundles, logs, and error messages.
- Validate inputs and bound conversation history.
- Apply timeouts and handle provider failures explicitly.
- Add authentication before exposing the service beyond localhost.
- Require approval for consequential actions and record the approval/outcome.
- Provide user controls to inspect, edit, and delete stored memory.
