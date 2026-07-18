"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function TicketsPage() {
  const qc = useQueryClient();
  const { data } = useQuery({ queryKey: ["tickets"], queryFn: api.tickets.list });
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("Medium");
  const [target, setTarget] = useState<"jira" | "github" | "linear" | "servicenow">("jira");
  const [selected, setSelected] = useState<Record<string, unknown> | null>(null);

  const create = useMutation({
    mutationFn: () =>
      api.tickets.create({
        title,
        description,
        priority,
        severity: priority === "Critical" ? "Sev-1" : "Sev-3",
        labels: ["support", "supportpilot"],
        target,
        push_github: target === "github",
      }),
    onSuccess: (ticket) => {
      qc.invalidateQueries({ queryKey: ["tickets"] });
      setSelected((ticket as { payload: Record<string, unknown> }).payload);
    },
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-8">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl">Ticket Generator</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">Produce Jira, GitHub, Linear, and ServiceNow payloads</p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Create ticket</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <Input placeholder="Title" value={title} onChange={(e) => setTitle(e.target.value)} />
            <Textarea placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} />
            <div className="flex gap-2">
              <select className="surface-select flex-1" value={priority} onChange={(e) => setPriority(e.target.value)}>
                {["Low", "Medium", "High", "Critical"].map((p) => <option key={p}>{p}</option>)}
              </select>
              <select className="surface-select flex-1" value={target} onChange={(e) => setTarget(e.target.value as typeof target)}>
                {["jira", "github", "linear", "servicenow"].map((t) => <option key={t}>{t}</option>)}
              </select>
            </div>
            <Button className="w-full" onClick={() => create.mutate()} disabled={create.isPending || !title}>
              Generate
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Generated payload</CardTitle></CardHeader>
          <CardContent>
            <pre className="max-h-[360px] overflow-auto rounded-xl bg-secondary p-3 text-xs text-zinc-600 dark:text-zinc-400">
              {selected ? JSON.stringify(selected, null, 2) : "Generate a ticket to preview multi-format fields."}
            </pre>
            {selected && (
              <Button className="mt-3" variant="secondary" onClick={() => navigator.clipboard.writeText(JSON.stringify(selected, null, 2))}>
                Copy JSON
              </Button>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader><CardTitle>Recent tickets</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {(data || []).map((t) => (
            <button
              key={t.id}
              className="flex w-full items-center justify-between rounded-xl border border-border px-3 py-2 text-left text-sm hover:bg-secondary"
              onClick={() => setSelected(t.payload)}
            >
              <span className="truncate text-zinc-900 dark:text-zinc-50">{t.title}</span>
              <span className="text-xs text-zinc-600 dark:text-zinc-400">{t.priority} · {t.target}</span>
            </button>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
