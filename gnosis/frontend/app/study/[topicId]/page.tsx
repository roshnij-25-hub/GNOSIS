"use client";

import { useEffect, useState } from "react";
import { api, Question, AnswerEvaluation } from "@/lib/api";

export default function StudyTopicPage({ params }: { params: { topicId: string } }) {
  const topicId = Number(params.topicId);

  const [question, setQuestion] = useState<Question | null>(null);
  const [loadingQuestion, setLoadingQuestion] = useState(true);
  const [answerMode, setAnswerMode] = useState<"photo" | "typed">("photo");
  const [file, setFile] = useState<File | null>(null);
  const [typedAnswer, setTypedAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<AnswerEvaluation | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function fetchQuestion() {
    setLoadingQuestion(true);
    setError(null);
    setResult(null);
    setFile(null);
    setTypedAnswer("");
    try {
      const q = await api.nextQuestion(topicId);
      setQuestion(q);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoadingQuestion(false);
    }
  }

  useEffect(() => {
    fetchQuestion();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [topicId]);

  async function handleSubmitAnswer(e: React.FormEvent) {
    e.preventDefault();
    if (!question) return;
    if (answerMode === "photo" && !file) {
      setError("Take or choose a photo of your written answer first.");
      return;
    }
    if (answerMode === "typed" && !typedAnswer.trim()) {
      setError("Type your answer first.");
      return;
    }
    setSubmitting(true);
    setError(null);
    const form = new FormData();
    form.append("question_id", String(question.id));
    if (answerMode === "photo" && file) {
      form.append("file", file);
    } else {
      form.append("typed_answer", typedAnswer);
    }
    try {
      const evaluation = await api.submitAnswer(form);
      setResult(evaluation);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="max-w-2xl">
      <p className="stamp text-brick mb-4">active retrieval</p>
      <h1 className="font-display text-4xl italic mb-8">Prove you learned it</h1>

      {loadingQuestion && <p className="text-inkfaint">Finding a question…</p>}
      {error && !loadingQuestion && <p className="text-brick text-sm mb-4">{error}</p>}

      {!loadingQuestion && question && (
        <div className="space-y-8">
          <div className="index-card p-6">
            <div className="flex justify-between items-center mb-2">
              <p className="text-xs font-mono text-inkfaint">
                difficulty {question.difficulty.toFixed(1)}/5
              </p>
              {question.source === "user_bank" && (
                <p className="text-xs font-mono text-moss">from your question bank</p>
              )}
            </div>
            <p className="font-display text-xl leading-snug">{question.question_text}</p>
          </div>

          {!result && (
            <form onSubmit={handleSubmitAnswer} className="space-y-4">
              <div className="flex gap-4 text-xs">
                <button
                  type="button"
                  onClick={() => setAnswerMode("photo")}
                  className={`px-3 py-1.5 border ${
                    answerMode === "photo" ? "border-ink bg-ink text-paper" : "border-ink/30"
                  }`}
                >
                  Photo of handwritten answer
                </button>
                <button
                  type="button"
                  onClick={() => setAnswerMode("typed")}
                  className={`px-3 py-1.5 border ${
                    answerMode === "typed" ? "border-ink bg-ink text-paper" : "border-ink/30"
                  }`}
                >
                  Type my answer
                </button>
              </div>

              {answerMode === "photo" ? (
                <div>
                  <input
                    type="file"
                    accept="image/*"
                    capture="environment"
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                    className="w-full text-sm file:mr-4 file:py-2 file:px-3 file:border file:border-ink/30 file:bg-transparent file:text-sm"
                  />
                  <p className="text-xs text-inkfaint mt-2">
                    The camera is the sensor here - Gnosis reads the handwriting via OCR, then
                    grades the concept, not the exact wording.
                  </p>
                </div>
              ) : (
                <textarea
                  value={typedAnswer}
                  onChange={(e) => setTypedAnswer(e.target.value)}
                  rows={6}
                  placeholder="Write your answer here…"
                  className="w-full border border-ink/30 bg-transparent px-3 py-2 focus:outline-none focus:border-ink text-sm"
                />
              )}

              {error && <p className="text-brick text-sm">{error}</p>}
              <button
                type="submit"
                disabled={submitting}
                className="bg-ink text-paper px-5 py-2.5 text-sm hover:bg-brick transition-colors disabled:opacity-50"
              >
                {submitting ? "Grading your answer…" : "Submit answer"}
              </button>
            </form>
          )}

          {result && (
            <div className="index-card p-6 border-l-4 border-moss">
              <p className="stamp text-moss text-[10px] mb-3">{result.preparedness_label}</p>
              <p className="font-display text-3xl mb-2">
                {result.score?.toFixed(1)} <span className="text-base text-inkfaint">/ 10</span>
              </p>
              <p className="text-sm mb-1">{result.feedback}</p>
              <p className="text-xs font-mono text-inkfaint mb-4">
                Topic mastery is now {(result.mastery_score * 100).toFixed(0)}%.
              </p>

              {result.ocr_confidence !== null && result.ocr_confidence < 0.5 && (
                <p className="text-xs text-amber mb-4">
                  Note: OCR confidence on this photo was low ({((result.ocr_confidence ?? 0) * 100).toFixed(0)}%).
                  If this score looks wrong, it may be a handwriting-legibility issue rather than
                  a conceptual one - try a clearer, better-lit photo, or type your answer instead.
                </p>
              )}

              {result.ocr_text && (
                <details className="text-xs text-inkfaint mb-4">
                  <summary className="cursor-pointer">What Gnosis read as your answer</summary>
                  <p className="mt-2 font-mono whitespace-pre-wrap">{result.ocr_text}</p>
                </details>
              )}

              <button
                onClick={fetchQuestion}
                className="text-xs underline underline-offset-2 hover:text-brick"
              >
                Try another question on this topic
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
