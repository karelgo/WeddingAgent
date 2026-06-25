"use client";

import { useState } from "react";
import { draftVows, humanizeVow, type Moment, surfaceMoments } from "@/lib/api";

export default function VowsPage() {
  const [query, setQuery] = useState("");
  const [moments, setMoments] = useState<Moment[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [tone, setTone] = useState(40); // 0 playful .. 100 solemn
  const [words, setWords] = useState(180);
  const [kind, setKind] = useState<"vows" | "letter">("vows");
  const [draft, setDraft] = useState("");
  const [variants, setVariants] = useState<string[]>([]);
  const [busy, setBusy] = useState("");

  async function findMoments() {
    setBusy("surfacing");
    try {
      const res = await surfaceMoments(query);
      setMoments(res.moments);
    } finally {
      setBusy("");
    }
  }

  function toggle(text: string) {
    setSelected((s) => {
      const next = new Set(s);
      next.has(text) ? next.delete(text) : next.add(text);
      return next;
    });
  }

  async function makeDraft() {
    setBusy("drafting");
    try {
      const res = await draftVows({
        moments: [...selected],
        tone: tone / 100,
        words,
        kind,
      });
      setVariants(res.variants);
      if (!draft && res.variants[0]) setDraft(res.variants[0]);
    } finally {
      setBusy("");
    }
  }

  async function humanize() {
    if (!draft.trim()) return;
    setBusy("humanizing");
    try {
      const res = await humanizeVow(draft);
      setVariants(res.variants);
    } finally {
      setBusy("");
    }
  }

  return (
    <div>
      <div className="flex items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Vow workspace</h1>
        <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 ring-1 ring-rose-200">
          private · local only · no sharing
        </span>
      </div>
      <p className="mt-1 text-stone-500">
        This won&apos;t write your vows for you. It helps you remember the real moments and say
        them in your own voice.
      </p>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        {/* Left: surfaced moments */}
        <section className="rounded-2xl border border-stone-200 bg-white p-4">
          <h2 className="font-semibold text-stone-800">Surfaced moments</h2>
          <div className="mt-2 flex gap-2">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g. the proposal, our first trip, an inside joke…"
              className="flex-1 rounded-lg border border-stone-300 px-3 py-2 text-base outline-none focus:border-rose-400"
            />
            <button
              onClick={findMoments}
              disabled={!!busy}
              className="rounded-lg bg-stone-800 px-3 py-2 text-sm font-medium text-white hover:bg-stone-700 disabled:opacity-50"
            >
              Surface
            </button>
          </div>
          <div className="mt-3 max-h-[28rem] space-y-2 overflow-auto pr-1">
            {moments.length === 0 && (
              <p className="text-sm text-stone-400">
                Search your milestones, captions and chats to resurface forgotten moments.
              </p>
            )}
            {moments.map((m, i) => {
              const on = selected.has(m.text);
              return (
                <button
                  key={i}
                  onClick={() => toggle(m.text)}
                  className={`block w-full rounded-lg border p-3 text-left text-sm transition ${
                    on ? "border-rose-400 bg-rose-50" : "border-stone-200 hover:border-stone-300"
                  }`}
                >
                  <p className="text-stone-700">{m.text}</p>
                  <p className="mt-1 text-xs text-stone-400">
                    {on ? "✓ selected · " : ""}
                    {m.source_type} · {m.source}
                  </p>
                </button>
              );
            })}
          </div>
        </section>

        {/* Right: draft workspace */}
        <section className="rounded-2xl border border-stone-200 bg-white p-4">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex rounded-lg bg-stone-100 p-1 text-sm">
              {(["vows", "letter"] as const).map((k) => (
                <button
                  key={k}
                  onClick={() => setKind(k)}
                  className={`rounded-md px-3 py-1 font-medium capitalize ${
                    kind === k ? "bg-white text-stone-800 shadow-sm" : "text-stone-500"
                  }`}
                >
                  {k}
                </button>
              ))}
            </div>
            <label className="flex items-center gap-2 text-sm text-stone-600">
              words
              <input
                type="number"
                value={words}
                min={60}
                max={500}
                step={20}
                onChange={(e) => setWords(Number(e.target.value))}
                className="w-20 rounded-md border border-stone-300 px-2 py-1"
              />
            </label>
          </div>

          <div className="mt-3">
            <div className="flex justify-between text-xs text-stone-500">
              <span>playful</span>
              <span>solemn</span>
            </div>
            <input
              type="range"
              min={0}
              max={100}
              value={tone}
              onChange={(e) => setTone(Number(e.target.value))}
              className="w-full accent-rose-500"
            />
          </div>

          <div className="mt-3 flex gap-2">
            <button
              onClick={makeDraft}
              disabled={!!busy || selected.size === 0}
              className="rounded-lg bg-rose-600 px-3 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50"
            >
              Draft from {selected.size} moment(s)
            </button>
            <button
              onClick={humanize}
              disabled={!!busy || !draft.trim()}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
            >
              Make it sound like me
            </button>
          </div>

          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={10}
            placeholder="Your draft — write, splice, rewrite. This is yours."
            className="mt-3 w-full resize-y rounded-lg bg-stone-50 p-3 text-stone-800 outline-none focus:bg-white focus:ring-1 focus:ring-rose-200"
          />
          {busy && <p className="mt-1 text-xs text-stone-400">{busy}…</p>}

          {variants.length > 0 && (
            <div className="mt-4">
              <p className="text-sm font-medium text-stone-700">Variants (tap to use / splice)</p>
              <div className="mt-2 space-y-2">
                {variants.map((v, i) => (
                  <button
                    key={i}
                    onClick={() => setDraft(v)}
                    className="block w-full rounded-lg border border-stone-200 p-3 text-left text-sm text-stone-700 hover:border-rose-300 hover:bg-rose-50"
                  >
                    {v}
                  </button>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
