"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function ThemeToggle({
  className,
  compact = false,
  onThemeChange,
}: {
  className?: string;
  compact?: boolean;
  onThemeChange?: (theme: "light" | "dark") => void;
}) {
  const { theme, setTheme, resolvedTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  if (!mounted) {
    return (
      <Button
        variant="outline"
        size={compact ? "icon" : "default"}
        className={cn("text-zinc-900 dark:text-zinc-100", className)}
        aria-label="Toggle theme"
        disabled
      >
        <Sun className="h-4 w-4" />
      </Button>
    );
  }

  const current = (resolvedTheme || theme || "dark") as "light" | "dark";
  const next = current === "dark" ? "light" : "dark";

  return (
    <Button
      type="button"
      variant="outline"
      size={compact ? "icon" : "default"}
      className={cn("text-zinc-900 dark:text-zinc-100", className)}
      aria-label={`Switch to ${next} mode`}
      onClick={() => {
        setTheme(next);
        onThemeChange?.(next);
      }}
    >
      {current === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
      {!compact && <span>{current === "dark" ? "Light mode" : "Dark mode"}</span>}
    </Button>
  );
}
