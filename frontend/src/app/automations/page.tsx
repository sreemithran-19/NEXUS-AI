"use client";

import { useEffect, useState } from "react";
import {
  AutomationExecution,
  AutomationWorkflow,
  listAutomationExecutions,
  listAutomations,
  triggerAutomation,
} from "@/lib/api";

function formatDate(value: string): string {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));
}

export default function AutomationsPage() {
  const [workflows, setWorkflows] = useState<AutomationWorkflow[]>([]);
  const [executions, setExecutions] = useState<AutomationExecution[]>([]);
  const [selectedKey, setSelectedKey] = useState("");
  const [payloadText, setPayloadText] = useState("{\\n  \\"source\\": \\"NEXUS AI\\"\\n}");
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refresh() {
    const [registered, history] = await Promise.all([
      listAutomations(),
      listAutomationExecutions(),
    ]);
    setWorkflows(registered);
    setExecutions(history);
    if (!selectedKey && registered.length > 0) {
      setSelectedKey(registered[0].key);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [registered, history] = await Promise.all([
          listAutomations(),
          listAutomationExecutions(),
        ]);
        if (cancelled) return;
        setWorkflows(registered);
        setExecutions(history);
        if (registered.length > 0) setSelectedKey(registered[0].key);
      } catch (reason) {
        if (!cancelled) {
          setError(reason instanceof Error ? reason.message : "Could not load automations.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => { cancelled = true; };
  }, []);

  async function runSelected() {
    setError("");
    setNotice("");
    let payload: Record<string, unknown>;
    try {
      const parsed: unknown = JSON.parse(payloadText);
      if (parsed === null || Array.isArray(parsed) || typeof parsed !== "object") {
        throw new Error("Payload must be a JSON object.");
      }
      payload = parsed as Record<string, unknown>;
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Invalid JSON payload.");
      return;
    }

    if (!selectedKey) {
      setError("Select a registered workflow first.");
      return;
    }

    setRunning(true);
    try {
      const result = await triggerAutomation(selectedKey, payload);
      await refresh();
      if (result.status === "triggered") {
        setNotice(
          result.external_execution_id
            ? `Webhook accepted. n8n execution reference: ${result.external_execution_id}`
            : "Webhook accepted by n8n. Check the n8n Executions view for downstream progress."
        );
      } else {
        setError(result.error_message || "The n8n webhook trigger failed.");
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not trigger workflow.");
      try { await refresh(); } catch { /* keep the trigger error visible */ }
    } finally {
      setRunning(false);
    }
  }

  return (
    <main className="management-page">
      <header className="management-topbar">
        <a className="management-brand" href="/">NEXUS<span>AI</span></a>
        <nav className="management-nav" aria-label="Workspace navigation">
          <a href="/">Chat</a>
          <a href="/automations" aria-current="page">Automations</a>
          <a href="/memory">Memory</a>
        </nav>
      </header>

      <section className="management-content">
        <div className="management-heading">
          <div>
            <p className="eyebrow">WORKFLOW CONTROL</p>
            <h1>Automations</h1>
            <p className="management-subtitle">
              Trigger registered n8n workflows from NEXUS and review the trigger history.
            </p>
          </div>
          <span className="management-tag">n8n integration</span>
        </div>

        {error && <div className="error-banner" role="alert">{error}</div>}
        {notice && <div className="success-banner" role="status">{notice}</div>}

        <div className="management-grid">
          <section className="management-card">
            <div className="card-heading">
              <div>
                <h2>Registered workflows</h2>
                <p>Only server-configured webhook destinations can be triggered.</p>
              </div>
              <span className="count-chip">{workflows.length}</span>
            </div>

            {loading ? (
              <p className="muted-copy">Loading workflow registry...</p>
            ) : workflows.length === 0 ? (
              <div className="empty-config">
                <div className="empty-config-icon">↗</div>
                <h3>No workflows registered</h3>
                <p>
                  Enable n8n and add named production webhook entries in
                  <code> backend/.env </code>. NEXUS never accepts arbitrary webhook URLs from the browser.
                </p>
              </div>
            ) : (
              <div className="workflow-list">
                {workflows.map((workflow) => (
                  <button
                    className={`workflow-choice ${selectedKey === workflow.key ? "selected" : ""}`}
                    key={workflow.key}
                    onClick={() => setSelectedKey(workflow.key)}
                  >
                    <span className="workflow-choice-mark">↗</span>
                    <span className="workflow-choice-copy">
                      <strong>{workflow.name}</strong>
                      <small>{workflow.description || workflow.key}</small>
                    </span>
                    <span className="workflow-choice-radio">{selectedKey === workflow.key ? "●" : "○"}</span>
                  </button>
                ))}
              </div>
            )}
          </section>

          <section className="management-card">
            <div className="card-heading">
              <div>
                <h2>Trigger workflow</h2>
                <p>Sending a trigger can cause actions inside your n8n workflow.</p>
              </div>
            </div>
            <label className="field-label" htmlFor="automation-payload">JSON payload</label>
            <textarea
              id="automation-payload"
              className="payload-editor"
              value={payloadText}
              onChange={(event) => setPayloadText(event.target.value)}
              spellCheck={false}
              rows={9}
            />
            <div className="payload-footer">
              <span>Maximum payload: 64 KB</span>
              <button
                className="primary-action"
                onClick={() => void runSelected()}
                disabled={loading || running || workflows.length === 0 || !selectedKey}
              >
                {running ? "Triggering..." : "Run workflow ↗"}
              </button>
            </div>
            <p className="inline-note">
              “Triggered” means the webhook accepted the request. It does not guarantee every downstream n8n step has finished.
            </p>
          </section>
        </div>

        <section className="management-card history-card">
          <div className="card-heading">
            <div>
              <h2>Recent trigger history</h2>
              <p>Audit records created by NEXUS when a workflow is triggered.</p>
            </div>
            <button className="text-action" onClick={() => void refresh()}>Refresh</button>
          </div>

          {executions.length === 0 ? (
            <p className="muted-copy">No automation triggers recorded yet.</p>
          ) : (
            <div className="execution-list">
              {executions.map((execution) => (
                <article className="execution-row" key={execution.id}>
                  <div className={`execution-status ${execution.status}`}>
                    {execution.status === "triggered" ? "↗" : execution.status === "failed" ? "!" : "…"}
                  </div>
                  <div className="execution-copy">
                    <strong>{execution.workflow_name}</strong>
                    <span>{formatDate(execution.created_at)} · {execution.payload_keys.length} payload fields</span>
                    {execution.external_execution_id && (
                      <small>n8n ref: {execution.external_execution_id}</small>
                    )}
                    {execution.error_message && <small className="error-copy">{execution.error_message}</small>}
                  </div>
                  <span className={`status-label ${execution.status}`}>{execution.status}</span>
                </article>
              ))}
            </div>
          )}
        </section>
      </section>
    </main>
  );
}
