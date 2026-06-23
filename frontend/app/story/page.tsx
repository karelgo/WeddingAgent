"use client";

import { useCallback, useEffect, useState } from "react";
import {
  approveStory,
  type Chapter,
  type Draft,
  editDraft,
  generateStory,
  getDraft,
  getPublicStory,
  type PublicStory,
  scoreQuiz,
  type ScoreResult,
} from "@/lib/api";

export default function StoryPage() {
  const [tab, setTab] = useState<"reveal" | "edit">("reveal");
  return (
    <div>
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Story of Us</h1>
        <div className="flex gap-1 rounded-lg bg-stone-100 p-1 text-sm">
          <TabBtn active={tab === "reveal"} onClick={() => setTab("reveal")}>
            Reveal
          </TabBtn>
          <TabBtn active={tab === "edit"} onClick={() => setTab("edit")}>
            Edit &amp; approve
          </TabBtn>
        </div>
      </div>
      {tab === "reveal" ? <Reveal /> : <EditPanel />}
    </div>
  );
}

function TabBtn({
  active,
  onClick,
  children,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      onClick={onClick}
      className={`rounded-md px-3 py-1.5 font-medium ${
        active ? "bg-white text-stone-800 shadow-sm" : "text-stone-500 hover:text-stone-700"
      }`}
    >
      {children}
    </button>
  );
}

