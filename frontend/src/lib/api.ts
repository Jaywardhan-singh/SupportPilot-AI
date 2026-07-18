const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Tone =
  | "professional"
  | "friendly"
  | "technical"
  | "executive"
  | "short"
  | "detailed";

export interface User {
  id: string;
  email: string;
  full_name: string;
}

export interface ChatResponse {
  conversation_id: string;
  message_id: string;
  issue_summary: string;
  detected_errors: string[];
  likely_root_cause: string;
  confidence: number;
  suggested_fixes: Array<{
    title: string;
    description: string;
    confidence: number;
    commands: string[];
    code_snippet?: string | null;
  }>;
  commands: string[];
  documentation_sources: Array<{
    doc_id?: string | null;
    filename: string;
    snippet: string;
    score?: number | null;
  }>;
  next_steps: string[];
  follow_up_questions: string[];
  rca?: Record<string, unknown> | null;
  ticket?: Record<string, unknown> | null;
  customer_reply: string;
  agent_trace: Array<{ agent: string; detail: string }>;
  markdown: string;
}

function authHeaders(): HeadersInit {
  if (typeof window === "undefined") return {};
  const token = localStorage.getItem("sp_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: HeadersInit = {
    ...(init.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...authHeaders(),
    ...(init.headers || {}),
  };
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { ...init, headers });
  } catch {
    throw new Error(
      "Cannot reach the SupportPilot API. Make sure the backend is running on http://localhost:8000.",
    );
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    let message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((d: { msg?: string }) => d.msg).filter(Boolean).join(", ") || "Request failed"
          : "Request failed";
    if (message.includes("429") || message.toLowerCase().includes("quota")) {
      message =
        "Gemini API quota exceeded. The app will use offline document search / heuristics — retry in a minute, or check your Google AI billing/quota.";
    }
    throw new Error(message);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  login: (email: string, password: string) =>
    request<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  signup: (full_name: string, email: string, password: string) =>
    request<{ access_token: string; user: User }>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    }),
  me: () => request<User>("/api/auth/me"),
  chat: (body: {
    conversation_id?: string | null;
    message: string;
    attachment_ids?: string[];
    tone?: Tone;
    generate_ticket?: boolean;
    generate_rca?: boolean;
  }) =>
    request<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  history: () => request<Array<{ id: string; title: string; status: string; created_at: string; updated_at: string }>>("/api/history"),
  historyDetail: (id: string) =>
    request<{
      id: string;
      title: string;
      messages: Array<{ id: string; role: string; content: string; structured?: ChatResponse | null; created_at: string }>;
    }>(`/api/history/${id}`),
  upload: async (file: File, category?: string, index = false) => {
    const form = new FormData();
    form.append("file", file);
    if (category) form.append("category", category);
    form.append("index", String(index));
    return request<{
      id: string;
      filename: string;
      category: string;
      size_bytes: number;
      indexed: boolean;
      preview_text: string;
    }>("/api/upload", { method: "POST", body: form });
  },
  knowledge: {
    list: () =>
      request<
        Array<{
          id: string;
          filename: string;
          original_name: string;
          mime_type: string;
          size_bytes: number;
          category: string;
          chunk_count: number;
          indexed: boolean;
          preview_text: string;
          created_at: string;
        }>
      >("/api/knowledge"),
    upload: async (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return request("/api/knowledge", { method: "POST", body: form });
    },
    remove: (id: string) => request(`/api/knowledge/${id}`, { method: "DELETE" }),
    reindex: () => request<{ reindexed: number }>("/api/knowledge/reindex", { method: "POST" }),
    search: (query: string) =>
      request<{ query: string; hits: Array<{ filename: string; snippet: string; score: number }> }>(
        "/api/knowledge/search",
        { method: "POST", body: JSON.stringify({ query, top_k: 8 }) },
      ),
  },
  tickets: {
    list: () =>
      request<
        Array<{
          id: string;
          title: string;
          priority: string;
          severity: string;
          status: string;
          labels: string[];
          payload: Record<string, unknown>;
          target: string;
          external_url?: string | null;
          created_at: string;
        }>
      >("/api/tickets"),
    create: (body: Record<string, unknown>) =>
      request("/api/tickets", { method: "POST", body: JSON.stringify(body) }),
  },
  analytics: () =>
    request<{
      todays_tickets: number;
      resolved_tickets: number;
      open_issues: number;
      knowledge_docs: number;
      recent_chats: number;
      resolution_rate: number;
      avg_response_ms: number;
      issue_frequency: Array<{ date: string; count: number }>;
      error_distribution: Array<{ name: string; value: number }>;
      top_modules: Array<{ name: string; value: number }>;
      common_errors: Array<{ name: string; value: number }>;
    }>("/api/analytics"),
  settings: {
    get: () =>
      request<{
        default_tone: Tone;
        model_preference: string;
        theme: string;
        google_api_configured: boolean;
        github_configured: boolean;
      }>("/api/settings"),
    update: (body: Partial<{ default_tone: Tone; model_preference: string; theme: string }>) =>
      request("/api/settings", { method: "PATCH", body: JSON.stringify(body) }),
  },
  exportRca: (conversationId: string) =>
    `${API_URL}/api/rca/${conversationId}/export`,
};

export { API_URL };
