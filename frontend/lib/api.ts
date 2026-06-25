// Typed client for the Wedding Concierge backend.
// Default is the same-origin "/api" proxy (see next.config.mjs rewrites), so the
// browser/phone only ever talk to the frontend origin. Override with an absolute
// URL only if you intentionally call the backend cross-origin.
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "/api";

export type ChatResponse = {
  result: string;
  intent: string;
  route_used: string;
  pii_in_context: boolean;
  retrieved_docs: Array<Record<string, unknown>>;
  session_id: string;
  trace_id: string;
};

export type Chapter = { title: string; body: string; sources: string[] };
export type QuizQuestion = {
  question: string;
  options: string[];
  answer_index: number;
  source: string;
};
export type Draft = {
  id: string;
  chapters: Chapter[];
  quiz: QuizQuestion[];
  approved: boolean;
};
export type PublicStory = {
  id: string;
  chapters: Chapter[];
  quiz: Array<{ question: string; options: string[]; index: number }>;
};
export type ScoreResult = {
  score: number;
  total: number;
  details: Array<{ index: number; correct: boolean; answer_index: number }>;
};

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => res.statusText);
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

// --- Concierge ---
export function chat(message: string, sessionId?: string): Promise<ChatResponse> {
  return req<ChatResponse>("/chat", {
    method: "POST",
    body: JSON.stringify({ message, session_id: sessionId }),
  });
}

// --- Story of Us ---
export const generateStory = () => req<Draft>("/story/generate", { method: "POST" });
export const getDraft = () => req<Draft>("/story/draft");
export const approveStory = () => req<Draft>("/story/approve", { method: "POST" });
export const editDraft = (chapters: Chapter[]) =>
  req<Draft>("/story/draft", { method: "PUT", body: JSON.stringify({ chapters }) });

export async function getPublicStory(): Promise<PublicStory | null> {
  try {
    return await req<PublicStory>("/story/public");
  } catch (e) {
    if (e instanceof ApiError && e.status === 409) return null; // not approved yet
    throw e;
  }
}

export const scoreQuiz = (answers: Record<number, number>) =>
  req<ScoreResult>("/story/quiz/score", {
    method: "POST",
    body: JSON.stringify({ answers }),
  });

// --- Vow Assistant (Phase 7) ---
export type Moment = {
  text: string;
  source: string;
  source_type: string;
  score: number;
};
export type VowDraft = { tone: string; words: number; variants: string[] };

export const surfaceMoments = (query: string) =>
  req<{ moments: Moment[]; pii_in_context: boolean }>("/vows/moments", {
    method: "POST",
    body: JSON.stringify({ query }),
  });

export const draftVows = (payload: {
  moments: string[];
  tone: number;
  words: number;
  kind: "vows" | "letter";
}) => req<VowDraft>("/vows/draft", { method: "POST", body: JSON.stringify(payload) });

export const humanizeVow = (text: string) =>
  req<{ variants: string[] }>("/vows/humanize", {
    method: "POST",
    body: JSON.stringify({ text }),
  });

export { API_BASE };
