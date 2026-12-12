# NEXUS AI

A local-first personal intelligence workspace for project development, learning, research, planning, and carefully controlled automation.

## Product principles

- **One workspace, multiple models:** OpenAI, Claude, and Perplexity share one provider interface.
- **Useful memory, not indiscriminate logging:** save facts, project context, preferences, and decisions with source details and controls to inspect, edit, confirm, archive, and delete.
- **Semi-autonomous by design:** reading is low-risk; preparing drafts is separate from executing actions; consequential workflow triggers require an explicit click.
- **Auditable tools:** workflow trigger attempts are recorded. The model cannot choose arbitrary webhook URLs or run arbitrary shell commands.
- **Local-first:** PostgreSQL is the system of record, with pgvector available for opt-in semantic memory retrieval.

## Current implementation

### AI providers and chat

- OpenAI Responses API provider
- Anthropic Claude Messages API provider
- Perplexity Agent API provider with web-search results and citations
- Provider selector in chat; configuration status is shown without exposing secrets
- Conversation history and bounded recent-message context
- Perplexity source links are stored on assistant messages and shown in chat

Perplexity uses its Agent API and web-search tool, not the legacy Sonar chat-completions endpoint. Provider integrations use API credentials; signing into consumer chat websites does not supply API credentials.

### Workflow automation

- Server-side allow-listed n8n webhook registry
- Workflow listing and explicit manual trigger from the NEXUS Automations page
- Payload size validation and HTTPS-only remote webhook URLs
- Optional server-side custom headers for webhook authentication
- Execution audit records with trigger status, HTTP status, timestamps, payload field names, and an n8n execution reference when returned

**Scope:** this is a webhook trigger and audit integration. It does not create n8n workflows, schedule them, or continuously poll for downstream completion. A successful triggered record means the webhook accepted the request; inspect n8n's Executions view for downstream progress. Create and publish the workflow in n8n before using its production webhook URL.

### Memory management

- Create, search, edit, confirm, archive, and permanently delete records
- Categories: profile, preference, project fact, decision, learning note, workflow, and general
- Confidence, project key, timestamps, and source provenance
- Explicit “Save to Memory” action on chat messages
- Captured messages start as **tentative**; only **confirmed** records are automatically considered for chat context
- Retrieval of up to five confirmed records using pgvector semantic similarity when explicitly enabled, with keyword matching as fallback
- Embeddings are generated for new or content-edited memories only when `MEMORY_EMBEDDINGS_ENABLED=true` and `OPENAI_API_KEY` is configured
- “Index existing” in the Memory page backfills older records in bounded batches
- Existing memories without embeddings continue to use keyword matching until edited or indexed with the Memory page action; tentative and archived records are never added to chat context

Automatic memory extraction, project workspaces, voice, multi-agent orchestration, authentication, and scheduled automation are not implemented yet.

## Architecture

- Backend: Python, FastAPI, SQLAlchemy 2 async, Alembic
- Database: PostgreSQL 16 with pgvector and a cosine-similarity HNSW index for semantic memory retrieval
- Frontend: Next.js, React, TypeScript
- Provider gateway: OpenAI, Anthropic Claude, Perplexity
- Workflow connector: allow-listed n8n production webhooks
- Later clients: responsive PWA and desktop packaging

## Local setup (Windows PowerShell)

### 1. Clone the repository

    git clone https://github.com/sreemithran-19/NEXUS-AI.git
    cd NEXUS-AI

### 2. Start local PostgreSQL

At the repository root:

    Copy-Item .env.example .env

Set a strong local-only POSTGRES_PASSWORD in the root .env, then run:

    docker compose up -d
    docker compose ps

### 3. Configure and install the backend

    cd backend
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    Copy-Item .env.example .env

In backend/.env, set the same PostgreSQL password in DATABASE_URL. Configure only the providers you plan to use:

    DEFAULT_PROVIDER=openai
    OPENAI_API_KEY=
    OPENAI_MODEL=
    MEMORY_EMBEDDINGS_ENABLED=false
    OPENAI_EMBEDDING_MODEL=text-embedding-3-small
    ANTHROPIC_API_KEY=
    ANTHROPIC_MODEL=
    PERPLEXITY_API_KEY=
    PERPLEXITY_EFFORT=fast

