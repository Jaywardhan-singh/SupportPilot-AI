"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  BookOpen,
  History,
  LayoutDashboard,
  LogOut,
  MessageSquarePlus,
  Settings,
  Ticket,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/theme-toggle";
import { api } from "@/lib/api";

const links = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/chat", label: "New Chat", icon: MessageSquarePlus },
  { href: "/knowledge", label: "Knowledge Base", icon: BookOpen },
  { href: "/tickets", label: "Tickets", icon: Ticket },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppSidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuth();

  return (
    <aside className="flex h-full w-64 flex-col border-r border-border bg-sidebar px-3 py-4">
      <Link href="/dashboard" className="mb-8 px-2">
        <div className="text-xs uppercase tracking-[0.2em] text-emerald-700 dark:text-emerald-400">Enterprise Support</div>
        <div className="font-[family-name:var(--font-display)] text-xl text-zinc-900 dark:text-zinc-50">SupportPilot AI</div>
      </Link>
      <nav className="flex flex-1 flex-col gap-1">
        {links.map(({ href, label, icon: Icon }) => {
          const active = pathname === href || pathname.startsWith(href + "/");
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors",
                active
                  ? "bg-secondary text-zinc-900 dark:text-zinc-50"
                  : "text-zinc-600 hover:bg-sidebar-hover hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100",
              )}
            >
              <Icon className="h-4 w-4" />
              {label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-4 space-y-2 border-t border-border pt-4 px-2">
        <ThemeToggle
          className="w-full justify-start"
          onThemeChange={(theme) => {
            api.settings.update({ theme }).catch(() => undefined);
          }}
        />
        <div className="text-xs text-zinc-500 dark:text-zinc-400">{user?.email}</div>
        <Button variant="secondary" className="w-full justify-start" onClick={logout}>
          <LogOut className="h-4 w-4" /> Sign out
        </Button>
      </div>
    </aside>
  );
}
