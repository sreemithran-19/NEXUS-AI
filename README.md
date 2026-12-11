# NEXUS AI

A local-first personal intelligence workspace for project development, learning, research, planning, and carefully controlled automation.

## Product principles

- **One workspace, multiple models:** begin with OpenAI and keep the provider layer replaceable so Gemini, Kimi, and local models can be added later.
- **Useful memory, not indiscriminate logging:** store user-approved facts, project context, decisions, and source provenance with controls to inspect, edit, and delete.
- **Semi-autonomous by design:** reading is low-risk; preparing drafts is separate from executing actions; consequential actions require explicit approval.
- **Auditable tools:** record tool use and outcomes. Do not let a model execute arbitrary shell commands or silently perform external actions.
- **Local-first foundation:** PostgreSQL is the planned local system of record, with pgvector available for later semantic retrieval.

## Current milestone

**Milestone 1 — Backend foundation**

This commit establishes:
- FastAPI application shell
- Environment-based settings
- Structured application logging
- CORS for the local frontend
- `GET /api/health`
- Automated health endpoint test
- Local PostgreSQL/pgvector Docker Compose configuration for the next database milestone

The API does **not** connect to PostgreSQL yet. Database models, migrations, and persistence are the next milestone.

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

### 2. Create the backend environment

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` before adding any provider credentials. Never commit a real API key.

### 3. Run the API

From the `backend` directory:

```powershell
uvicorn app.main:app --reload
```

Open:
- API health: http://localhost:8000/api/health
- API documentation: http://localhost:8000/docs

### 4. Run the tests

From the `backend` directory:

```powershell
pytest
```

### 5. Prepare the local database for the next milestone

At the repository root, copy `.env.example` to `.env`, set a strong local-only `POSTGRES_PASSWORD`, then run:

```powershell
docker compose up -d
```

The database container is infrastructure preparation only in Milestone 1; the API will connect to it after the database milestone is implemented.

## Development roadmap

1. Backend foundation and health checks — current
2. PostgreSQL connection, models, and Alembic migrations
3. Provider interface and OpenAI adapter
4. Persistent conversations and chat API
5. Next.js chat interface
6. Inspectable memory and project knowledge
7. Agent orchestration, tool permissions, and audit trail
8. Voice and n8n automation
9. PWA/mobile experience and desktop packaging

Build and validate one milestone at a time. Do not add all agents, automations, or integrations before the core chat and persistence layers are reliable.
