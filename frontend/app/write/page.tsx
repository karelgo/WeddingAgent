"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  addMemory,
  analyzeVow,
  type Analysis,
  type ClicheSpan,
  critiqueVow,
  type Critique,
  draftVows,
  humanizeVow,
  type Moment,
  outlineVows,
  type OutlineSection,
  surfaceMoments,
  translateVow,
} from "@/lib/api";

export default function WritePage() {
  const [query, setQuery] = useState("");
  const [moments, setMoments] = useState<Moment[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [newMemory, setNewMemory] = useState("");

  const [kind, setKind] = useState<"vows" | "letter">("vows");
  const [tone, setTone] = useState(45); // 0 playful .. 100 solemn
  const [words, setWords] = useState(180);
  const [toName, setToName] = useState("");

  const [draft, setDraft] = useState("");
  const [variants, setVariants] = useState<string[]>([]);
  const [sections, setSections] = useState<OutlineSection[]>([]);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [analyzedText, setAnalyzedText] = useState("");
  const [critique, setCritique] = useState<Critique | null>(null);
  const [showMarks, setShowMarks] = useState(true);
  const [lang, setLang] = useState("Spanish");
  const [busy, setBusy] = useState("");
  const [copied, setCopied] = useState(false);

  // Hand-off from the interview: pre-load synthesised moments.
  useEffect(() => {
    try {
      const raw = window.localStorage.getItem("vow_moments");
      if (raw) {
        const list: string[] = JSON.parse(raw);
        if (Array.isArray(list) && list.length) {
          setMoments(list.map((t) => ({ text: t, source: "interview", source_type: "interview", score: 1 })));
          setSelected(new Set(list));
          window.localStorage.removeItem("vow_moments");
        }
      }
    } catch {
      /* ignore */
    }
  }, []);

  // Debounced live analysis of the working draft.
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => {
    if (timer.current) clearTimeout(timer.current);
    if (!draft.trim()) {
      setAnalysis(null);
      return;
    }
    const snapshot = draft;
    timer.current = setTimeout(() => {
      analyzeVow(snapshot)
        .then((a) => {
          setAnalysis(a);
          setAnalyzedText(snapshot); // keep spans aligned to the exact text they came from
        })
        .catch(() => {});
    }, 450);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [draft]);

  const run = useCallback(async (label: string, fn: () => Promise<void>) => {
    setBusy(label);
    try {
      await fn();
    } finally {
      setBusy("");
    }
  }, []);

  const findMoments = () =>
    run("surfacing", async () => {
      const res = await surfaceMoments(query);
      // keep any interview moments already selected at the top
      const extra = moments.filter((m) => m.source_type === "interview");
      setMoments([...extra, ...res.moments]);
    });

  const saveMemory = () =>
    run("saving", async () => {
      if (!newMemory.trim()) return;
      await addMemory(newMemory.trim(), "memory");
      setNewMemory("");
      const res = await surfaceMoments(query || newMemory.trim());
      setMoments(res.moments);
    });

  const toggle = (text: string) =>
    setSelected((s) => {
      const next = new Set(s);
      next.has(text) ? next.delete(text) : next.add(text);
      return next;
    });

  const makeOutline = () =>
    run("outlining", async () => {
      const res = await outlineVows({ moments: [...selected], tone: tone / 100, kind });
      setSections(res.sections);
    });

  const makeDraft = () =>
    run("drafting", async () => {
      const res = await draftVows({
        moments: [...selected],
        tone: tone / 100,
        words,
        kind,
        structure: sections.length ? sections.map((s) => s.title) : undefined,
        to_name: toName || undefined,
      });
      setVariants(res.variants);
      if (!draft.trim() && res.variants[0]) setDraft(res.variants[0]);
    });

  const humanize = () =>
    run("humanizing", async () => {
      if (!draft.trim()) return;
      const res = await humanizeVow(draft);
      setVariants(res.variants);
    });

  const runCritique = () =>
    run("critiquing", async () => {
      if (!draft.trim()) return;
      setCritique(await critiqueVow(draft, kind));
    });

  const translate = () =>
    run("translating", async () => {
      if (!draft.trim()) return;
      const res = await translateVow(draft, lang);
      setVariants([res.text]);
    });

  const copy = async () => {
    await navigator.clipboard.writeText(draft);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  const download = () => {
    const blob = new Blob([draft], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "my-vows.txt";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Write</h1>
        <span className="rounded-full bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 ring-1 ring-rose-200">
          private · local only
        </span>
      </div>
      <p className="mt-1 text-stone-500">
        Pick the real moments that matter, draft from them, then sharpen until it sounds like you.
      </p>

      <div className="mt-6 grid gap-6 lg:grid-cols-2">
        {/* LEFT: moments */}
        <section className="rounded-2xl border border-stone-200 bg-white p-4">
          <h2 className="font-semibold text-stone-800">Your moments</h2>
          <div className="mt-2 flex gap-2">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && findMoments()}
              placeholder="the proposal, an inside joke, a hard day…"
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

          <div className="mt-2 flex gap-2">
            <input
              value={newMemory}
              onChange={(e) => setNewMemory(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && saveMemory()}
              placeholder="+ add a memory (saved privately)"
              className="flex-1 rounded-lg border border-dashed border-stone-300 px-3 py-2 text-sm outline-none focus:border-rose-400"
            />
            <button
              onClick={saveMemory}
              disabled={!!busy || !newMemory.trim()}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-600 hover:border-rose-300 disabled:opacity-50"
            >
              Add
            </button>
          </div>

          <div className="mt-3 max-h-[26rem] space-y-2 overflow-auto pr-1">
            {moments.length === 0 && (
              <p className="text-sm text-stone-400">
                Search your milestones, notes, captions, letters and chats — or add a memory above.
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

        {/* RIGHT: controls + draft */}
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
            <input
              value={toName}
              onChange={(e) => setToName(e.target.value)}
              placeholder="to (name)"
              className="w-24 rounded-md border border-stone-300 px-2 py-1 text-sm"
            />
          </div>

          <div className="mt-3">
            <div className="flex justify-between text-xs text-stone-500">
              <span>playful</span>
              <span>warm</span>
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

          <div className="mt-3 flex flex-wrap gap-2">
            <button
              onClick={makeOutline}
              disabled={!!busy || selected.size === 0}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
            >
              Outline
            </button>
            <button
              onClick={makeDraft}
              disabled={!!busy || selected.size === 0}
              className="rounded-lg bg-rose-600 px-3 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50"
            >
              Draft from {selected.size}
            </button>
            <button
              onClick={humanize}
              disabled={!!busy || !draft.trim()}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
            >
              Sound like me
            </button>
            <button
              onClick={runCritique}
              disabled={!!busy || !draft.trim()}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-medium text-stone-700 hover:border-stone-400 disabled:opacity-50"
            >
              Critique
            </button>
          </div>

          {sections.length > 0 && (
            <ol className="mt-3 space-y-1 rounded-lg bg-stone-50 p-3 text-sm text-stone-600">
              {sections.map((s, i) => (
                <li key={i}>
                  <span className="font-medium text-stone-800">{s.title}</span> — {s.guidance}
                </li>
              ))}
            </ol>
          )}

          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            rows={9}
            placeholder="Your draft — write, splice, rewrite. This is yours."
            className="mt-3 w-full resize-y rounded-lg bg-stone-50 p-3 text-stone-800 outline-none focus:bg-white focus:ring-1 focus:ring-rose-200"
          />
          {busy && <p className="mt-1 text-xs text-stone-400">{busy}…</p>}

          {analysis && <StatsBar analysis={analysis} />}
          {analysis && showMarks && analysis.cliches.length > 0 && (
            <Highlighted text={analyzedText} spans={analysis.cliches} />
          )}
          {analysis && analysis.cliches.length > 0 && (
            <button
              onClick={() => setShowMarks((v) => !v)}
              className="mt-1 text-xs text-rose-600 hover:underline"
            >
              {showMarks ? "hide" : "show"} cliché highlights
            </button>
          )}

          <div className="mt-3 flex flex-wrap items-center gap-2">
            <button onClick={copy} disabled={!draft.trim()} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm text-stone-700 hover:border-stone-400 disabled:opacity-50">
              {copied ? "Copied ✓" : "Copy"}
            </button>
            <button onClick={download} disabled={!draft.trim()} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm text-stone-700 hover:border-stone-400 disabled:opacity-50">
              Download .txt
            </button>
            <span className="mx-1 h-4 w-px bg-stone-200" />
            <input
              value={lang}
              onChange={(e) => setLang(e.target.value)}
              className="w-28 rounded-md border border-stone-300 px-2 py-1 text-sm"
            />
            <button onClick={translate} disabled={!!busy || !draft.trim()} className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm text-stone-700 hover:border-stone-400 disabled:opacity-50">
              Translate
            </button>
          </div>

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

      {critique && <CritiquePanel c={critique} />}
    </div>
  );
}

function StatsBar({ analysis }: { analysis: Analysis }) {
  const s = analysis.stats;
  return (
    <div className="mt-2 flex flex-wrap gap-2 text-xs">
      <Chip label="reading" value={s.reading_time} tone="stone" />
      <Chip label="words" value={String(s.words)} tone="stone" />
      <Chip label="promises" value={String(analysis.promise_count)} tone={analysis.promise_count > 0 ? "emerald" : "amber"} />
      <Chip label="clichés" value={String(analysis.cliche_count)} tone={analysis.cliche_count === 0 ? "emerald" : "rose"} />
      <Chip label="sounds like you" value={analysis.sounds_like_you ? "yes" : "not yet"} tone={analysis.sounds_like_you ? "emerald" : "amber"} />
    </div>
  );
}

function Chip({ label, value, tone }: { label: string; value: string; tone: string }) {
  const tones: Record<string, string> = {
    emerald: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    amber: "bg-amber-50 text-amber-700 ring-amber-200",
    rose: "bg-rose-50 text-rose-700 ring-rose-200",
    stone: "bg-stone-100 text-stone-600 ring-stone-200",
  };
  return (
    <span className={`rounded-full px-2 py-0.5 font-medium ring-1 ${tones[tone] ?? tones.stone}`}>
      {label}: {value}
    </span>
  );
}

function Highlighted({ text, spans }: { text: string; spans: ClicheSpan[] }) {
  const ordered = [...spans].sort((a, b) => a.start - b.start);
  const parts: React.ReactNode[] = [];
  let cursor = 0;
  ordered.forEach((sp, i) => {
    if (sp.start < cursor) return;
    if (sp.start > cursor) parts.push(<span key={`t${i}`}>{text.slice(cursor, sp.start)}</span>);
    parts.push(
      <mark key={`m${i}`} title={sp.hint} className="rounded bg-rose-100 px-0.5 text-rose-800 decoration-rose-400 underline decoration-wavy">
        {text.slice(sp.start, sp.end)}
      </mark>
    );
    cursor = sp.end;
  });
  parts.push(<span key="tail">{text.slice(cursor)}</span>);
  return (
    <div className="mt-2 rounded-lg border border-rose-100 bg-rose-50/40 p-3 text-sm leading-relaxed text-stone-700">
      <p className="mb-1 text-xs font-medium text-rose-600">Clichés to make specific (hover for a tip):</p>
      <p className="whitespace-pre-wrap">{parts}</p>
    </div>
  );
}

function CritiquePanel({ c }: { c: Critique }) {
  return (
    <section className="mt-6 rounded-2xl border border-stone-200 bg-white p-5">
      <div className="flex items-center gap-3">
        <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-rose-600 text-xl font-bold text-white">
          {c.overall}
        </div>
        <div>
          <h2 className="font-semibold text-stone-800">Critique</h2>
          <p className="text-sm text-stone-500">Scored, not rewritten — the words stay yours.</p>
        </div>
      </div>

      <div className="mt-4 grid gap-2 sm:grid-cols-2">
        {Object.entries(c.dimensions).map(([k, v]) => (
          <div key={k}>
            <div className="flex justify-between text-xs text-stone-500">
              <span className="capitalize">{k.replace("_", " ")}</span>
              <span>{v}</span>
            </div>
            <div className="mt-0.5 h-1.5 w-full rounded-full bg-stone-100">
              <div className="h-full rounded-full bg-rose-400" style={{ width: `${v}%` }} />
            </div>
          </div>
        ))}
      </div>

      {c.coaching && <p className="mt-4 rounded-lg bg-stone-50 p-3 text-sm text-stone-700">{c.coaching}</p>}

      {c.strengths.length > 0 && (
        <div className="mt-3">
          <p className="text-sm font-medium text-emerald-700">Working well</p>
          <ul className="mt-1 list-inside list-disc text-sm text-stone-600">
            {c.strengths.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}
      {c.suggestions.length > 0 && (
        <div className="mt-3">
          <p className="text-sm font-medium text-rose-700">To sharpen</p>
          <ul className="mt-1 list-inside list-disc text-sm text-stone-600">
            {c.suggestions.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}
    </section>
  );
}
