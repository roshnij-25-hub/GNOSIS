"use client";

import { Suspense, useEffect, useState, useCallback } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { api, Topic, StudySession } from "@/lib/api";

function priorityBand(score: number): { label: string; color: string } {
  if (score >= 0.66) return { label: "Study immediately", color: "text-brick border-brick" };
  if (score >= 0.4) return { label: "Study next", color: "text-amber border-amber" };
  return { label: "Revise later", color: "text-moss border-moss" };
}

export default function PlanPage() {
  return (
    <Suspense fallback={<p className="text-inkfaint">Sorting the deck…</p>}>
      <PlanPageContent />
    </Suspense>
  );
}

function PlanPageContent() {
  const params = useSearchParams();
  const router = useRouter();
  const subjectId = Number(params.get("subject"));

  const [topics, setTopics] = useState<Topic[]>([]);
  const [sessions, setSessions] = useState<StudySession[]>([]);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!subjectId) return;
    setLoading(true);
    try {
      const [t, s] = await Promise.all([api.getTopics(subjectId), api.getSchedule(subjectId)]);
      setTopics(t.filter((x) => x.level === "topic" || x.level === "subtopic"));
      setSessions(s);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [subjectId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function handleRegenerateSchedule() {
    setRegenerating(true);
    setError(null);
    try {
      await api.generateSchedule(subjectId);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRegenerating(false);
    }
  }

  async function handleSessionAction(id: number, action: "complete" | "skip") {
    try {
      if (action === "complete") await api.completeSession(id);
      else await api.skipSession(id);
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  }

  async function handleTogglePrepared(topic: Topic, checked: boolean) {
    try {
      await api.markPrepared(topic.id, checked);
      if (checked) {
        // Marking a topic "prepared" is the trigger for verification -
        // head straight to the question/answer flow for this topic.
        router.push(`/study/${topic.id}`);
        return;
      }
      await refresh();
    } catch (e: any) {
      setError(e.message);
    }
  }

  if (!subjectId) {
    return <p className="text-inkfaint">Pick a subject from the home page first.</p>;
  }

  const ranked = [...topics].sort((a, b) => b.priority_score - a.priority_score);

  const sessionsByDate = sessions.reduce<Record<string, StudySession[]>>((acc, s) => {
    const key = s.planned_date ? new Date(s.planned_date).toDateString() : "Unscheduled";
    acc[key] = acc[key] || [];
    acc[key].push(s);
    return acc;
  }, {});

  return (
    <div>
      <p className="stamp text-amber mb-4">priority queue</p>
      <h1 className="font-display text-4xl italic mb-3">Study plan</h1>
      {error && <p className="text-brick text-sm mb-4">{error}</p>}

      {loading ? (
        <p className="text-inkfaint">Sorting the deck…</p>
      ) : (
        <>
          <section className="mb-14">
            <div className="flex items-center justify-between mb-5">
              <h2 className="font-display text-xl italic">Ranked by priority</h2>
              <button
                onClick={handleRegenerateSchedule}
                disabled={regenerating}
                className="text-xs underline underline-offset-2 hover:text-brick disabled:opacity-50"
              >
                {regenerating ? "Rebuilding…" : "Regenerate schedule"}
              </button>
            </div>

            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
              {ranked.map((t) => {
                const band = priorityBand(t.priority_score);
                return (
                  <div key={t.id} className={`index-card p-5 border-l-4 ${band.color}`}>
                    <div className="flex items-start justify-between mb-3">
                      <p className={`stamp text-[10px] ${band.color}`}>{band.label}</p>
                      <label className="flex items-center gap-1.5 text-[11px] font-mono text-inkfaint cursor-pointer">
                        <input
                          type="checkbox"
                          checked={t.marked_prepared}
                          onChange={(e) => handleTogglePrepared(t, e.target.checked)}
                          className="accent-moss"
                        />
                        prepared
                      </label>
                    </div>
                    <p className="font-display text-lg mb-2 leading-snug">{t.name}</p>
                    <div className="flex justify-between text-xs font-mono text-inkfaint mb-4">
                      <span>mastery {(t.mastery_score * 100).toFixed(0)}%</span>
                      <span>difficulty {t.difficulty.toFixed(1)}/5</span>
                    </div>
                    <Link
                      href={`/study/${t.id}`}
                      className="text-xs underline underline-offset-2 hover:text-brick"
                    >
                      Verify with a question →
                    </Link>
                  </div>
                );
              })}
            </div>
          </section>

          <section>
            <h2 className="font-display text-xl italic mb-5">Schedule</h2>
            {Object.keys(sessionsByDate).length === 0 && (
              <p className="text-inkfaint text-sm">No schedule yet.</p>
            )}
            <div className="space-y-8">
              {Object.entries(sessionsByDate).map(([date, group]) => (
                <div key={date}>
                  <p className="font-mono text-xs text-inkfaint mb-2 uppercase tracking-wide">{date}</p>
                  <div className="space-y-2">
                    {group.map((s) => {
                      const topic = topics.find((t) => t.id === s.topic_id);
                      return (
                        <div
                          key={s.id}
                          className="flex items-center justify-between border-b border-rule py-2"
                        >
                          <div>
                            <span className="font-medium">{topic?.name || `Topic #${s.topic_id}`}</span>
                            <span className="text-xs font-mono text-inkfaint ml-3">
                              {s.planned_minutes} min
                            </span>
                          </div>
                          {s.status === "planned" ? (
                            <div className="flex gap-2 text-xs">
                              <button
                                onClick={() => handleSessionAction(s.id, "complete")}
                                className="px-2 py-1 border border-moss text-moss hover:bg-moss hover:text-paper transition-colors"
                              >
                                Mark done
                              </button>
                              <button
                                onClick={() => handleSessionAction(s.id, "skip")}
                                className="px-2 py-1 border border-inkfaint text-inkfaint hover:bg-inkfaint hover:text-paper transition-colors"
                              >
                                Skip
                              </button>
                            </div>
                          ) : (
                            <span
                              className={`text-xs font-mono uppercase ${
                                s.status === "completed" ? "text-moss" : "text-inkfaint"
                              }`}
                            >
                              {s.status}
                            </span>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  );
}
