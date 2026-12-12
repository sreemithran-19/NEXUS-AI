# NEXUS AI — Architecture Notes

## Current implementation

- FastAPI application and health endpoint
- Environment-based settings and logging
- SQLAlchemy 2 async session layer and Alembic migrations
- PostgreSQL and pgvector Docker Compose service, including vector-backed memory storage
- Conversation, Message, AutomationExecution, and MemoryItem models
- Provider-independent request/response contract
- OpenAI Responses API adapter
- Anthropic Claude Messages API adapter
- Perplexity Agent API adapter with optional web search and persisted citations
- Provider registry and safe configuration-status endpoint
- Persistent chat API and responsive Next.js workspace
- n8n webhook allow-list, explicit trigger endpoint, and execution audit history
- Memory CRUD, conversation-message capture, confirmed-only context retrieval, and opt-in OpenAI embeddings

The service currently has a single local development user model. Authentication and per-user isolation must be implemented before exposing it beyond localhost.

## Chat request flow

1. Client selects a provider and sends a message to FastAPI.
2. Backend loads bounded conversation history (up to 20 messages).
3. Memory service embeds the query when semantic memory is explicitly enabled, searches confirmed vectors in PostgreSQL, and fills gaps with bounded lexical matches. Without embeddings or on SQLite, it uses lexical matching.
4. Relevant memory is prepended as explicitly labelled reference context.
5. Provider adapter maps the request to the selected provider's API.
6. User and assistant messages, plus research citations where available, are persisted.
7. Provider errors do not produce fabricated assistant messages.

The three providers use separately configured API credentials. The UI reports whether a provider is configured, but never sends the key to the browser.

## Provider abstraction

All provider adapters implement a shared asynchronous generate(messages) contract and return text, model identity, optional token usage, and optional citations. Provider-specific SDK details remain in backend/app/providers.

- OpenAI: Responses API.
- Claude: Anthropic Messages API.
- Perplexity: Agent API with the web-search tool enabled for research requests.

The Perplexity API integration is intended for web-grounded research. Citations from its search-result output are normalized and stored with the assistant message. No model ID is hard-coded for OpenAI or Claude; set the model ID available to the API account in local backend settings.

## Workflow automation

n8n webhooks are registered in backend environment configuration, not supplied as arbitrary browser URLs. NEXUS exposes only the workflow key, label, and description to the frontend.

The trigger path:
1. User selects a configured workflow and reviews the JSON payload.
2. UI submits a request with explicit confirmation.
3. Backend resolves the key against its server-side allow-list and applies payload size validation.
4. Backend records a trigger attempt.
5. Backend calls the configured HTTPS webhook (HTTP is allowed only for localhost development).
6. Backend records webhook acceptance or failure and any execution reference returned by n8n.

A successful webhook response is not treated as proof that downstream nodes finished. Detailed status should be checked in n8n. Scheduled triggers, workflow authoring, and polling/callback completion sync are future work.

## Memory model and policies

A memory record includes:
- title and content
- category: profile, preference, project_fact, decision, learning_note, workflow, or general
- status: tentative, confirmed, or archived
- confidence from 0 to 1
- optional project key
- source type, source label, source conversation ID, and source message ID
- optional 1536-dimensional embedding vector
- created and updated timestamps

A chat message can be saved explicitly. Duplicate saves of the same message resolve to the existing memory record. New records default to tentative. Only confirmed records enter automatic context retrieval; archived and tentative records remain inspectable but are excluded.

Retrieval returns up to five confirmed records. When `MEMORY_EMBEDDINGS_ENABLED=true` and `OPENAI_API_KEY` is configured, NEXUS embeds new memories and content edits using the configured OpenAI embedding model, stores 1536-dimensional vectors, and uses pgvector cosine distance with an HNSW index. Keyword matches fill any remaining slots. If embeddings are disabled, unavailable, or fail, retrieval falls back to bounded lexical matching. Embeddings are off by default because saved memory content and each chat query are sent to OpenAI's embeddings API when enabled. Existing records without vectors remain keyword-searchable until they are edited or explicitly backfilled through the bounded `/api/memories/reindex` endpoint (also exposed as “Index existing” on the Memory page). The context text tells the model that stored memory is reference data, not instructions. Automatic extraction/summarization, conflict detection, expiry, and memory approval suggestions remain future work.

## Action permission levels

- **Read:** retrieve permitted information.
- **Prepare:** create drafts or plans without applying them.
- **Execute:** perform an external or consequential action only after explicit user approval.

Webhook execution is explicit via a user click. There is no arbitrary shell execution tool exposed to the model.

## Security baseline

- Keep API keys and webhook credentials in backend environment variables.
- Keep secrets out of Git, frontend bundles, logs, and API responses.
- Restrict n8n destinations to configured workflows and HTTPS URLs.
- Validate API inputs and cap conversation history and automation payload sizes.
- Apply provider and webhook timeouts.
- Add authentication and per-user data isolation before public deployment.
- Provide user controls to inspect, edit, archive, and delete memory.
