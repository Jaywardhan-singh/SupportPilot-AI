"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function HistoryPage() {
  const { data, isLoading } = useQuery({ queryKey: ["history"], queryFn: api.history });

  return (
    <div className="mx-auto max-w-4xl space-y-6 p-8">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl">Support History</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">Past investigations and conversations</p>
      </div>
      <Card>
        <CardHeader><CardTitle>{isLoading ? "Loading…" : `${data?.length || 0} conversations`}</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {(data || []).map((c) => (
            <Link
              key={c.id}
              href={`/chat/${c.id}`}
              className="block rounded-xl border border-border px-4 py-3 hover:bg-secondary"
            >
              <div className="text-sm text-zinc-900 dark:text-zinc-50">{c.title}</div>
              <div className="mt-1 text-xs text-zinc-600 dark:text-zinc-400">
                {c.status} · updated {new Date(c.updated_at).toLocaleString()}
              </div>
            </Link>
          ))}
          {!data?.length && !isLoading && <p className="text-sm text-zinc-600 dark:text-zinc-400">No history yet.</p>}
        </CardContent>
      </Card>
    </div>
  );
}
