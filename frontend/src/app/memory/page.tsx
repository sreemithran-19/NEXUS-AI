"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  MemoryCategory,
  MemoryDraft,
  MemoryRecord,
  MemoryStatus,
  createMemory,
  deleteMemory,
  listMemories,
  reindexMissingMemories,
  updateMemory,
} from "@/lib/api";

const categories: { value: MemoryCategory; label: string }[] = [
  { value: "profile", label: "Profile" },
  { value: "preference", label: "Preference" },
  { value: "project_fact", label: "Project fact" },
  { value: "decision", label: "Decision" },
  { value: "learning_note", label: "Learning note" },
  { value: "workflow", label: "Workflow" },
  { value: "general", label: "General" },
];

const emptyDraft: MemoryDraft = {
  title: "",
  content: "",
  category: "general",
  status: "tentative",
  confidence: 0.75,
  project_key: "",
};

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export default function MemoryPage() {
  const [memories, setMemories] = useState<MemoryRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState<MemoryDraft>(emptyDraft);
  const [queryInput, setQueryInput] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [reindexing, setReindexing] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function loadMemories() {
    const items = await listMemories({
      q: queryInput.trim() || undefined,
      status: statusFilter || undefined,
      category: categoryFilter || undefined,
    });
    setMemories(items);
    if (selectedId && !items.some((item) => item.id === selectedId)) {
      setSelectedId(null);
      setDraft(emptyDraft);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const items = await listMemories();
        if (!cancelled) setMemories(items);
      } catch (reason) {
        if (!cancelled) {
          setError(reason instanceof Error ? reason.message : "Could not load memory records.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => { cancelled = true; };
  }, []);

  function beginNewMemory() {
    setSelectedId(null);
    setDraft(emptyDraft);
    setError("");
    setNotice("");
  }

  function selectMemory(memory: MemoryRecord) {
    setSelectedId(memory.id);
    setDraft({
      title: memory.title,
      content: memory.content,
      category: memory.category,
      status: memory.status,
      confidence: memory.confidence,
      project_key: memory.project_key ?? "",
    });
    setError("");
    setNotice("");
  }

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    try {
      await loadMemories();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Memory search failed.");
    }
  }

  async function handleReindex() {
    setError("");
    setNotice("");
    setReindexing(true);
    try {
      const result = await reindexMissingMemories(25);
      setNotice(
        `Indexed ${result.embedded} of ${result.attempted} attempted memories. ${result.remaining} record(s) still need indexing.`
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not index existing memories.");
    } finally {
      setReindexing(false);
    }
  }

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    setSaving(true);
    try {
      const payload: MemoryDraft = {
        ...draft,
        title: draft.title.trim(),
        content: draft.content.trim(),
        project_key: draft.project_key?.trim() || null,
      };
      if (selectedId) {
        await updateMemory(selectedId, payload);
        setNotice("Memory updated.");
      } else {
        const saved = await createMemory(payload);
        setSelectedId(saved.id);
        setNotice("Memory created. It remains tentative until you confirm it.");
      }
      await loadMemories();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save memory.");
    } finally {
      setSaving(false);
    }
  }

  async function confirmMemory(memory: MemoryRecord) {
    setError("");
    setNotice("");
    try {
      await updateMemory(memory.id, { status: "confirmed" });
      await loadMemories();
      setNotice("Memory confirmed. It can now be used as relevant chat context.");
      const refreshed = memories.find((item) => item.id === memory.id);
      if (refreshed) setDraft({ ...draft, status: "confirmed" });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not confirm memory.");
    }
  }

  async function archiveMemory(memory: MemoryRecord) {
    setError("");
    setNotice("");
    try {
      await updateMemory(memory.id, { status: "archived" });
      await loadMemories();
      setNotice("Memory archived. It will no longer be included in chat context.");
      if (selectedId === memory.id) setDraft({ ...draft, status: "archived" });
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not archive memory.");
    }
  }

  async function removeMemory(memory: MemoryRecord) {
    const accepted = window.confirm(
      `Permanently delete the memory “${memory.title}”? This cannot be undone.`
    );
    if (!accepted) return;
    setError("");
    setNotice("");
    try {
      await deleteMemory(memory.id);
      if (selectedId === memory.id) beginNewMemory();
      await loadMemories();
      setNotice("Memory permanently deleted.");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not delete memory.");
    }
  }

  return (
    <main className="management-page">
      <header className="management-topbar">
        <a className="management-brand" href="/">NEXUS<span>AI</span></a>
        <nav className="management-nav" aria-label="Workspace navigation">
          <a href="/">Chat</a>
          <a href="/automations">Automations</a>
          <a href="/memory" aria-current="page">Memory</a>
        </nav>
      </header>

      <section className="management-content">
        <div className="management-heading">
          <div>
            <p className="eyebrow">LONG-TERM KNOWLEDGE</p>
            <h1>Memory management</h1>
            <p className="management-subtitle">
              Keep useful project facts and decisions. Review each record, confirm what is reliable, and remove anything you no longer want stored.
            </p>
          </div>
          <button className="primary-action" onClick={beginNewMemory}>＋ New memory</button>
        </div>

        {error && <div className="error-banner" role="alert">{error}</div>}
        {notice && <div className="success-banner" role="status">{notice}</div>}

        <section className="management-card memory-search-card">
          <form className="memory-search" onSubmit={handleSearch}>
            <input
              className="memory-input"
              value={queryInput}
              onChange={(event) => setQueryInput(event.target.value)}
              placeholder="Search saved titles and content..."
              aria-label="Search memory records"
            />
            <select
              className="memory-select"
              value={categoryFilter}
              onChange={(event) => setCategoryFilter(event.target.value)}
              aria-label="Filter by category"
            >
              <option value="">All categories</option>
              {categories.map((item) => (
                <option value={item.value} key={item.value}>{item.label}</option>
              ))}
            </select>
            <select
              className="memory-select"
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              aria-label="Filter by status"
            >
              <option value="">All statuses</option>
              <option value="confirmed">Confirmed</option>
              <option value="tentative">Tentative</option>
              <option value="archived">Archived</option>
            </select>
            <button className="primary-action" type="submit">Search</button>
          </form>
        </section>

        <div className="management-grid memory-grid">
          <section className="management-card">
            <div className="card-heading">
              <div>
                <h2>Saved records</h2>
                <p>{memories.length} record{memories.length === 1 ? "" : "s"} in this view</p>
              </div>
              <div className="memory-heading-actions">
                <button className="text-action" onClick={() => void handleReindex()} disabled={reindexing}>
                  {reindexing ? "Indexing..." : "Index existing"}
                </button>
                <button className="text-action" onClick={() => void loadMemories()}>Refresh</button>
              </div>
            </div>

            {loading ? (
              <p className="muted-copy">Loading memory...</p>
            ) : memories.length === 0 ? (
              <div className="empty-config">
                <div className="empty-config-icon">◇</div>
                <h3>No matching memories</h3>
                <p>Create a record manually or use “Save to Memory” on a chat message.</p>
              </div>
            ) : (
              <div className="memory-list">
                {memories.map((memory) => (
                  <article
                    className={`memory-item ${selectedId === memory.id ? "selected" : ""}`}
                    key={memory.id}
                  >
                    <button className="memory-item-main" onClick={() => selectMemory(memory)}>
                      <div className="memory-item-top">
                        <strong>{memory.title}</strong>
                        <span className={`memory-status ${memory.status}`}>{memory.status}</span>
                      </div>
                      <p>{memory.content}</p>
                      <div className="memory-item-meta">
                        <span>{categories.find((item) => item.value === memory.category)?.label ?? memory.category}</span>
                        {memory.project_key && <span>{memory.project_key}</span>}
                        <span>{formatDate(memory.updated_at)}</span>
                      </div>
                    </button>
                    <div className="memory-item-actions">
                      {memory.status !== "confirmed" && memory.status !== "archived" && (
                        <button onClick={() => void confirmMemory(memory)}>Confirm</button>
                      )}
                      {memory.status !== "archived" && (
                        <button onClick={() => void archiveMemory(memory)}>Archive</button>
                      )}
                      <button className="danger-action" onClick={() => void removeMemory(memory)}>Delete</button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section className="management-card">
            <div className="card-heading">
              <div>
                <h2>{selectedId ? "Edit memory" : "Create memory"}</h2>
                <p>
                  {selectedId
                    ? "Update the stored record or change its confirmation status."
                    : "New records start as tentative so you can review them before they influence chat."}
                </p>
              </div>
              {selectedId && <span className="count-chip">Editing</span>}
            </div>

            <form className="memory-form" onSubmit={handleSave}>
              <label className="field-label" htmlFor="memory-title">Title</label>
              <input
                id="memory-title"
                className="memory-input"
                value={draft.title}
                onChange={(event) => setDraft({ ...draft, title: event.target.value })}
                placeholder="A short, clear memory title"
                maxLength={180}
                required
              />

              <label className="field-label" htmlFor="memory-content">Memory content</label>
              <textarea
                id="memory-content"
                className="memory-textarea"
                value={draft.content}
                onChange={(event) => setDraft({ ...draft, content: event.target.value })}
                placeholder="Write the fact, decision, or project context to remember..."
                rows={7}
                maxLength={12000}
                required
              />

              <div className="memory-form-row">
                <div>
                  <label className="field-label" htmlFor="memory-category">Category</label>
                  <select
                    id="memory-category"
                    className="memory-select"
                    value={draft.category}
                    onChange={(event) => setDraft({ ...draft, category: event.target.value as MemoryCategory })}
                  >
                    {categories.map((item) => (
                      <option value={item.value} key={item.value}>{item.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="field-label" htmlFor="memory-status">Status</label>
                  <select
                    id="memory-status"
                    className="memory-select"
                    value={draft.status}
                    onChange={(event) => setDraft({ ...draft, status: event.target.value as MemoryStatus })}
                  >
                    <option value="tentative">Tentative</option>
                    <option value="confirmed">Confirmed</option>
                    <option value="archived">Archived</option>
                  </select>
                </div>
              </div>

              <label className="field-label" htmlFor="memory-project">Project key (optional)</label>
              <input
                id="memory-project"
                className="memory-input"
                value={draft.project_key ?? ""}
                onChange={(event) => setDraft({ ...draft, project_key: event.target.value })}
                placeholder="e.g. EcoSentinel, ChangeFlow, NEXUS"
                maxLength={100}
              />

              <div className="confidence-row">
                <label className="field-label" htmlFor="memory-confidence">
                  Confidence <strong>{Math.round(draft.confidence * 100)}%</strong>
                </label>
                <input
                  id="memory-confidence"
                  type="range"
                  min="0"
                  max="1"
                  step="0.05"
                  value={draft.confidence}
                  onChange={(event) => setDraft({ ...draft, confidence: Number(event.target.value) })}
                />
              </div>

              <div className="memory-form-actions">
                <button className="primary-action" type="submit" disabled={saving}>
                  {saving ? "Saving..." : selectedId ? "Save changes" : "Create memory"}
                </button>
                {selectedId && (
                  <button className="secondary-action" type="button" onClick={beginNewMemory}>
                    Cancel edit
                  </button>
                )}
              </div>
            </form>
          </section>
        </div>

        <p className="memory-footnote">
          Only confirmed memories are supplied as relevant chat context. Semantic retrieval uses OpenAI embeddings only when MEMORY_EMBEDDINGS_ENABLED=true and OPENAI_API_KEY is configured. Use “Index existing” to process older records in batches; keyword matching remains the fallback.
        </p>
      </section>
    </main>
  );
}
