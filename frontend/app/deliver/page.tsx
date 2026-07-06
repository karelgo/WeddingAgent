"use client";

import { useState } from "react";
import { rehearse, type Rehearsal, teleprompter } from "@/lib/api";

export default function DeliverPage() {
  const [text, setText] = useState("");
  const [plan, setPlan] = useState<Rehearsal | null>(null);
  const [lines, setLines] = useState<string[] | null>(null);
  const [prompting, setPrompting] = useState(false);
  const [busy, setBusy] = useState(false);

  async function coach() {
    setBusy(true);
    try {
      const [r, t] = await Promise.all([rehearse(text), teleprompter(text)]);
      setPlan(r);
      setLines(t.lines);
    } finally {
      setBusy(false);
    }
  }

  if (prompting && lines) {
    return <Teleprompter lines={lines} onExit={() => setPrompting(false)} />;
  }

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Delivery coach</h1>
      <p className="mt-1 max-w-2xl text-stone-500">
        Saying it is the hard part. Paste your vows to get the reading time, where to breathe, the
        emotional beats, and a phone teleprompter. All computed on-device — nothing leaves.
      </p>

      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={7}
        placeholder="Paste your final(ish) vows here…"
        className="mt-4 w-full resize-y rounded-lg border border-stone-200 bg-stone-50 p-3 text-stone-800 outline-none focus:bg-white focus:ring-1 focus:ring-rose-200"
      />
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          onClick={coach}
          disabled={busy || !text.trim()}
          className="rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50"
        >
          Coach me
        </button>
        {lines && (
          <button
            onClick={() => setPrompting(true)}
            className="rounded-lg bg-stone-800 px-4 py-2 text-sm font-medium text-white hover:bg-stone-700"
          >
            Teleprompter mode
          </button>
        )}
      </div>

      {plan && (
        <div className="mt-6 space-y-5">
          <div className="flex flex-wrap gap-2 text-sm">
            <Stat label="Spoken time" value={plan.stats.reading_time} big />
            <Stat label="Words" value={String(plan.stats.words)} />
            <Stat label="Sentences" value={String(plan.stats.sentences)} />
            <Stat label="Longest sentence" value={`${plan.stats.longest_sentence_words} words`} />
          </div>

          <section className="rounded-2xl border border-stone-200 bg-white p-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-stone-800">Where to breathe</h2>
              <span className="text-xs text-stone-400">/ = small breath · // = full pause</span>
            </div>
            <p className="mt-2 whitespace-pre-wrap leading-loose text-stone-700">
              {plan.marked_text.split(/(\s\/\/?\s)/).map((chunk, i) =>
                chunk.trim() === "/" || chunk.trim() === "//" ? (
                  <span key={i} className="mx-0.5 font-bold text-rose-400">{chunk.trim()}</span>
                ) : (
                  <span key={i}>{chunk}</span>
                )
              )}
            </p>
          </section>

          {plan.beats.length > 0 && (
            <section className="rounded-2xl border border-stone-200 bg-white p-4">
              <h2 className="font-semibold text-stone-800">Emotional beats</h2>
              <ul className="mt-2 space-y-2">
                {plan.beats.map((b, i) => (
                  <li key={i} className="rounded-lg bg-stone-50 p-2.5 text-sm">
                    <p className="text-stone-700">“{b.sentence}”</p>
                    <p className="mt-0.5 text-xs font-medium text-rose-600">{b.note}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="rounded-2xl border border-stone-200 bg-white p-4">
            <h2 className="font-semibold text-stone-800">Practice notes</h2>
            <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-stone-600">
              {plan.tips.map((t, i) => <li key={i}>{t}</li>)}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, big }: { label: string; value: string; big?: boolean }) {
  return (
    <div className="rounded-xl border border-stone-200 bg-white px-4 py-2">
      <div className={`font-semibold text-stone-800 ${big ? "text-xl" : ""}`}>{value}</div>
      <div className="text-xs text-stone-400">{label}</div>
    </div>
  );
}

function Teleprompter({ lines, onExit }: { lines: string[]; onExit: () => void }) {
  const [i, setI] = useState(0);
  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-stone-950 text-white">
      <div className="flex items-center justify-between p-4">
        <span className="text-sm text-stone-500">{i + 1} / {lines.length}</span>
        <button onClick={onExit} className="rounded-lg border border-stone-700 px-3 py-1.5 text-sm text-stone-300">
          Exit
        </button>
      </div>
      <button
        onClick={() => setI((n) => Math.min(n + 1, lines.length - 1))}
        className="flex flex-1 flex-col items-center justify-center gap-6 px-6 text-center"
      >
        {i > 0 && <p className="text-2xl text-stone-600">{lines[i - 1]}</p>}
        <p className="text-4xl font-semibold leading-snug md:text-5xl">{lines[i]}</p>
        {i < lines.length - 1 && <p className="text-2xl text-stone-600">{lines[i + 1]}</p>}
      </button>
      <div className="flex items-center justify-between p-6">
        <button
          onClick={() => setI((n) => Math.max(0, n - 1))}
          className="rounded-full border border-stone-700 px-6 py-3 text-stone-300"
        >
          ‹ Back
        </button>
        <span className="text-sm text-stone-500">tap the middle to advance</span>
        <button
          onClick={() => setI((n) => Math.min(lines.length - 1, n + 1))}
          className="rounded-full bg-rose-600 px-6 py-3 font-medium"
        >
          Next ›
        </button>
      </div>
    </div>
  );
}
