"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "next/navigation";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { Copy, Paperclip, Send, ThumbsDown, ThumbsUp } from "lucide-react";
import { api, type ChatResponse, type Tone } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type UiMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  structured?: ChatResponse | null;
};

export function ChatView({ conversationId }: { conversationId?: string }) {
  const [messages, setMessages] = useState<UiMessage[]>([]);
  const [input, setInput] = useState("");
  const [tone, setTone] = useState<Tone>("professional");
  const [busy, setBusy] = useState(false);
  const [cid, setCid] = useState<string | undefined>(conversationId);
  const [attachments, setAttachments] = useState<{ id: string; name: string }[]>([]);
  const [agentStatus, setAgentStatus] = useState<string>("");
  const fileRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!conversationId) return;
    api.historyDetail(conversationId).then((detail) => {
      setCid(detail.id);
      setMessages(
        detail.messages.map((m) => ({
          id: m.id,
          role: m.role as "user" | "assistant",
          content: m.content,
          structured: m.structured as ChatResponse | null,
        })),
      );
    });
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  const lastStructured = useMemo(
    () =>
      [...messages].reverse().find((m) => m.role === "assistant" && m.structured)?.structured ??
      undefined,
    [messages],
  );

  async function onUpload(files: FileList | null) {
    if (!files?.length) return;
    const next: { id: string; name: string }[] = [];
    for (const file of Array.from(files)) {
      const ext = file.name.split(".").pop()?.toLowerCase() || "";
      const category = file.type.startsWith("image/")
        ? "image"
        : ["pdf", "docx", "md", "markdown", "html", "htm"].includes(ext)
          ? "knowledge"
          : "log";
      // Skip Chroma indexing for chat attaches — local keyword search works without Gemini quota
      const res = await api.upload(file, category, false);
      next.push({ id: res.id, name: file.name });
    }
    // Replace prior pending attaches so a new screenshot does not keep old resumes
    setAttachments(next);
  }

  async function send() {
    if (!input.trim() || busy) return;
    const text = input.trim();
    setInput("");
    setBusy(true);
    setAgentStatus("Supervisor starting…");
    const userMsg: UiMessage = { id: crypto.randomUUID(), role: "user", content: text };
    setMessages((m) => [...m, userMsg]);
    const attachmentIds = attachments.map((a) => a.id);
    try {
      const result = await api.chat({
        conversation_id: cid,
        message: text,
        attachment_ids: attachmentIds,
        tone,
        generate_rca: attachmentIds.length === 0,
        generate_ticket: attachmentIds.length === 0,
      });
      setCid(result.conversation_id);
      setAttachments([]);
      setAgentStatus("");
      setMessages((m) => [
        ...m,
        {
          id: result.message_id,
          role: "assistant",
          content: result.markdown || result.customer_reply,
          structured: result,
        },
      ]);
    } catch (err) {
      setAgentStatus("");
      setMessages((m) => [
        ...m,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: err instanceof Error ? err.message : "Request failed",
        },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-0px)] flex-col lg:flex-row">
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="border-b border-border px-6 py-4">
          <h1 className="font-[family-name:var(--font-display)] text-xl text-zinc-900 dark:text-zinc-50">Support investigation</h1>
          <p className="text-xs text-zinc-600 dark:text-zinc-400">Upload logs/screenshots · multi-agent diagnosis · structured fixes</p>
        </div>
        <div
          className="flex-1 space-y-4 overflow-y-auto px-6 py-6"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            onUpload(e.dataTransfer.files);
          }}
        >
          {!messages.length && (
            <div className="rounded-2xl border border-dashed border-border p-8 text-center text-sm text-zinc-600 dark:text-zinc-400">
              Describe an incident, or drop a .log / screenshot here.
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-3xl rounded-2xl px-4 py-3 text-sm ${
                  m.role === "user"
                    ? "bg-[var(--chat-user)] text-[var(--chat-user-fg)]"
                    : "border border-border bg-[var(--chat-bot)] text-zinc-900 dark:text-zinc-50"
                }`}
              >
                {m.role === "assistant" ? (
                  <div className="prose prose-sm max-w-none dark:prose-invert prose-headings:text-zinc-900 prose-p:text-zinc-800 prose-strong:text-zinc-900 prose-code:text-zinc-800 dark:prose-headings:text-zinc-50 dark:prose-p:text-zinc-200 dark:prose-strong:text-zinc-50 dark:prose-code:text-zinc-200">
                    <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>
                      {m.content}
                    </ReactMarkdown>
                  </div>
                ) : (
                  m.content
                )}
                {m.role === "assistant" && (
                  <div className="mt-3 flex gap-2">
                    <Button size="sm" variant="ghost" onClick={() => navigator.clipboard.writeText(m.content)}>
                      <Copy className="h-3.5 w-3.5" />
                    </Button>
                    <Button size="sm" variant="ghost"><ThumbsUp className="h-3.5 w-3.5" /></Button>
                    <Button size="sm" variant="ghost"><ThumbsDown className="h-3.5 w-3.5" /></Button>
                  </div>
                )}
              </div>
            </div>
          ))}
          {busy && (
            <div className="animate-pulse text-sm text-emerald-700 dark:text-emerald-300">{agentStatus || "Agents working…"}</div>
          )}
          <div ref={bottomRef} />
        </div>
        <div className="border-t border-border p-4">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <select
              className="surface-select h-9 text-xs"
              value={tone}
              onChange={(e) => setTone(e.target.value as Tone)}
            >
              {["professional", "friendly", "technical", "executive", "short", "detailed"].map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
            <Button size="sm" variant="secondary" onClick={() => fileRef.current?.click()}>
              <Paperclip className="h-3.5 w-3.5" /> Attach
            </Button>
            <input ref={fileRef} type="file" className="hidden" multiple onChange={(e) => onUpload(e.target.files)} />
            {attachments.length > 0 && (
              <div className="flex flex-wrap items-center gap-2 text-xs text-zinc-600 dark:text-zinc-400">
                <span>{attachments.length} file(s):</span>
                {attachments.map((a) => (
                  <span
                    key={a.id}
                    className="rounded border border-border bg-zinc-100 px-2 py-0.5 text-zinc-800 dark:bg-zinc-800 dark:text-zinc-100"
                  >
                    {a.name}
                  </span>
                ))}
                <button
                  type="button"
                  className="underline"
                  onClick={() => setAttachments([])}
                >
                  Clear
                </button>
              </div>
            )}
          </div>
          <div className="flex gap-2">
            <Textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Describe the customer issue…"
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
            />
            <Button onClick={send} disabled={busy} className="self-end">
              <Send className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <aside className="w-full overflow-y-auto border-t border-border p-4 lg:w-[380px] lg:border-l lg:border-t-0">
        <StructuredPanel data={lastStructured} conversationId={cid} />
      </aside>
    </div>
  );
}

function StructuredPanel({ data, conversationId }: { data?: ChatResponse; conversationId?: string }) {
  if (!data) {
    return <div className="text-sm text-zinc-600 dark:text-zinc-400">Structured diagnosis will appear here.</div>;
  }
  return (
    <div className="space-y-4">
      <Card>
        <CardHeader><CardTitle>Diagnosis</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm text-zinc-900 dark:text-zinc-50">
          <div><span className="text-zinc-600 dark:text-zinc-400">Summary:</span> {data.issue_summary}</div>
          <div><span className="text-zinc-600 dark:text-zinc-400">Root cause:</span> {data.likely_root_cause}</div>
          <div><span className="text-zinc-600 dark:text-zinc-400">Confidence:</span> {Math.round(data.confidence * 100)}%</div>
        </CardContent>
      </Card>
      {!!data.follow_up_questions?.length && (
        <Card>
          <CardHeader><CardTitle>Follow-ups</CardTitle></CardHeader>
          <CardContent className="space-y-1 text-sm text-zinc-900 dark:text-zinc-50">
            {data.follow_up_questions.map((q) => <div key={q}>• {q}</div>)}
          </CardContent>
        </Card>
      )}
      {!!data.agent_trace?.length && (
        <Card>
          <CardHeader><CardTitle>Agent trace</CardTitle></CardHeader>
          <CardContent className="space-y-2 text-xs text-zinc-600 dark:text-zinc-400">
            {data.agent_trace.map((t, i) => (
              <div key={`${t.agent}-${i}`} className="rounded-lg bg-secondary px-2 py-1">
                <span className="text-emerald-700 dark:text-emerald-300">{t.agent}</span> — {t.detail}
              </div>
            ))}
          </CardContent>
        </Card>
      )}
      {data.customer_reply && (
        <Card>
          <CardHeader><CardTitle>Customer reply</CardTitle></CardHeader>
          <CardContent className="whitespace-pre-wrap text-sm text-zinc-900 dark:text-zinc-50">{data.customer_reply}</CardContent>
        </Card>
      )}
      {conversationId && data.rca && (
        <Button
          variant="secondary"
          className="w-full"
          onClick={async () => {
            const token = localStorage.getItem("sp_token");
            const res = await fetch(api.exportRca(conversationId), {
              headers: token ? { Authorization: `Bearer ${token}` } : {},
            });
            if (!res.ok) return;
            const blob = await res.blob();
            const url = URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = `rca_${conversationId}.pdf`;
            a.click();
            URL.revokeObjectURL(url);
          }}
        >
          Export RCA PDF
        </Button>
      )}
    </div>
  );
}

export default function ChatPage() {
  const params = useParams();
  const id = Array.isArray(params?.id) ? params.id[0] : (params?.id as string | undefined);
  return <ChatView conversationId={id} />;
}
