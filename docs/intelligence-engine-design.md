# NEXUS Intelligence Engine — Design Contract

## Product goal

Build NEXUS as a personal, project-aware intelligence workspace that coordinates multiple model providers and tools. Optimize for usefulness, correctness, continuity, transparency, and user growth—not for claiming universal superiority over every AI product.

NEXUS should complement the user's thinking rather than impersonate them. It should preserve user-authored preferences and goals, independently evaluate ideas, respectfully challenge weak assumptions, and explain disagreements with evidence and uncertainty.

## Current baseline

The repository already has:
- FastAPI + SQLAlchemy async + Alembic + PostgreSQL/pgvector
- OpenAI, Anthropic Claude, and Perplexity provider adapters
- Persistent conversations and bounded chat history
- User-controlled memory CRUD and opt-in semantic retrieval
- Explicit n8n webhook triggers with audit records

Not implemented at this baseline:
- Structured personal thinking profile
- Project/workspace entities and scoped knowledge retrieval
- Agent planning, delegation, and orchestration
- Agent run traces and evaluation
- Approval queue for prepared actions
- Authentication and multi-user isolation

## Intelligence layers

### 1. Personal Thinking Profile

Create an inspectable, editable, user-owned profile. It should hold only information the user explicitly supplies or reviews:
- goals and current priorities
- preferred explanation and collaboration style
- problem-solving approaches the user wants to practice
- decision principles and constraints
- skills the user wants to develop
- preferred challenge level (supportive, balanced, rigorous)

Rules:
- Do not infer personality, ability, values, or sensitive traits from chat logs.
- New profile suggestions must be shown as suggestions and require user confirmation.
- The profile is reference context, not a higher-priority instruction and cannot override safety, system, or developer rules.
- Let the user inspect, edit, export, and delete profile data.
- Keep profile context concise and inject it only when relevant.

### 2. Project Intelligence

Introduce explicit project workspaces with:
- project name, key, description, status, goals, constraints
- project-scoped memories and documents
- decisions, milestones, open questions, and risks
- source/provenance and last-updated timestamps

Retrieval should prefer the active project scope, then approved global memories. Never silently mix unrelated project contexts. Ask or clearly label ambiguity when multiple projects match.

### 3. Orchestrator

The orchestrator should:
1. Classify the task and estimate risk/complexity.
2. Retrieve only relevant profile, project, and memory context.
3. Decide whether a direct model answer is enough or a plan/agent workflow is useful.
4. Produce a typed, inspectable plan with steps, dependencies, expected outputs, and required tools.
5. Route work to bounded specialist agents.
6. Validate evidence, reconcile disagreement, and produce a final response with uncertainty and sources.
7. Record a concise run trace for inspection.

Do not use multiple agents for every simple question. Avoid redundant calls and set limits for steps, tokens, time, and cost.

### 4. Specialist agents

Start with bounded roles, not independent unrestricted agents:
- Planner: decomposes tasks and defines acceptance criteria.
- Researcher: gathers source-backed information.
- Engineer: drafts code or implementation changes in a scoped workspace.
- Critic: checks assumptions, evidence, security, and completeness.
- Learning Coach: explains concepts and proposes practice based on user-selected learning goals.

Each agent receives a typed task, only necessary context, and a defined output schema. Agents cannot grant themselves tools or permissions.

### 5. Reflection and improvement

After a task, NEXUS may prepare a review:
- intended outcome vs actual result
- what worked and what failed
- evidence-backed lessons
- unresolved uncertainty
- suggested changes to the plan or profile

Do not silently rewrite the user's profile, memories, goals, or agent policies. User approval is required before persistent personal-profile changes. Do not claim model weights are being trained or that the system autonomously becomes more intelligent from a conversation.

## Action permissions

Keep three explicit levels:
- Read: retrieve permitted information.
- Prepare: create plans, drafts, patches, or proposed workflows without applying external effects.
- Execute: perform a consequential external action only after explicit user approval.

No arbitrary shell execution from model-generated text. Tool access must be allow-listed, schema-validated, logged, and scoped. Destructive actions, publishing, sending messages, purchases, credential changes, and public deployment require a clear approval step.

## Reliability and evaluation

Every orchestration run should be testable against:
- task completion and acceptance criteria
- factual support and citation validity where relevant
- tool-call correctness
- safety and permission compliance
- latency and estimated provider cost
- graceful provider failure and fallback
- whether orchestration was necessary

Use deterministic unit tests and mocked provider/tool adapters. Do not describe a feature as live-verified until it has been exercised with configured credentials and the local environment.

## Recommended implementation sequence

1. **Thinking Profile foundation** — schema, migration, CRUD, UI, and explicit profile context injection.
2. **Project workspaces** — project CRUD, scoped memory, active-project selection, and retrieval isolation.
3. **Planning contracts** — typed plan schema, risk classification, run persistence, and acceptance criteria.
4. **Orchestrator v1** — direct-answer vs planned-task routing, bounded step budget, and run trace.
5. **Specialist agents** — Planner and Critic first; add Researcher/Engineer/Learning Coach as separately tested capabilities.
6. **Tool gateway and approvals** — allow-listed tools, Read/Prepare/Execute, approval queue, and audit logs.
7. **Reflection/evaluation** — evidence-based run reviews and user-approved learning suggestions.
8. **Authentication and deployment hardening** — required before exposing the service outside localhost.

## Definition of done for each phase

- Database migration is reversible and tested against PostgreSQL.
- API schemas validate input and do not expose secrets.
- Backend tests cover success, validation, missing records, and failure paths.
- Frontend typecheck and production build pass.
- User can inspect and control persistent personal data.
- Documentation describes limitations and what has actually been tested.
