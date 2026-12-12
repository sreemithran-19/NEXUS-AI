"use client";

import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import {
  Conversation,
  Message,
  createConversation,
  getConversation,
  listConversations,
  sendMessage,
  listProviders,
  listIntelligenceRuns,
  saveMessageAsMemory,
} from "@/lib/api";
import type { IntelligenceRun, ProviderId, ProviderStatus } from "@/lib/api";

function displayTime(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}

export default function HomePage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [providerOptions, setProviderOptions] = useState<ProviderStatus[]>([]);
  const [selectedProvider, setSelectedProvider] = useState<ProviderId>("openai");
  const [savedMessageIds, setSavedMessageIds] = useState<string[]>([]);
  const [latestIntelligenceRun, setLatestIntelligenceRun] = useState<IntelligenceRun | null>(null);

  async function refreshConversations() {
    const items = await listConversations();
    setConversations(items);
  }

  async function openConversation(id: string) {
    setActiveId(id);
    setMessages([]);
    setError("");
    try {
      const [conversation, runs] = await Promise.all([
        getConversation(id),
        listIntelligenceRuns(id),
      ]);
      setMessages(conversation.messages);
      setLatestIntelligenceRun(runs[0] ?? null);
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Could not load conversation."
      );
    }
  }

  useEffect(() => {
    let cancelled = false;

    async function initialize() {
      try {
        const [items, availableProviders] = await Promise.all([
          listConversations(),
          listProviders(),
        ]);
        if (cancelled) return;
        setConversations(items);
        setProviderOptions(availableProviders);
        const preferredProvider =
          availableProviders.find((item) => item.default && item.configured) ??
          availableProviders.find((item) => item.configured) ??
          availableProviders.find((item) => item.default);
        if (preferredProvider) setSelectedProvider(preferredProvider.id);
        if (items.length > 0) {
          setActiveId(items[0].id);
          const [detail, runs] = await Promise.all([
            getConversation(items[0].id),
            listIntelligenceRuns(items[0].id),
          ]);
          if (!cancelled) {
            setMessages(detail.messages);
            setLatestIntelligenceRun(runs[0] ?? null);
          }
        }
      } catch (reason) {
        if (!cancelled) {
          setError(
            reason instanceof Error
              ? reason.message
              : "Could not connect to the NEXUS backend."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void initialize();
    return () => {
      cancelled = true;
    };
  }, []);

  async function startNewConversation() {
    setActiveId(null);
    setMessages([]);
    setLatestIntelligenceRun(null);
    setDraft("");
    setError("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || sending) return;

    setSending(true);
    setError("");
    let conversationId = activeId;

    try {
      if (!conversationId) {
        const title = content.length > 42 ? `${content.slice(0, 39)}...` : content;
        const created = await createConversation(title);
        conversationId = created.id;
        setActiveId(created.id);
      }

      const result = await sendMessage(conversationId, content, selectedProvider);
      setMessages((current) => [
        ...current,
        result.user_message,
        result.assistant_message,
      ]);
      setLatestIntelligenceRun({
        run_id: result.intelligence_run_id,
        request_type: result.intelligence_plan.request_type,
        complexity: result.intelligence_plan.complexity,
        risk_level: result.intelligence_plan.risk_level,
        route: result.intelligence_plan.route,
        status: "completed",
        plan: result.intelligence_plan,
        outcome_summary: "Assistant response generated; no external tools were executed.",
        created_at: new Date().toISOString(),
        finished_at: new Date().toISOString(),
      });
      setDraft("");
      await refreshConversations();
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "The message could not be sent."
      );
      if (conversationId) {
        try {
          const [detail, runs] = await Promise.all([
            getConversation(conversationId),
            listIntelligenceRuns(conversationId),
          ]);
          setMessages(detail.messages);
          setLatestIntelligenceRun(runs[0] ?? null);
          await refreshConversations();
        } catch {
          // Keep the original error visible.
        }
      }
    } finally {
      setSending(false);
    }
  }

  async function saveToMemory(message: Message) {
    setError("");
    try {
      await saveMessageAsMemory(message.id, { category: "general", status: "tentative" });
      setSavedMessageIds((current) =>
        current.includes(message.id) ? current : [...current, message.id]
      );
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not save this message.");
    }
  }

  const activeConversation = conversations.find(
    (conversation) => conversation.id === activeId
  );

  return (
    <main className="workspace">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">N</div>
          <div>
            <div className="brand-name">NEXUS</div>
            <div className="brand-caption">PERSONAL INTELLIGENCE</div>
          </div>
        </div>

        <button className="new-chat-button" onClick={startNewConversation}>
          <span aria-hidden="true">＋</span>
          New conversation
        </button>

        <div className="sidebar-label">RECENT</div>
        <nav className="conversation-list" aria-label="Recent conversations">
          {conversations.map((conversation) => (
            <button
              className={`conversation-item ${activeId === conversation.id ? "active" : ""}`}
              key={conversation.id}
              onClick={() => void openConversation(conversation.id)}
            >
              <span className="conversation-icon" aria-hidden="true">◌</span>
              <span className="conversation-title">{conversation.title}</span>
            </button>
          ))}
          {!loading && conversations.length === 0 && (
            <p className="sidebar-empty">Your conversations will appear here.</p>
          )}
        </nav>

        <div className="sidebar-footer">
          <div className="status-dot" />
          <span>Local workspace</span>
          <span className="version-label">v0.2</span>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="topbar-context">
            <span className="topbar-kicker">WORKSPACE</span>
            <span className="topbar-divider">/</span>
            <span className="topbar-title">
              {activeConversation?.title ?? "New conversation"}
            </span>
          </div>
          <div className="topbar-actions">
            <nav className="management-nav" aria-label="Workspace navigation">
              <a href="/">Chat</a>
              <a href="/automations">Automations</a>
              <a href="/memory">Memory</a>
            </nav>
            <div className="connection-pill">
              <span className="status-dot" />
              Backend API
            </div>
          </div>
        </header>

        <div className="chat-scroll-area">
          {loading ? (
            <div className="empty-state">
              <div className="loader-orbit" />
              <p>Connecting to your workspace...</p>
            </div>
          ) : messages.length === 0 ? (
            <div className="welcome-state">
              <div className="welcome-symbol">N</div>
              <p className="eyebrow">YOUR PERSONAL INTELLIGENCE SPACE</p>
              <h1>Think bigger.<br /><span>Build with clarity.</span></h1>
              <p className="welcome-copy">
                A workspace for your projects, research, learning, and ideas.
                Start with a question or tell NEXUS what you are building.
              </p>
              <div className="suggestion-row">
                <button onClick={() => setDraft("Help me plan my next project milestone.")}>
                  Plan a project
                </button>
                <button onClick={() => setDraft("Explain a technical concept step by step.")}>
                  Learn something
                </button>
                <button onClick={() => setDraft("Help me compare possible approaches to a problem.")}>
                  Think through an idea
                </button>
              </div>
            </div>
          ) : (
            <div className="message-thread">
              {messages.map((message) => (
                <article
                  className={`message-row ${message.role === "user" ? "user-row" : "assistant-row"}`}
                  key={message.id}
                >
                  {message.role !== "user" && (
                    <div className="message-avatar">N</div>
                  )}
                  <div className="message-content">
                    <div className="message-meta">
                      <strong>{message.role === "user" ? "You" : "NEXUS"}</strong>
                      <span>{displayTime(message.created_at)}</span>
                    </div>
                    <div className="message-bubble">{message.content}</div>
                    {message.citations && message.citations.length > 0 && (
                      <div className="citation-list" aria-label="Research sources">
                        <span className="citation-heading">SOURCES</span>
                        {message.citations.map((citation) => (
                          <a
                            key={citation.url}
                            href={citation.url}
                            target="_blank"
                            rel="noreferrer"
                            className="citation-link"
                          >
                            {citation.title || new URL(citation.url).hostname}
                          </a>
                        ))}
                      </div>
                    )}
                    {(message.role === "user" || message.role === "assistant") && (
                      <button
                        className="save-memory-action"
                        onClick={() => void saveToMemory(message)}
                        disabled={savedMessageIds.includes(message.id)}
                      >
                        {savedMessageIds.includes(message.id) ? "Saved to Memory" : "＋ Save to Memory"}
                      </button>
                    )}
                  </div>
                  {message.role === "user" && <div className="user-avatar">Y</div>}
                </article>
              ))}
              {sending && (
                <div className="assistant-thinking">
                  <div className="message-avatar">N</div>
                  <div>
                    <span className="thinking-dots"><i /><i /><i /></span>
                    <span className="thinking-label">NEXUS is thinking</span>
                  </div>
                </div>
              )}
              {latestIntelligenceRun && (
                <section className="intelligence-trace" aria-label="Latest intelligence run">
                  <div className="intelligence-trace-header">
                    <div>
                      <span className="intelligence-trace-kicker">NEXUS INTELLIGENCE TRACE</span>
                      <h2>{latestIntelligenceRun.route === "planned" ? "Planned workflow" : "Direct response"}</h2>
                    </div>
                    <span className={`trace-status trace-status-${latestIntelligenceRun.status}`}>
                      {latestIntelligenceRun.status}
                    </span>
                  </div>
                  <div className="trace-metadata">
                    <span>Complexity: <strong>{latestIntelligenceRun.complexity}</strong></span>
                    <span>Risk signal: <strong>{latestIntelligenceRun.risk_level}</strong></span>
                    <span>Type: <strong>{latestIntelligenceRun.request_type.replace("_", " ")}</strong></span>
                  </div>
                  {latestIntelligenceRun.plan.steps.length > 0 && (
                    <ol className="trace-steps">
                      {latestIntelligenceRun.plan.steps.map((step) => (
                        <li key={step.id}>
                          <strong>{step.title}</strong>
                          <span>{step.purpose}</span>
                        </li>
                      ))}
                    </ol>
                  )}
                  <p className="trace-rationale">{latestIntelligenceRun.plan.rationale}</p>
                  <p className="trace-outcome">
                    {latestIntelligenceRun.outcome_summary ?? "Run outcome is being recorded."}
                  </p>
                  <small>Planning metadata only — no external tools were executed.</small>
                </section>
              )}
            </div>
          )}
        </div>

        {error && <div className="error-banner" role="alert">{error}</div>}

        <div className="composer-wrap">
          <form className="composer" onSubmit={handleSubmit}>
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  event.currentTarget.form?.requestSubmit();
                }
              }}
              placeholder="Message NEXUS..."
              rows={1}
              maxLength={20000}
              aria-label="Message NEXUS"
            />
            <div className="composer-bottom">
              <div className="composer-tools">
                <label className="provider-control">
                  <span>MODEL</span>
                  <select
                    value={selectedProvider}
                    onChange={(event) => setSelectedProvider(event.target.value as ProviderId)}
                    aria-label="Choose AI provider"
                  >
                    {providerOptions.map((provider) => (
                      <option
                        key={provider.id}
                        value={provider.id}
                        disabled={!provider.configured}
                      >
                        {provider.name}{provider.configured ? "" : " · add API key"}
                      </option>
                    ))}
                  </select>
                </label>
                <span className="composer-hint">Enter to send · Shift + Enter for a new line</span>
              </div>
              <button
                className="send-button"
                type="submit"
                disabled={!draft.trim() || sending || !providerOptions.find((item) => item.id === selectedProvider)?.configured}
                aria-label="Send message"
              >
                {sending ? "…" : "↑"}
              </button>
            </div>
          </form>
          {!providerOptions.find((item) => item.id === selectedProvider)?.configured && (
            <p className="provider-warning">
              Add the selected provider&apos;s API key and model settings in backend/.env to enable chat.
            </p>
          )}
          <p className="disclaimer">
            NEXUS can make mistakes. Review important information before acting on it.
          </p>
        </div>
      </section>
    </main>
  );
}
