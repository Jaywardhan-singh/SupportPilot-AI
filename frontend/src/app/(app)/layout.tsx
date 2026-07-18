"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { AppSidebar } from "@/components/layout/sidebar";
import { useAuth } from "@/lib/auth";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
  }, [loading, user, router]);

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-zinc-600 dark:text-zinc-400">
        Loading workspace…
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-[radial-gradient(ellipse_at_top,var(--hero-spot),transparent_45%),linear-gradient(180deg,var(--background),var(--panel))] text-zinc-900 dark:text-zinc-50">
      <AppSidebar />
      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  );
}
