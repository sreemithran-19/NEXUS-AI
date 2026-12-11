# NEXUS AI

A local-first personal intelligence workspace for project development, learning, research, planning, and carefully controlled automation.

## Product principles

- **One workspace, multiple models:** begin with OpenAI and keep the provider layer replaceable so Gemini, Kimi, and local models can be added later.
- **Useful memory, not indiscriminate logging:** store user-approved facts, project context, decisions, and source provenance with controls to inspect, edit, and delete.
- **Semi-autonomous by design:** reading is low-risk; preparing drafts is separate from executing actions; consequential actions require explicit approval.
- **Auditable tools:** record tool use and outcomes. Do not let a model execute arbitrary shell commands or silently perform external actions.
- **Local-first foundation:** PostgreSQL is the system of record, with pgvector reserved for later semantic retrieval.

## Current implementation

**Milestones 1–2 — Backend foundation and database layer**

The repository now contains:
- FastAPI application shell, environment settings, logging, CORS, and `GET /api/health`
- PostgreSQL/pgvector Docker Compose service
- SQLAlchemy 2 async engine/session dependency
- Conversation and Message ORM models with UUID keys, timestamps, role validation, and cascading ownership
- Alembic async migration environment and initial schema revision
- Health endpoint tests and isolated async model tests using SQLite

The chat API and OpenAI model adapter are **not implemented yet**. Those are the next milestones.

## Planned architecture

- Backend: Python, FastAPI, SQLAlchemy 2 async, Alembic
- Database: PostgreSQL with pgvector
- Frontend: Next.js, React, TypeScript
- First model provider: OpenAI, behind a provider-independent interface
- Later integrations: Gemini, Kimi, Ollama, n8n
- Later clients: responsive web/PWA, then desktop packaging with Tauri

## Local setup (Windows PowerShell)

### 1. Clone the repository

```powershell
git clone https://github.com/sreemithran-19/NEXUS-AI.git
cd NEXUS-AI
```

### 2. Configure the local database

At the repository root:

```powershell
Copy-Item .env.example .env
```

Edit the root `.env` and set a strong local-only `POSTGRES_PASSWORD`.

Start PostgreSQL:

```powershell
docker compose up -d
docker compose ps
```

### 3. Configure and install the backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and replace the password in `DATABASE_URL` with the same password used in the root `.env`. Keep any future provider API key in this backend-only file; never commit it.

### 4. Apply the database migration

From the `backend` directory:

```powershell
alembic upgrade head
```

### 5. Run the API

```powershell
uvicorn app.main:app --reload
```

Open:
- API health: http://localhost:8000/api/health
- API documentation: http://localhost:8000/docs

### 6. Run the tests

From the `backend` directory:

```powershell
pytest
```

The database model tests use an isolated in-memory SQLite database, so they do not require a running PostgreSQL container.

## Development roadmap

1. Backend foundation and health checks — committed
2. PostgreSQL models, sessions, and Alembic migrations — committed; run locally to verify
3. Provider-independent model interface and OpenAI adapter — next
4. Persistent conversation/chat API
5. Next.js chat interface
6. Inspectable memory and project knowledge
7. Agent orchestration, tool permissions, and audit trail
8. Voice and n8n automation
9. PWA/mobile experience and desktop packaging

Build and validate one milestone at a time. Do not add all agents, automations, or integrations before the core chat and persistence layers are reliable.
