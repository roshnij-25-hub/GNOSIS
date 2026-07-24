/**
 * Thin fetch wrapper around the Gnosis FastAPI backend.
 * Base URL points at the local dev server (no auth - single user MVP).
 */
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type Topic = {
  id: number;
  subject_id: number;
  parent_id: number | null;
  name: string;
  level: "unit" | "topic" | "subtopic";
  difficulty: number;
  content_weight: number;
  mastery_score: number;
  priority_score: number;
  marked_prepared: boolean;
  last_studied_at: string | null;
  next_revision_at: string | null;
};

export type Subject = {
  id: number;
  name: string;
  exam_date: string | null;
  created_at: string;
};

export type StudySession = {
  id: number;
  topic_id: number;
  planned_date: string | null;
  planned_minutes: number;
  status: "planned" | "completed" | "skipped";
};

export type Question = {
  id: number;
  topic_id: number;
  question_text: string;
  difficulty: number;
  source: "ai_generated" | "user_bank";
};

export type AnswerEvaluation = {
  id: number;
  question_id: number;
  ocr_text: string | null;
  ocr_confidence: number | null;
  score: number | null;
  feedback: string | null;
  mastery_score: number;
  preparedness_label: string;
};

export type AnalyticsSummary = {
  overall_mastery: number;
  weak_topics: { topic_id: number; name: string; mastery_score: number; priority_score: number; trend: string }[];
  strong_topics: { topic_id: number; name: string; mastery_score: number; priority_score: number; trend: string }[];
  sessions_completed: number;
  sessions_skipped: number;
  completion_rate: number;
};

export type UploadResult = {
  subject: Subject;
  topics: Topic[];
  sessions: StudySession[];
  bank_questions_matched: number;
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  listSubjects: () => request<Subject[]>("/api/syllabus/subjects"),

  // Single combined upload: syllabus + optional question bank.
  // Returns topics AND an already-generated schedule in one call.
  uploadSyllabus: (form: FormData) =>
    request<UploadResult>("/api/syllabus/upload", { method: "POST", body: form }),

  getTopics: (subjectId: number) => request<Topic[]>(`/api/syllabus/topics/${subjectId}`),

  recalculatePriority: (subjectId: number) =>
    request<Topic[]>(`/api/schedule/recalculate/${subjectId}`, { method: "POST" }),

  generateSchedule: (subjectId: number, dailyMinutes = 180) =>
    request<StudySession[]>(`/api/schedule/generate/${subjectId}?daily_minutes=${dailyMinutes}`, {
      method: "POST",
    }),

  getSchedule: (subjectId: number) => request<StudySession[]>(`/api/schedule/${subjectId}`),

  completeSession: (sessionId: number) =>
    request<StudySession>("/api/study/complete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId }),
    }),

  skipSession: (sessionId: number) =>
    request<StudySession>("/api/study/skip", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId }),
    }),

  markPrepared: (topicId: number, prepared: boolean) =>
    request<Topic>("/api/study/mark-prepared", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic_id: topicId, prepared }),
    }),

  // Bank-first: returns an unused question-bank question if one exists for
  // this topic, otherwise generates a fresh AI question.
  nextQuestion: (topicId: number) =>
    request<Question>("/api/questions/next", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic_id: topicId }),
    }),

  // Explicit "give me another practice question" - always AI-generated.
  generateQuestions: (topicId: number, count = 1) =>
    request<Question[]>("/api/questions/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic_id: topicId, count }),
    }),

  listQuestions: (topicId: number) => request<Question[]>(`/api/questions/topic/${topicId}`),

  // form should contain question_id + either `file` or `typed_answer`
  submitAnswer: (form: FormData) =>
    request<AnswerEvaluation>("/api/answers/submit", { method: "POST", body: form }),

  getAnalytics: () => request<AnalyticsSummary>("/api/analytics/summary"),
};