// ---------------------------------------------------------------- Reveal ----
function Reveal() {
  const [story, setStory] = useState<PublicStory | null>(null);
  const [loading, setLoading] = useState(true);
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<ScoreResult | null>(null);

  useEffect(() => {
    getPublicStory()
      .then(setStory)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="mt-8 text-stone-400">Loading…</p>;

  if (!story) {
    return (
      <div className="mt-10 rounded-2xl border border-dashed border-stone-300 bg-white p-10 text-center">
        <p className="text-lg text-stone-700">The story isn&apos;t revealed yet. 💍</p>
        <p className="mt-1 text-sm text-stone-500">
          The couple is still editing it. Check back at the reception.
        </p>
      </div>
    );
  }

  async function submit() {
    setResult(await scoreQuiz(answers));
  }

  return (
    <div className="mt-6">
      <article className="space-y-8">
        {story.chapters.map((c) => (
          <section key={c.title}>
            <h2 className="text-xl font-semibold text-rose-800">{c.title}</h2>
            <p className="mt-2 whitespace-pre-wrap leading-relaxed text-stone-700">{c.body}</p>
          </section>
        ))}
      </article>

      <hr className="my-10 border-stone-200" />

      <h2 className="text-xl font-semibold text-stone-800">How well do you know the couple?</h2>
      <div className="mt-4 space-y-5">
        {story.quiz.map((q) => (
          <div key={q.index} className="rounded-xl border border-stone-200 bg-white p-4">
            <p className="font-medium text-stone-800">
              {q.index + 1}. {q.question}
            </p>
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {q.options.map((opt, oi) => {
                const chosen = answers[q.index] === oi;
                const reveal = result?.details[q.index];
                const isAnswer = reveal && reveal.answer_index === oi;
                return (
                  <button
                    key={oi}
                    disabled={!!result}
                    onClick={() => setAnswers((a) => ({ ...a, [q.index]: oi }))}
                    className={`rounded-lg border px-3 py-2 text-left text-sm transition ${
                      reveal
                        ? isAnswer
                          ? "border-emerald-400 bg-emerald-50 text-emerald-800"
                          : chosen
                            ? "border-rose-300 bg-rose-50 text-rose-700"
                            : "border-stone-200 text-stone-500"
                        : chosen
                          ? "border-rose-400 bg-rose-50 text-rose-800"
                          : "border-stone-200 hover:border-stone-300"
                    }`}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {result ? (
        <div className="mt-6 rounded-xl bg-rose-600 p-5 text-center text-white">
          <p className="text-3xl font-bold">
            {result.score} / {result.total}
          </p>
          <p className="text-rose-100">
            {result.score === result.total
              ? "A true insider. 🥂"
              : result.score >= result.total / 2
                ? "Not bad! You know them well."
                : "Time to ask for more stories."}
          </p>
        </div>
      ) : (
        <button
          onClick={submit}
          disabled={Object.keys(answers).length < story.quiz.length}
          className="mt-6 w-full rounded-xl bg-stone-800 py-3 font-medium text-white hover:bg-stone-700 disabled:opacity-40"
        >
          See my score
        </button>
      )}
    </div>
  );
}

// ------------------------------------------------------------- Edit panel ----
function EditPanel() {
  const [draft, setDraft] = useState<Draft | null>(null);
  const [chapters, setChapters] = useState<Chapter[]>([]);
  const [status, setStatus] = useState<string>("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const d = await getDraft();
      setDraft(d);
      setChapters(d.chapters);
    } catch {
      setDraft(null);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function run(label: string, fn: () => Promise<Draft>) {
    setBusy(true);
    setStatus(`${label}…`);
    try {
      const d = await fn();
      setDraft(d);
      setChapters(d.chapters);
      setStatus(`${label} ✓`);
    } catch (e) {
      setStatus(`${label} failed: ${String(e)}`);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-6">
      <div className="flex flex-wrap items-center gap-3">
        <button
          onClick={() => run("Generated draft (local model)", generateStory)}
          disabled={busy}
          className="rounded-lg bg-rose-600 px-4 py-2 font-medium text-white hover:bg-rose-500 disabled:opacity-50"
        >
          {draft ? "Regenerate" : "Generate draft"}
        </button>
        <button
          onClick={() => run("Saved edits", () => editDraft(chapters))}
          disabled={busy || !draft}
          className="rounded-lg border border-stone-300 bg-white px-4 py-2 font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
        >
          Save edits
        </button>
        <button
          onClick={() => run("Approved for reveal", approveStory)}
          disabled={busy || !draft}
          className="rounded-lg bg-emerald-600 px-4 py-2 font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          Approve for reveal
        </button>
        {draft && (
          <span
            className={`rounded-full px-2.5 py-1 text-xs font-medium ring-1 ${
              draft.approved
                ? "bg-emerald-50 text-emerald-700 ring-emerald-200"
                : "bg-amber-50 text-amber-700 ring-amber-200"
            }`}
          >
            {draft.approved ? "approved · live" : "draft · not public"}
          </span>
        )}
      </div>
      {status && <p className="mt-2 text-sm text-stone-500">{status}</p>}

      {!draft ? (
        <p className="mt-8 text-stone-500">
          No draft yet. Generate one — it runs on the local PII model. You must approve before
          guests can see anything.
        </p>
      ) : (
        <div className="mt-6 space-y-5">
          {chapters.map((c, i) => (
            <div key={i} className="rounded-xl border border-stone-200 bg-white p-4">
              <input
                value={c.title}
                onChange={(e) =>
                  setChapters((cs) => cs.map((x, j) => (j === i ? { ...x, title: e.target.value } : x)))
                }
                className="w-full border-b border-stone-200 pb-1 font-semibold text-stone-800 outline-none focus:border-rose-300"
              />
              <textarea
                value={c.body}
                rows={5}
                onChange={(e) =>
                  setChapters((cs) => cs.map((x, j) => (j === i ? { ...x, body: e.target.value } : x)))
                }
                className="mt-2 w-full resize-y rounded-lg bg-stone-50 p-3 text-stone-700 outline-none focus:bg-white focus:ring-1 focus:ring-rose-200"
              />
              {c.sources.length > 0 && (
                <p className="mt-1 text-xs text-stone-400">grounded in: {c.sources.join(", ")}</p>
              )}
            </div>
          ))}
          <p className="text-sm text-stone-500">
            {draft.quiz.length} quiz questions generated. Editing any chapter un-approves the
            reveal until you approve again.
          </p>
        </div>
      )}
    </div>
  );
}
