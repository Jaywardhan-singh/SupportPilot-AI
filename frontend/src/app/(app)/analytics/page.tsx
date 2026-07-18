"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTheme } from "next-themes";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const COLORS = ["#059669", "#71717a", "#2563eb", "#d97706", "#e11d48", "#7c3aed"];

export default function AnalyticsPage() {
  const { data } = useQuery({ queryKey: ["analytics"], queryFn: api.analytics });
  const { resolvedTheme } = useTheme();
  const isDark = resolvedTheme === "dark";

  const chart = useMemo(
    () => ({
      grid: isDark ? "#27272a" : "#e4e4e7",
      axis: isDark ? "#a1a1aa" : "#71717a",
      tooltipBg: isDark ? "#09090b" : "#ffffff",
      tooltipBorder: isDark ? "#3f3f46" : "#e4e4e7",
      tooltipColor: isDark ? "#fafafa" : "#18181b",
      line: isDark ? "#34d399" : "#059669",
    }),
    [isDark],
  );

  return (
    <div className="mx-auto max-w-6xl space-y-6 p-8">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-3xl text-zinc-900 dark:text-zinc-50">Analytics</h1>
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          Resolution rate {(data ? Math.round(data.resolution_rate * 100) : 0)}% · Avg response{" "}
          {Math.round(data?.avg_response_ms || 0)} ms
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader><CardTitle>Issue frequency</CardTitle></CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.issue_frequency || []}>
                <CartesianGrid stroke={chart.grid} />
                <XAxis dataKey="date" stroke={chart.axis} tick={{ fontSize: 11 }} />
                <YAxis stroke={chart.axis} tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: chart.tooltipBg,
                    border: `1px solid ${chart.tooltipBorder}`,
                    color: chart.tooltipColor,
                  }}
                />
                <Line type="monotone" dataKey="count" stroke={chart.line} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader><CardTitle>Error distribution</CardTitle></CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={data?.error_distribution || []} dataKey="value" nameKey="name" outerRadius={90}>
                  {(data?.error_distribution || []).map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: chart.tooltipBg,
                    border: `1px solid ${chart.tooltipBorder}`,
                    color: chart.tooltipColor,
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader><CardTitle>Top affected modules</CardTitle></CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.top_modules || []}>
                <CartesianGrid stroke={chart.grid} />
                <XAxis dataKey="name" stroke={chart.axis} tick={{ fontSize: 11 }} />
                <YAxis stroke={chart.axis} tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    background: chart.tooltipBg,
                    border: `1px solid ${chart.tooltipBorder}`,
                    color: chart.tooltipColor,
                  }}
                />
                <Bar dataKey="value" fill={chart.line} radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
