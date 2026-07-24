"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

export default function UploadPage() {
  const router = useRouter();
  const [subjectName, setSubjectName] = useState("");
  const [examDate, setExamDate] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [questionBankFile, setQuestionBankFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      setError("Choose a syllabus file first (PDF, image, or .txt).");
      return;
    }
    setSubmitting(true);
    setError(null);

    const form = new FormData();
    form.append("subject_name", subjectName);
    if (examDate) form.append("exam_date", new Date(examDate).toISOString());
    form.append("file", file);
    if (questionBankFile) form.append("question_bank_file", questionBankFile);

    try {
      const result = await api.uploadSyllabus(form);
      router.push(`/plan?subject=${result.subject.id}`);
    } catch (err: any) {
      setError(err.message || "Upload failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-lg">
      <p className="stamp text-amber mb-4">step one</p>
      <h1 className="font-display text-4xl italic mb-3">Set up a subject</h1>
      <p className="text-inkfaint mb-8 text-sm">
        Gnosis extracts the unit / topic / subtopic structure, ranks everything by priority,
        and builds your day-by-day schedule immediately - the next page will already have a
        full plan waiting.
      </p>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div>
          <label className="block text-sm font-medium mb-1">Subject name</label>
          <input
            required
            value={subjectName}
            onChange={(e) => setSubjectName(e.target.value)}
            placeholder="Engineering Physics"
            className="w-full border border-ink/30 bg-transparent px-3 py-2 focus:outline-none focus:border-ink"
          />
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Exam date</label>
          <input
            type="date"
            value={examDate}
            onChange={(e) => setExamDate(e.target.value)}
            className="w-full border border-ink/30 bg-transparent px-3 py-2 focus:outline-none focus:border-ink"
          />
          <p className="text-xs text-inkfaint mt-1">
            Used to schedule what to study on what day - closer topics with low mastery and
            high difficulty get pulled earlier.
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">Syllabus</label>
          <input
            required
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.txt,.md"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="w-full text-sm file:mr-4 file:py-2 file:px-3 file:border file:border-ink/30 file:bg-transparent file:text-sm"
          />
          <p className="text-xs text-inkfaint mt-1">A photo, PDF, or plain text of the syllabus.</p>
        </div>

        <div className="border-t border-rule pt-6">
          <label className="block text-sm font-medium mb-1">
            Important questions <span className="text-inkfaint font-normal">(optional)</span>
          </label>
          <input
            type="file"
            accept=".pdf,.png,.jpg,.jpeg,.txt,.md"
            onChange={(e) => setQuestionBankFile(e.target.files?.[0] ?? null)}
            className="w-full text-sm file:mr-4 file:py-2 file:px-3 file:border file:border-ink/30 file:bg-transparent file:text-sm"
          />
          <p className="text-xs text-inkfaint mt-1">
            Got a question bank or a list of important questions from class? Upload it here -
            a photo, PDF, or typed text works. Gnosis matches each question to the topic it
            belongs to, and uses YOUR questions first when it's time to verify what you&apos;ve
            learned - only falling back to AI-generated questions once your bank runs out.
          </p>
        </div>

        {error && <p className="text-brick text-sm">{error}</p>}

        <button
          type="submit"
          disabled={submitting}
          className="bg-ink text-paper px-5 py-2.5 text-sm hover:bg-brick transition-colors disabled:opacity-50"
        >
          {submitting ? "Reading everything and building your plan…" : "Build my study plan"}
        </button>
      </form>
    </div>
  );
}
