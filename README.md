# NEXUS AI

A local-first personal intelligence workspace for project development, learning, research, planning, and carefully controlled automation.

## Product principles

- **One workspace, multiple models:** begin with OpenAI and keep the provider layer replaceable so Gemini, Kimi, and local models can be added later.
- **Useful memory, not indiscriminate logging:** store user-approved facts, project context, decisions, and source provenance with controls to inspect, edit, and delete.
- **Semi-autonomous by design:** reading is low-risk; preparing drafts is separate from executing actions; consequential actions require explicit approval.
- **Auditable tools:** record tool use and outcomes. Do not let a model execute arbitrary shell commands or silently perform external actions.
- **Local-first foundation:** PostgreSQL is the system of record, with pgvector reserved for later semantic retrieval.

## Current implementation

**Milestones 1–5 — Backend, database, provider adapter, chat API, and first web client**

The repository now contains:
- FastAPI application shell, environment settings, logging, CORS, and `GET /api/health`
- PostgreSQL/pgvector Docker Compose service
- SQLAlchemy 2 async engine/session dependency
- Conversation and Message ORM models with UUID keys, timestamps, role validation, and cascading ownership
- Alembic async migration environment and initial schema revision
- Provider-independent model interface and OpenAI Responses API adapter
- Persistent conversation endpoints and bounded recent-message context
- Responsive Next.js chat interface with conversation sidebar, history, composer, and error states
- Mock-based backend tests and GitHub Actions checks for PostgreSQL migrations, backend tests, frontend type-checking, and production build

The actual OpenAI call requires an API key and an explicit model ID in `backend/.env`. No model ID is assumed by the code. The memory system, project workspaces, voice, and agent orchestration are not implemented yet.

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

Edit `backend/.env` and replace the password in `DATABASE_URL` with the same password used in the root `.env`.

To enable live model responses, add your OpenAI API key and choose a model ID enabled for your API project:
- `OPENAI_API_KEY=...`
- `OPENAI_MODEL=...`

Keep these credentials in `backend/.env` only. Never put them in frontend code or commit them to Git. ChatGPT subscriptions and API usage are billed separately.

### 4. Apply the database migration and start the backend

From the `backend` directory:

```powershell
alembic upgrade head
uvicorn app.main:app --reload
```

Open:
- API health: http://localhost:8000/api/health
- API documentation: http://localhost:8000/docs

### 5. Install and start the frontend

Open a second terminal at the repository root:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000.

### 6. Run validation

Backend (from `backend`):

```powershell
pytest
```

Frontend (from `frontend`):

```powershell
npm run typecheck
npm run build
```

The backend automated tests use mock providers and an isolated in-memory SQLite database. They do not require a live OpenAI API key or PostgreSQL container.

## API endpoints

- `GET /api/health` — service health
- `POST /api/conversations` — create a conversation
- `GET /api/conversations` — list conversations
- `GET /api/conversations/{conversation_id}` — read a conversation and its messages
- `POST /api/conversations/{conversation_id}/messages` — save a user message and request an assistant reply

## Development roadmap

1. Backend foundation and health checks — committed
2. Database models, sessions, and Alembic migrations — committed
3. Provider interface and OpenAI adapter — committed
4. Persistent conversation/chat API — committed
5. First responsive chat client — committed; validation pending
6. Inspectable memory and project knowledge
7. Agent orchestration, tool permissions, and audit trail
8. Voice and n8n automation
9. PWA/mobile experience and desktop packaging

Build and validate one milestone at a time. Do not add all agents, automations, or integrations before the core chat and persistence layers are reliable.