Use API keys issued by the relevant provider's developer platform and a model identifier enabled for that API account. Keep all keys in backend/.env; never place them in the frontend or commit them. Consumer chat subscriptions and API usage/billing are separate. Semantic memory is off by default. To enable it, set `MEMORY_EMBEDDINGS_ENABLED=true` and configure `OPENAI_API_KEY`. NEXUS sends saved memory text and each chat query to OpenAI's embeddings API; disable the setting to keep retrieval keyword-only.

For n8n, see docs/n8n-setup.md. The integration is disabled until N8N_ENABLED=true and at least one named webhook is registered.

### 4. Apply all database migrations and start the backend

From the backend directory:

    alembic upgrade head
    uvicorn app.main:app --reload

Open:
- API health: http://localhost:8000/api/health
- API documentation: http://localhost:8000/docs

### 5. Install and start the frontend

Open a second terminal at the repository root:

    cd frontend
    Copy-Item .env.example .env.local
    npm install
    npm run dev

Open http://localhost:3000.

Main pages:
- Chat: http://localhost:3000
- Automations: http://localhost:3000/automations
- Memory: http://localhost:3000/memory

### 6. Run validation

Backend, from backend:

    pytest

Frontend, from frontend:

    npm run typecheck
    npm run build

GitHub Actions also checks PostgreSQL migrations, backend tests, frontend type-checking, and production build. Provider tests use mocks; live requests still require your own API credentials.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/health | Health check |
| GET | /api/providers | Provider configuration status |
| POST | /api/conversations | Create a conversation |
| GET | /api/conversations | List conversations |
| GET | /api/conversations/{id} | Read conversation and messages |
| POST | /api/conversations/{id}/messages | Send message to selected provider |
| GET | /api/automations | List registered n8n workflows |
| POST | /api/automations/{key}/trigger | Manually trigger allow-listed webhook |
| GET | /api/automations/executions | List trigger audit history |
| GET | /api/memories | Search/filter memory |
| POST | /api/memories | Create memory |
| POST | /api/memories/from-message/{id} | Save a chat message as tentative memory |
| POST | /api/memories/reindex | Backfill missing memory embeddings in a bounded batch |
| PATCH | /api/memories/{id} | Edit/confirm/archive memory |
| DELETE | /api/memories/{id} | Permanently delete memory |

## Important security boundary

This is a local single-user development version and does not yet implement login or multi-user isolation. Keep it on localhost. Do not expose the API to the public internet until authentication, authorization, deployment secrets, and per-user data isolation are implemented.

## Roadmap

1. Backend, local database, and persistent chat — implemented
2. OpenAI, Claude, Perplexity providers — implemented; credentials configured by the user
3. n8n webhook trigger and audit integration — implemented; requires an existing published n8n workflow
4. Inspectable memory CRUD and confirmed-only chat context — implemented
5. Opt-in pgvector semantic memory with keyword fallback — implemented; project spaces and memory summarization remain next
6. Controlled multi-agent orchestration and approvals
7. Voice, recurring automation, and PWA/desktop clients


## Central Intelligence Engine (Phase 3 v1)

The chat API now classifies each incoming request before provider generation. Simple questions stay on the direct-answer route; broader build/research/design requests receive a bounded, inspectable plan with acceptance criteria and explicit limits. Each chat cycle persists an intelligence run linked to its conversation.

- Chat response includes `intelligence_plan` and `intelligence_run_id`.
- Retrieve run history with `GET /api/conversations/{conversation_id}/intelligence-runs`.
- Plans are deterministic and currently use transparent lexical signals.
- Risk labels are informational metadata, not permission grants or a substitute for safety checks.
- This version makes one provider call and does not execute tools or delegate to specialist agents.
- Apply the new database migration with `alembic upgrade head` from the backend environment.

See [Phase 3 implementation notes](docs/phase-3-intelligence-engine.md).
