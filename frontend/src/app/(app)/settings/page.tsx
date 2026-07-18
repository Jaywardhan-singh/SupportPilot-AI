"use client";

import { useEffect } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useTheme } from "next-themes";
import { api, type Tone } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ThemeToggle } from "@/components/theme-toggle";

export default function SettingsPage() {
  const qc = useQueryClient();
  const { setTheme, theme } = useTheme();
  const { data } = useQuery({ queryKey: ["settings"], queryFn: api.settings.get });

  const update = useMutation({
    mutationFn: api.settings.update,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["settings"] }),
  });

  useEffect(() => {
    if (data?.theme === "light" || data?.theme === "dark") {
      setTheme(data.theme);
    }
  }, [data?.theme, setTheme]);

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-8">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl text-zinc-900 dark:text-zinc-50">Settings</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">Tone defaults, model preference, and appearance</p>
      </div>

      <Card>
        <CardHeader><CardTitle>Preferences</CardTitle></CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="mb-1 block text-xs text-zinc-600 dark:text-zinc-400">Default tone</label>
            <select
              className="surface-select w-full"
              value={data?.default_tone || "professional"}
              onChange={(e) => update.mutate({ default_tone: e.target.value as Tone })}
            >
              {["professional", "friendly", "technical", "executive", "short", "detailed"].map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-zinc-600 dark:text-zinc-400">Model preference</label>
            <select
              className="surface-select w-full"
              value={data?.model_preference || "flash"}
              onChange={(e) => update.mutate({ model_preference: e.target.value })}
            >
              <option value="flash">Gemini Flash</option>
              <option value="pro">Gemini Pro</option>
            </select>
          </div>
          <div>
            <label className="mb-2 block text-xs text-zinc-600 dark:text-zinc-400">Appearance</label>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant={theme === "dark" ? "default" : "secondary"}
                onClick={() => {
                  setTheme("dark");
                  update.mutate({ theme: "dark" });
                }}
              >
                Dark
              </Button>
              <Button
                variant={theme === "light" ? "default" : "secondary"}
                onClick={() => {
                  setTheme("light");
                  update.mutate({ theme: "light" });
                }}
              >
                Light
              </Button>
              <ThemeToggle
                onThemeChange={(next) => update.mutate({ theme: next })}
              />
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Integrations</CardTitle></CardHeader>
        <CardContent className="space-y-2 text-sm">
          <div className="flex justify-between text-zinc-900 dark:text-zinc-50">
            <span>Google Gemini API</span>
            <span className={data?.google_api_configured ? "text-success" : "text-warning"}>
              {data?.google_api_configured ? "Configured" : "Not configured"}
            </span>
          </div>
          <div className="flex justify-between text-zinc-900 dark:text-zinc-50">
            <span>GitHub Issues</span>
            <span className={data?.github_configured ? "text-success" : "text-zinc-600 dark:text-zinc-400"}>
              {data?.github_configured ? "Configured" : "Optional"}
            </span>
          </div>
          <p className="pt-2 text-xs text-zinc-600 dark:text-zinc-400">Secrets stay in server `.env` — never shown in the UI.</p>
        </CardContent>
      </Card>
    </div>
  );
}
