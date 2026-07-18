"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Bot, FileSearch, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";

export default function LandingPage() {
  return (
    <div className="min-h-screen overflow-hidden bg-[radial-gradient(ellipse_at_top_right,var(--hero-spot),transparent_40%),radial-gradient(ellipse_at_bottom_left,var(--secondary),var(--hero-base))] text-zinc-900 dark:text-zinc-50">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-6">
        <div className="font-[family-name:var(--font-display)] text-lg tracking-tight text-zinc-900 dark:text-zinc-50">
          SupportPilot AI
        </div>
        <div className="flex items-center gap-2">
          <ThemeToggle compact />
          <Button asChild variant="default">
            <Link href="/signup" className="!text-accent-foreground">
              Sign up
            </Link>
          </Button>
        </div>
      </header>

      <main className="relative mx-auto grid max-w-6xl gap-10 px-6 pb-24 pt-10 md:grid-cols-[1.1fr_0.9fr] md:items-center md:pt-16">
        <div>
          <motion.h1
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="font-[family-name:var(--font-display)] text-5xl leading-[1.05] tracking-tight text-zinc-900 dark:text-zinc-50 md:text-6xl"
          >
            SupportPilot AI
          </motion.h1>
          <motion.p
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15, duration: 0.55 }}
            className="mt-5 max-w-xl text-lg text-zinc-600 dark:text-zinc-400"
          >
            An enterprise AI support copilot that reads logs, understands screenshots, searches your docs, and ships RCAs and tickets — so your team resolves issues faster.
          </motion.p>
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.28, duration: 0.5 }}
            className="mt-8 flex flex-wrap gap-3"
          >
            <Button asChild size="lg">
              <Link href="/signup" className="!text-accent-foreground">
                Get started <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
            <Link
              href="/login"
              className="inline-flex h-12 items-center justify-center rounded-2xl border border-zinc-400 bg-transparent px-6 text-base font-medium text-zinc-900 transition-colors hover:bg-zinc-200/70 dark:border-zinc-500 dark:text-zinc-100 dark:hover:bg-zinc-800/80"
            >
              Sign in
            </Link>
          </motion.div>
        </div>

        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.2, duration: 0.7 }}
          className="relative min-h-[360px] overflow-hidden rounded-[28px] border border-border bg-card p-6 shadow-xl"
        >
          <div className="absolute inset-0 bg-[linear-gradient(120deg,transparent_40%,var(--hero-spot)_50%,transparent_60%)]" />
          <div className="relative space-y-4">
            <div className="text-xs uppercase tracking-[0.18em] text-zinc-500 dark:text-zinc-400">Live investigation</div>
            <div className="rounded-2xl border border-border bg-secondary/60 p-4">
              <div className="mb-2 flex items-center gap-2 text-sm font-medium text-emerald-700 dark:text-emerald-300">
                <Bot className="h-4 w-4" /> Supervisor routed 7 agents
              </div>
              <p className="text-sm text-zinc-600 dark:text-zinc-400">
                TimeoutException in checkout-api · docs coverage partial · confidence 78%
              </p>
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl border border-border bg-background/70 p-4">
                <FileSearch className="mb-2 h-4 w-4 text-zinc-500 dark:text-zinc-400" />
                <div className="text-sm font-medium text-zinc-900 dark:text-zinc-50">Log + Vision</div>
                <div className="text-xs text-zinc-500 dark:text-zinc-400">Stack traces & UI errors</div>
              </div>
              <div className="rounded-2xl border border-border bg-background/70 p-4">
                <Shield className="mb-2 h-4 w-4 text-zinc-500 dark:text-zinc-400" />
                <div className="text-sm font-medium text-zinc-900 dark:text-zinc-50">Grounded RAG</div>
                <div className="text-xs text-zinc-500 dark:text-zinc-400">Citations or follow-ups</div>
              </div>
            </div>
          </div>
        </motion.div>
      </main>

      <section id="capabilities" className="mx-auto max-w-6xl px-6 pb-24">
        <h2 className="font-[family-name:var(--font-display)] text-2xl text-zinc-900 dark:text-zinc-50">
          Built for real support desks
        </h2>
        <p className="mt-2 max-w-2xl text-zinc-600 dark:text-zinc-400">
          Multi-agent orchestration with Intent, Planner, Documentation, Log, Vision, Reasoning, RCA, Ticket, and Response agents.
        </p>
        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {[
            ["Conversational diagnosis", "Multi-turn memory with clarifying questions when evidence is thin."],
            ["Artifact generation", "Jira/GitHub/Linear/ServiceNow tickets plus RCA PDF export."],
            ["Knowledge grounded", "ChromaDB semantic search over PDF, DOCX, Markdown, and HTML."],
          ].map(([title, body]) => (
            <div key={title} className="rounded-2xl border border-border bg-card p-5">
              <div className="font-medium text-zinc-900 dark:text-zinc-50">{title}</div>
              <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">{body}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
