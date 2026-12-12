export type ProviderId = "openai" | "claude" | "perplexity";

export type ProviderStatus = {
  id: ProviderId;
  name: string;
  configured: boolean;
  default: boolean;
};

export type Citation = {
  url: string;
  title?: string | null;
  snippet?: string | null;
  date?: string | null;
};

export type Conversation = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type Message = {
  id: string;
  conversation_id: string;
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  citations?: Citation[];
  created_at: string;
};

export type ConversationDetail = Conversation & {
  messages: Message[];
};

export type IntelligencePlan = {
  request_type: "direct" | "multi_step";
  complexity: "low" | "medium" | "high";
  risk_level: "low" | "elevated" | "high";
  route: "direct" | "planned";
  rationale: string;
  steps: Array<{
    id: string;
    title: string;
    purpose: string;
    depends_on: string[];
  }>;
  acceptance_criteria: string[];
  limits: Record<string, number>;
};

export type IntelligenceRun = {
  run_id: string;
  request_type: string;
  complexity: string;
  risk_level: string;
  route: string;
  status: "running" | "completed" | "failed";
  plan: IntelligencePlan;
  outcome_summary: string | null;
  created_at: string;
  finished_at: string | null;
};

export type SendMessageResult = {
  conversation_id: string;
  user_message: Message;
  assistant_message: Message;
  provider: ProviderId;
  model: string;
  input_tokens: number | null;
  output_tokens: number | null;
  citations: Citation[];
  intelligence_plan: IntelligencePlan;
  intelligence_run_id: string;
};

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api"
).replace(/\/$/, "");

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;

  try {
    const headers = new Headers(init.headers);
    if (!headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      cache: "no-store",
      headers,
    });
  } catch {
    throw new Error(
      "Cannot reach the NEXUS backend. Start the API at http://localhost:8000."
    );
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail =
      body && typeof body.detail === "string"
        ? body.detail
        : `Request failed (${response.status}).`;
    throw new Error(detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export function listProviders(): Promise<ProviderStatus[]> {
  return request<ProviderStatus[]>("/providers");
}

export function listConversations(): Promise<Conversation[]> {
  return request<Conversation[]>("/conversations");
}

export function createConversation(title: string): Promise<Conversation> {
  return request<Conversation>("/conversations", {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export function getConversation(id: string): Promise<ConversationDetail> {
  return request<ConversationDetail>(`/conversations/${id}`);
}

export function sendMessage(
  id: string,
  content: string,
  provider: ProviderId
): Promise<SendMessageResult> {
  return request<SendMessageResult>(`/conversations/${id}/messages`, {
    method: "POST",
    body: JSON.stringify({ content, provider }),
  });
}

export function listIntelligenceRuns(id: string): Promise<IntelligenceRun[]> {
  return request<IntelligenceRun[]>(`/conversations/${id}/intelligence-runs`);
}


export type AutomationWorkflow = {
  key: string;
  name: string;
  description: string;
};

export type AutomationExecution = {
  id: string;
  workflow_key: string;
  workflow_name: string;
  status: "triggering" | "triggered" | "failed";
  payload_keys: string[];
  external_execution_id: string | null;
  http_status: number | null;
  error_message: string | null;
  created_at: string;
  finished_at: string | null;
};

export function listAutomations(): Promise<AutomationWorkflow[]> {
  return request<AutomationWorkflow[]>("/automations");
}

export function listAutomationExecutions(): Promise<AutomationExecution[]> {
  return request<AutomationExecution[]>("/automations/executions");
}

export function triggerAutomation(
  workflowKey: string,
  payload: Record<string, unknown>
): Promise<AutomationExecution> {
  return request<AutomationExecution>(
    `/automations/${encodeURIComponent(workflowKey)}/trigger`,
    {
      method: "POST",
      body: JSON.stringify({ confirm: true, payload }),
    }
  );
}


export type MemoryCategory =
  | "profile"
  | "preference"
  | "project_fact"
  | "decision"
  | "learning_note"
  | "workflow"
  | "general";

export type MemoryStatus = "confirmed" | "tentative" | "archived";

export type MemoryRecord = {
  id: string;
  title: string;
  content: string;
  category: MemoryCategory;
  status: MemoryStatus;
  confidence: number;
  project_key: string | null;
  source_type: "manual" | "conversation";
  source_label: string | null;
  source_conversation_id: string | null;
  source_message_id: string | null;
  created_at: string;
  updated_at: string;
};

export type MemoryDraft = {
  title: string;
  content: string;
  category: MemoryCategory;
  status: MemoryStatus;
  confidence: number;
  project_key: string | null;
};

export type MemoryReindexResult = {
  attempted: number;
  embedded: number;
  remaining: number;
};

export function listMemories(filters: {
  q?: string;
  category?: string;
  status?: string;
  project_key?: string;
} = {}): Promise<MemoryRecord[]> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value) params.set(key, value);
  }
  const query = params.toString();
  return request<MemoryRecord[]>(`/memories${query ? `?${query}` : ""}`);
}

export function reindexMissingMemories(limit = 25): Promise<MemoryReindexResult> {
  return request<MemoryReindexResult>(`/memories/reindex?limit=${limit}`, {
    method: "POST",
  });
}

export function createMemory(payload: MemoryDraft): Promise<MemoryRecord> {
  return request<MemoryRecord>("/memories", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMemory(
  id: string,
  payload: Partial<MemoryDraft>
): Promise<MemoryRecord> {
  return request<MemoryRecord>(`/memories/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function deleteMemory(id: string): Promise<void> {
  await request<null>(`/memories/${id}`, { method: "DELETE" });
}

export function saveMessageAsMemory(
  messageId: string,
  payload: {
    category?: MemoryCategory;
    status?: MemoryStatus;
    project_key?: string | null;
  } = {}
): Promise<MemoryRecord> {
  return request<MemoryRecord>(`/memories/from-message/${messageId}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
