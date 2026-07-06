"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  addMemories,
  type InterviewAnswer,
  interviewNext,
  interviewSynthesize,
  type NextQuestion,
} from "@/lib/api";

const TOTAL_THEMES = 7;

export default function InterviewPage() {
  const [answers, setAnswers] = useState<InterviewAnswer[]>([]);
  const [current, setCurrent] = useState<NextQuestion | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [moments, setMoments] = useState<string[] | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    interviewNext([]).then(setCurrent).catch(() => {});
  }, []);

  async function submit() {
    if (!current || !draft.trim() || busy) return;
    setBusy(true);
    const next = [...answers, { theme: current.theme, label: current.label, question: current.question, answer: draft.trim() }];
    setAnswers(next);
    setDraft("");
    try {
      setCurrent(await interviewNext(next));
    } finally {
      setBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    try {
      const res = await interviewSynthesize(answers);
      setMoments(res.moments);
    } finally {
      setBusy(false);
    }
  }

  async function saveMoments() {
    if (!moments?.length) return;
    setBusy(true);
    try {
      await addMemories(moments, "interview");
      // hand off to the Write screen too
      if (typeof window !== "undefined") {
        window.localStorage.setItem("vow_moments", JSON.stringify(moments));
      }
      setSaved(true);
    } finally {
      setBusy(false);
    }
  }

  const answeredThemes = new Set(answers.map((a) => a.theme)).size;

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Guided interview</h1>
      <p className="mt-1 max-w-2xl text-stone-500">
        The blank page is the enemy. Answer a few warm questions and the studio turns your words into
        concrete moments to build from. Your answers stay on the local model.
      </p>

      <div className="mt-4 h-1.5 w-full overflow-hidden rounded-full bg-stone-100">
        <div
          className="h-full rounded-full bg-rose-500 transition-all"
          style={{ width: `${Math.min(100, (answeredThemes / TOTAL_THEMES) * 100)}%` }}
        />
      </div>
      <p className="mt-1 text-xs text-stone-400">{answers.length} answered · {answeredThemes}/{TOTAL_THEMES} themes touched</p>

      {!moments && current && (
        <section className="mt-6 rounded-2xl border border-stone-200 bg-white p-5">
          <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 ring-1 ring-rose-200">
            {current.label}
          </span>
          <p className="mt-3 text-lg text-stone-800">{current.question}</p>
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit();
            }}
            rows={4}
            placeholder="Say it plainly, with a real detail — a place, an object, something one of you said…"
            className="mt-3 w-full resize-y rounded-lg bg-stone-50 p-3 text-stone-800 outline-none focus:bg-white focus:ring-1 focus:ring-rose-200"
          />
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              onClick={submit}
              disabled={busy || !draft.trim()}
              className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50"
            >
              Next question
            </button>
            <button
              onClick={finish}
              disabled={busy || answers.length === 0}
              className="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
            >
              Finish &amp; make moments
            </button>
            <span className="self-center text-xs text-stone-400">⌘/Ctrl + Enter to submit</span>
          </div>
        </section>
      )}

      {moments && (
        <section className="mt-6 rounded-2xl border border-stone-200 bg-white p-5">
          <h2 className="font-semibold text-stone-800">Your moments</h2>
          <p className="text-sm text-stone-500">Distilled from your answers — nothing invented.</p>
          <ul className="mt-3 space-y-2">
            {moments.map((m, i) => (
              <li key={i} className="rounded-lg border border-stone-200 p-3 text-sm text-stone-700">
                {m}
              </li>
            ))}
          </ul>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              onClick={saveMoments}
              disabled={busy || saved}
              className="rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
            >
              {saved ? "Saved ✓" : "Save to my memories"}
            </button>
            <Link
              href="/write"
              className="rounded-lg bg-stone-800 px-4 py-2 text-sm font-medium text-white hover:bg-stone-700"
            >
              Start writing →
            </Link>
            <button
              onClick={() => setMoments(null)}
              className="rounded-lg border border-stone-300 px-4 py-2 text-sm font-medium text-stone-700 hover:border-stone-400"
            >
              Keep answering
            </button>
          </div>
        </section>
      )}

      {answers.length > 0 && (
        <section className="mt-8">
          <h2 className="text-sm font-semibold text-stone-600">What you've said so far</h2>
          <div className="mt-2 space-y-2">
            {answers.map((a, i) => (
              <div key={i} className="rounded-lg border border-stone-200 bg-white p-3">
                <p className="text-xs text-stone-400">{a.label} · {a.question}</p>
                <p className="mt-1 text-sm text-stone-700">{a.answer}</p>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
