"use client";

import { useEffect, useState } from "react";
import { api, AnalyticsSummary } from "@/lib/api";

function trendMark(trend: string) {
  if (trend === "improving") return { symbol: "↑", color: "text-moss" };
  if (trend === "declining") return { symbol: "↓", color: "text-brick" };
  return { symbol: "→", color: "text-inkfaint" };
}

export default function AnalyticsPage() {
  const [data, setData] = useState<AnalyticsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.getAnalytics().then(setData).catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <p className="stamp text-moss mb-4">the ledger</p>
      <h1 className="font-display text-4xl italic mb-8">Your progress</h1>

      {error && <p className="text-brick text-sm">{error}</p>}
      {!data && !error && <p className="text-inkfaint">Tallying scores…</p>}

      {data && (
        <div className="space-y-12">
          <div className="grid sm:grid-cols-3 gap-6">
            <div className="index-card p-6">
              <p className="text-xs font-mono text-inkfaint mb-2">overall mastery</p>
              <p className="font-display text-4xl">{(data.overall_mastery * 100).toFixed(0)}%</p>
            </div>
            <div className="index-card p-6">
              <p className="text-xs font-mono text-inkfaint mb-2">sessions completed</p>
              <p className="font-display text-4xl">{data.sessions_completed}</p>
            </div>
            <div className="index-card p-6">
              <p className="text-xs font-mono text-inkfaint mb-2">completion rate</p>
              <p className="font-display text-4xl">{(data.completion_rate * 100).toFixed(0)}%</p>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-10">
            <div>
              <h2 className="font-display text-xl italic mb-4">Weakest topics</h2>
              <div className="space-y-2">
                {data.weak_topics.map((t) => {
                  const trend = trendMark(t.trend);
                  return (
                    <div key={t.topic_id} className="flex justify-between border-b border-rule py-2 text-sm">
                      <span>{t.name}</span>
                      <span className="font-mono">
                        {(t.mastery_score * 100).toFixed(0)}%{" "}
                        <span className={trend.color}>{trend.symbol}</span>
                      </span>
                    </div>
                  );
                })}
                {data.weak_topics.length === 0 && (
                  <p className="text-inkfaint text-sm">No topic data yet.</p>
                )}
              </div>
            </div>

            <div>
              <h2 className="font-display text-xl italic mb-4">Strongest topics</h2>
              <div className="space-y-2">
                {data.strong_topics.map((t) => {
                  const trend = trendMark(t.trend);
                  return (
                    <div key={t.topic_id} className="flex justify-between border-b border-rule py-2 text-sm">
                      <span>{t.name}</span>
                      <span className="font-mono">
                        {(t.mastery_score * 100).toFixed(0)}%{" "}
                        <span className={trend.color}>{trend.symbol}</span>
                      </span>
                    </div>
                  );
                })}
                {data.strong_topics.length === 0 && (
                  <p className="text-inkfaint text-sm">No topic data yet.</p>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
