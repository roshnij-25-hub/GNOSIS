"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, Subject } from "@/lib/api";

export default function HomePage() {
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .listSubjects()
      .then(setSubjects)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="mb-10">
        <p className="stamp text-brick mb-4">field notes</p>
        <h1 className="font-display text-4xl italic mb-3">Your subjects</h1>
        <p className="text-inkfaint max-w-xl">
          Gnosis turns each syllabus into a ranked study path, then verifies what you actually
          learned - not just what you sat and read.
        </p>
      </div>

      {loading && <p className="text-inkfaint">Reading the ledger…</p>}
      {error && (
        <p className="text-brick">
          Couldn&apos;t reach the backend ({error}). Is <code className="font-mono">uvicorn</code> running on
          port 8000?
        </p>
      )}

      {!loading && !error && subjects.length === 0 && (
        <div className="index-card p-8 max-w-md">
          <p className="font-display italic text-xl mb-3">No subjects yet</p>
          <p className="text-inkfaint mb-5 text-sm">
            An empty desk. Upload a syllabus to start building your first study path.
          </p>
          <Link
            href="/upload"
            className="inline-block bg-ink text-paper px-4 py-2 text-sm hover:bg-brick transition-colors"
          >
            Upload a syllabus
          </Link>
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-6 mt-4">
        {subjects.map((s) => (
          <Link
            key={s.id}
            href={`/plan?subject=${s.id}`}
            className="index-card p-6 block hover:-translate-y-0.5 transition-transform"
          >
            <p className="font-display text-xl mb-1">{s.name}</p>
            <p className="text-xs font-mono text-inkfaint">
              {s.exam_date ? `Exam: ${new Date(s.exam_date).toLocaleDateString()}` : "No exam date set"}
            </p>
          </Link>
        ))}
      </div>
    </div>
  );
}
