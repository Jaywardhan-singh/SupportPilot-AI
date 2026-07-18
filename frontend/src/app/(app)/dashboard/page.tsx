"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { motion } from "framer-motion";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function DashboardPage() {
  const { data, isLoading } = useQuery({ queryKey: ["analytics"], queryFn: api.analytics });
  const history = useQuery({ queryKey: ["history"], queryFn: api.history });

  const stats = [
    { label: "Today's tickets", value: data?.todays_tickets ?? 0 },
    { label: "Resolved", value: data?.resolved_tickets ?? 0 },
    { label: "Open issues", value: data?.open_issues ?? 0 },
    { label: "Knowledge docs", value: data?.knowledge_docs ?? 0 },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-8 p-8">
      <div className="flex items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-3xl tracking-tight text-zinc-900 dark:text-zinc-50">Dashboard</h1>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">Support operations overview for SupportPilot AI</p>
        </div>
        <Button asChild>
          <Link href="/chat" className="!text-accent-foreground">
            New investigation
          </Link>
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s, i) => (
          <motion.div key={s.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm font-medium text-zinc-600 dark:text-zinc-400">{s.label}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="font-[family-name:var(--font-display)] text-3xl text-zinc-900 dark:text-zinc-50">{isLoading ? "—" : s.value}</div>
              </CardContent>
            </Card>
          </motion.div>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Most common errors</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {(data?.common_errors || []).map((e) => (
              <div key={e.name} className="flex items-center justify-between text-sm">
                <span className="truncate text-zinc-900 dark:text-zinc-50">{e.name}</span>
                <span className="text-zinc-600 dark:text-zinc-400">{e.value}</span>
              </div>
            ))}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Recent chats</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(history.data || []).slice(0, 6).map((c) => (
              <Link key={c.id} href={`/chat/${c.id}`} className="block rounded-xl px-3 py-2 text-sm hover:bg-secondary">
                <div className="truncate text-zinc-900 dark:text-zinc-50">{c.title}</div>
                <div className="text-xs text-zinc-600 dark:text-zinc-400">{new Date(c.updated_at).toLocaleString()}</div>
              </Link>
            ))}
            {!history.data?.length && <p className="text-sm text-zinc-600 dark:text-zinc-400">No conversations yet.</p>}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
