# NEXUS AI Frontend

Responsive Next.js chat workspace for the NEXUS FastAPI backend.

## Requirements

- Node.js 20.9 or newer (Node.js 22 is recommended)
- npm
- NEXUS backend running at `http://localhost:8000`

## Setup (Windows PowerShell)

From the repository root:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000.

The frontend uses `NEXT_PUBLIC_API_BASE_URL` to locate the backend. It does not contain or receive the OpenAI API key; all model calls remain on the backend.

## Validation

```powershell
npm run typecheck
npm run build
```
