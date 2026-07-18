"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function KnowledgePage() {
  const qc = useQueryClient();
  const { data, isLoading } = useQuery({ queryKey: ["knowledge"], queryFn: api.knowledge.list });
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Array<{ filename: string; snippet: string; score: number }>>([]);
  const [preview, setPreview] = useState<string>("");

  const upload = useMutation({
    mutationFn: (file: File) => api.knowledge.upload(file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["knowledge"] }),
  });
  const remove = useMutation({
    mutationFn: (id: string) => api.knowledge.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["knowledge"] }),
  });
  const reindex = useMutation({
    mutationFn: () => api.knowledge.reindex(),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["knowledge"] }),
  });

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl">Knowledge Base</h1>
          <p className="text-sm text-zinc-600 dark:text-zinc-400">Upload PDF, DOCX, Markdown, HTML — chunked, embedded, searchable</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => reindex.mutate()} disabled={reindex.isPending}>
            Re-index all
          </Button>
          <label className="inline-flex cursor-pointer items-center justify-center rounded-xl bg-accent px-4 text-sm font-medium text-accent-foreground hover:opacity-90">
            <input
              type="file"
              className="hidden"
              accept=".pdf,.docx,.md,.markdown,.html,.htm,.txt"
              onChange={(e) => e.target.files?.[0] && upload.mutate(e.target.files[0])}
            />
            {upload.isPending ? "Uploading…" : "Upload document"}
          </label>
        </div>
      </div>

      <Card>
        <CardHeader><CardTitle>Semantic search</CardTitle></CardHeader>
        <CardContent className="flex gap-2">
          <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search docs…" />
          <Button
            onClick={async () => {
              const res = await api.knowledge.search(query);
              setHits(res.hits);
            }}
          >
            Search
          </Button>
        </CardContent>
      </Card>

      {!!hits.length && (
        <Card>
          <CardHeader><CardTitle>Results</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            {hits.map((h, i) => (
              <div key={`${h.filename}-${i}`} className="rounded-xl border border-border p-3 text-sm">
                <div className="font-medium text-zinc-900 dark:text-zinc-50">{h.filename} · {h.score}</div>
                <p className="mt-1 text-zinc-600 dark:text-zinc-400">{h.snippet}</p>
              </div>
            ))}
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Documents {isLoading ? "…" : `(${data?.length || 0})`}</CardTitle></CardHeader>
          <CardContent className="space-y-2">
            {(data || []).map((doc) => (
              <div key={doc.id} className="flex items-start justify-between gap-3 rounded-xl border border-border p-3">
                <button className="text-left" onClick={() => setPreview(doc.preview_text || "No preview")}>
                  <div className="text-sm text-zinc-900 dark:text-zinc-50">{doc.original_name}</div>
                  <div className="text-xs text-zinc-600 dark:text-zinc-400">
                    {doc.chunk_count} chunks · {doc.indexed ? "indexed" : "not indexed"} · {(doc.size_bytes / 1024).toFixed(1)} KB
                  </div>
                </button>
                <Button size="sm" variant="danger" onClick={() => remove.mutate(doc.id)}>Delete</Button>
              </div>
            ))}
            {!data?.length && <p className="text-sm text-zinc-600 dark:text-zinc-400">No documents yet.</p>}
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle>Preview</CardTitle></CardHeader>
          <CardContent>
            <pre className="max-h-[420px] overflow-auto whitespace-pre-wrap rounded-xl bg-secondary p-3 text-xs text-zinc-600 dark:text-zinc-400">
              {preview || "Select a document to preview."}
            </pre>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
