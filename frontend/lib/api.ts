// Typed client for the Vow Atelier backend.
// Default is the same-origin "/api" proxy (see app/api/[...path]/route.ts), so the
// browser/phone only ever talk to the frontend origin. Override with an absolute
// URL only if you intentionally call the backend cross-origin.
const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "/api";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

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

const post = <T>(path: string, body: unknown) =>
  req<T>(path, { method: "POST", body: JSON.stringify(body) });

// ----------------------------------------------------------------- Copilot ---
export type Suggestion = { action: string; label: string; screen: string };
export type CopilotResponse = {
  result: string;
  intent: string;
  route_used: string;
  pii_in_context: boolean;
  suggestions: Suggestion[];
  retrieved_docs: Array<Record<string, unknown>>;
  session_id: string;
  trace_id: string;
};
export const copilot = (message: string, sessionId?: string) =>
  post<CopilotResponse>("/copilot", { message, session_id: sessionId });

// ------------------------------------------------------------------- Vows ----
export type Moment = { text: string; source: string; source_type: string; score: number };
export type OutlineSection = { title: string; guidance: string };
export type Tone = {
  cliche_count: number;
  specificity_density: number;
  ai_sounding: boolean;
  score: number;
  words: number;
};
export type Stats = {
  words: number;
  characters: number;
  sentences: number;
  reading_seconds: number;
  reading_time: string;
  wpm: number;
  avg_sentence_words: number;
  longest_sentence_words: number;
};
export type ClicheSpan = { phrase: string; start: number; end: number; hint: string };
export type Analysis = {
  tone: Tone;
  stats: Stats;
  cliches: ClicheSpan[];
  cliche_count: number;
  promises: string[];
  promise_count: number;
  hedges: string[];
  sounds_like_you: boolean;
};

export const surfaceMoments = (query: string) =>
  post<{ moments: Moment[]; pii_in_context: boolean }>("/vows/moments", { query });

export const outlineVows = (payload: { moments: string[]; tone: number; kind: string }) =>
  post<{ sections: OutlineSection[] }>("/vows/outline", payload);

export const draftVows = (payload: {
  moments: string[];
  tone: number;
  words: number;
  kind: "vows" | "letter";
  structure?: string[];
  to_name?: string;
}) => post<{ tone: string; words: number; kind: string; variants: string[] }>("/vows/draft", payload);

export const humanizeVow = (text: string) =>
  post<{ variants: string[] }>("/vows/humanize", { text });

export const analyzeVow = (text: string) => post<Analysis>("/vows/analyze", { text });

export const translateVow = (text: string, language: string) =>
  post<{ language: string; text: string }>("/vows/translate", { text, language });

// -------------------------------------------------------------- Interview ----
export type InterviewQuestion = { theme: string; label: string; question: string };
export type InterviewAnswer = { theme: string; label: string; question: string; answer: string };
export type NextQuestion = InterviewQuestion & { progress: Record<string, number>; answered: number };

export const interviewThemes = () =>
  req<{ themes: Array<{ id: string; label: string; count: number }> }>("/interview/themes");
export const interviewStart = () => req<{ questions: InterviewQuestion[] }>("/interview/start");
export const interviewNext = (answers: InterviewAnswer[]) =>
  post<NextQuestion>("/interview/next", { answers });
export const interviewSynthesize = (answers: InterviewAnswer[]) =>
  post<{ moments: string[] }>("/interview/synthesize", { answers });

// --------------------------------------------------------------- Critique ----
export type Critique = {
  overall: number;
  dimensions: Record<string, number>;
  strengths: string[];
  suggestions: string[];
  analysis: Analysis;
  coaching: string;
};
export const critiqueVow = (text: string, kind = "vows", targetSeconds = 120) =>
  post<Critique>("/critique", { text, kind, target_seconds: targetSeconds });

// ---------------------------------------------------------------- Balance ----
export type PartnerProfile = {
  words: number;
  reading_seconds: number;
  reading_time: string;
  sentences: number;
  promises: number;
  cliches: number;
  tone_score: number;
  sounds_like_you: boolean;
};
export type Harmony = {
  score: number;
  verdict: string;
  partners: Record<string, PartnerProfile>;
  gaps: { length_pct: number; time_seconds: number; promises: number };
  shared_phrases: string[];
  tips: string[];
};
export const balanceHarmony = (payload: {
  draft_a: string;
  draft_b: string;
  name_a?: string;
  name_b?: string;
}) => post<Harmony>("/balance/harmony", payload);

// --------------------------------------------------------------- Delivery ----
export type Beat = { index: number; sentence: string; note: string };
export type Rehearsal = {
  stats: Stats;
  marked_text: string;
  beats: Beat[];
  tips: string[];
  legend: Record<string, string>;
};
export const rehearse = (text: string) => post<Rehearsal>("/delivery/rehearse", { text });
export const teleprompter = (text: string, maxWordsPerLine = 7) =>
  post<{ lines: string[]; reading_stats: Stats }>("/delivery/teleprompter", {
    text,
    max_words_per_line: maxWordsPerLine,
  });

// ---------------------------------------------------------------- Library ----
export type Tradition = {
  id: string;
  name: string;
  kind: string;
  blurb: string;
  structure: string[];
  example: string;
  dos: string[];
  donts: string[];
  note: string;
};
export type TemplateSection = { title: string; guidance: string; example_line: string };
export type Template = {
  id: string;
  name: string;
  best_for: string;
  length_words: number;
  sections: TemplateSection[];
};
export type Quote = { text: string; author: string; source: string; themes: string[] };
export type Prompt = { id: string; theme: string; text: string };

export const listTraditions = () => req<{ traditions: Tradition[] }>("/library/traditions");
export const listTemplates = () => req<{ templates: Template[] }>("/library/templates");
export const listQuotes = (theme?: string) =>
  req<{ quotes: Quote[] }>(`/library/quotes${theme ? `?theme=${encodeURIComponent(theme)}` : ""}`);
export const listPrompts = (theme?: string) =>
  req<{ prompts: Prompt[] }>(`/library/prompts${theme ? `?theme=${encodeURIComponent(theme)}` : ""}`);
export const searchLibrary = (q: string) =>
  req<{ traditions: Tradition[]; templates: Template[]; quotes: Quote[] }>(
    `/library/search?q=${encodeURIComponent(q)}`
  );

// --------------------------------------------------------------- Memories ----
export const addMemory = (text: string, kind = "memory") =>
  post<{ added_chunks: number; kind: string; total: number }>("/memories/add", { text, kind });
export const addMemories = (notes: string[], kind = "memory") =>
  post<{ added_chunks: number; kind: string; total: number }>("/memories/bulk", { notes, kind });
export const memoryCount = () => req<{ total: number }>("/memories/count");

export { API_BASE };
