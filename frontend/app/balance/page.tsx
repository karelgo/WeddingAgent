"use client";

import { useState } from "react";
import { balanceHarmony, type Harmony, type PartnerProfile } from "@/lib/api";

export default function BalancePage() {
  const [nameA, setNameA] = useState("Partner A");
  const [nameB, setNameB] = useState("Partner B");
  const [draftA, setDraftA] = useState("");
  const [draftB, setDraftB] = useState("");
  const [result, setResult] = useState<Harmony | null>(null);
  const [busy, setBusy] = useState(false);

  async function compare() {
    setBusy(true);
    try {
      setResult(await balanceHarmony({ draft_a: draftA, draft_b: draftB, name_a: nameA, name_b: nameB }));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Partner balance</h1>
      <p className="mt-1 max-w-2xl text-stone-500">
        Want your vows to <em>match</em> — similar length, similar promises, no accidentally-identical
        lines — without reading each other's words? This compares them by the numbers only. It runs
        entirely on-device and never shows one draft to the other partner.
      </p>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        <PartnerInput name={nameA} setName={setNameA} draft={draftA} setDraft={setDraftA} accent="rose" />
        <PartnerInput name={nameB} setName={setNameB} draft={draftB} setDraft={setDraftB} accent="indigo" />
      </div>

      <button
        onClick={compare}
        disabled={busy || (!draftA.trim() && !draftB.trim())}
        className="mt-4 rounded-lg bg-rose-600 px-4 py-2 text-sm font-medium text-white hover:bg-rose-500 disabled:opacity-50"
      >
        Check harmony
      </button>

      {result && (
        <div className="mt-6 space-y-5">
          <div className="flex items-center gap-4 rounded-2xl border border-stone-200 bg-white p-5">
            <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-rose-600 text-2xl font-bold text-white">
              {result.score}
            </div>
            <div>
              <p className="text-lg font-semibold text-stone-800">{result.verdict}</p>
              <p className="text-sm text-stone-500">
                Length gap {result.gaps.length_pct}% · {result.gaps.time_seconds}s apart · promise gap {result.gaps.promises}
              </p>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {Object.entries(result.partners).map(([name, p]) => (
              <ProfileCard key={name} name={name} p={p} />
            ))}
          </div>

          {result.shared_phrases.length > 0 && (
            <section className="rounded-2xl border border-amber-200 bg-amber-50 p-4">
              <h2 className="font-semibold text-amber-800">You both wrote these lines</h2>
              <p className="text-sm text-amber-700">Change one side so they don't echo on the day.</p>
              <ul className="mt-2 list-inside list-disc text-sm text-amber-800">
                {result.shared_phrases.map((s, i) => <li key={i}>“…{s}…”</li>)}
              </ul>
            </section>
          )}

          <section className="rounded-2xl border border-stone-200 bg-white p-4">
            <h2 className="font-semibold text-stone-800">Tips</h2>
            <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-stone-600">
              {result.tips.map((t, i) => <li key={i}>{t}</li>)}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}

function PartnerInput({
  name, setName, draft, setDraft, accent,
}: {
  name: string; setName: (v: string) => void; draft: string; setDraft: (v: string) => void; accent: string;
}) {
  const ring = accent === "rose" ? "focus:ring-rose-200" : "focus:ring-indigo-200";
  return (
    <div className="rounded-2xl border border-stone-200 bg-white p-4">
      <input
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="w-full border-b border-stone-200 pb-1 font-semibold text-stone-800 outline-none focus:border-rose-300"
      />
      <textarea
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        rows={8}
        placeholder="Paste this partner's draft…"
        className={`mt-2 w-full resize-y rounded-lg bg-stone-50 p-3 text-stone-800 outline-none focus:bg-white focus:ring-1 ${ring}`}
      />
    </div>
  );
}

function ProfileCard({ name, p }: { name: string; p: PartnerProfile }) {
  return (
    <div className="rounded-2xl border border-stone-200 bg-white p-4">
      <h3 className="font-semibold text-stone-800">{name}</h3>
      <dl className="mt-2 grid grid-cols-2 gap-2 text-sm">
        <Row k="Reading time" v={p.reading_time} />
        <Row k="Words" v={String(p.words)} />
        <Row k="Promises" v={String(p.promises)} />
        <Row k="Clichés" v={String(p.cliches)} />
        <Row k="Sounds like you" v={p.sounds_like_you ? "yes" : "not yet"} />
        <Row k="Sentences" v={String(p.sentences)} />
      </dl>
    </div>
  );
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <div className="flex justify-between rounded-md bg-stone-50 px-2 py-1">
      <dt className="text-stone-500">{k}</dt>
      <dd className="font-medium text-stone-800">{v}</dd>
    </div>
  );
}
