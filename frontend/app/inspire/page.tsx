"use client";

import { useEffect, useState } from "react";
import {
  listPrompts,
  listQuotes,
  listTemplates,
  listTraditions,
  type Prompt,
  type Quote,
  type Template,
  type Tradition,
} from "@/lib/api";

type Tab = "traditions" | "templates" | "quotes" | "prompts";

export default function InspirePage() {
  const [tab, setTab] = useState<Tab>("traditions");
  const [traditions, setTraditions] = useState<Tradition[]>([]);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [q, setQ] = useState("");

  useEffect(() => {
    listTraditions().then((r) => setTraditions(r.traditions)).catch(() => {});
    listTemplates().then((r) => setTemplates(r.templates)).catch(() => {});
    listQuotes().then((r) => setQuotes(r.quotes)).catch(() => {});
    listPrompts().then((r) => setPrompts(r.prompts)).catch(() => {});
  }, []);

  const match = (s: string) => !q || s.toLowerCase().includes(q.toLowerCase());

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Inspiration library</h1>
      <p className="mt-1 max-w-2xl text-stone-500">
        Borrow a structure, a tradition, or a line — then make it yours. All of this is generic (no
        personal data), so it's the one place the studio may use a cloud model.
      </p>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <div className="flex gap-1 rounded-lg bg-stone-100 p-1 text-sm">
          {(["traditions", "templates", "quotes", "prompts"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-md px-3 py-1.5 font-medium capitalize ${
                tab === t ? "bg-white text-stone-800 shadow-sm" : "text-stone-500 hover:text-stone-700"
              }`}
            >
              {t}
            </button>
          ))}
        </div>
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="filter…"
          className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm outline-none focus:border-rose-400"
        />
      </div>

      {tab === "traditions" && (
        <div className="mt-5 space-y-3">
          {traditions.filter((t) => match(t.name + t.blurb + t.kind)).map((t) => (
            <TraditionCard key={t.id} t={t} />
          ))}
        </div>
      )}

      {tab === "templates" && (
        <div className="mt-5 grid gap-3 md:grid-cols-2">
          {templates.filter((t) => match(t.name + t.best_for)).map((t) => (
            <TemplateCard key={t.id} t={t} />
          ))}
        </div>
      )}

      {tab === "quotes" && (
        <div className="mt-5 space-y-3">
          {quotes.filter((qq) => match(qq.text + qq.author)).map((qq, i) => (
            <blockquote key={i} className="rounded-2xl border border-stone-200 bg-white p-4">
              <p className="text-stone-700">“{qq.text}”</p>
              <footer className="mt-2 text-sm text-stone-500">
                — {qq.author}
                {qq.source ? <span className="text-stone-400">, {qq.source}</span> : null}
              </footer>
              {qq.themes?.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1">
                  {qq.themes.map((th) => (
                    <span key={th} className="rounded-full bg-stone-100 px-2 py-0.5 text-xs text-stone-500">{th}</span>
                  ))}
                </div>
              )}
            </blockquote>
          ))}
        </div>
      )}

      {tab === "prompts" && (
        <ul className="mt-5 grid gap-3 sm:grid-cols-2">
          {prompts.filter((p) => match(p.text)).map((p) => (
            <li key={p.id} className="rounded-2xl border border-stone-200 bg-white p-4 text-stone-700">
              {p.text}
              <div className="mt-1 text-xs text-stone-400">{p.theme}</div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function TraditionCard({ t }: { t: Tradition }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-2xl border border-stone-200 bg-white p-4">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-start justify-between text-left">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-semibold text-stone-800">{t.name}</h3>
            <span className="rounded-full bg-stone-100 px-2 py-0.5 text-xs text-stone-500">{t.kind}</span>
          </div>
          <p className="mt-1 text-sm text-stone-500">{t.blurb}</p>
        </div>
        <span className="ml-3 text-stone-400">{open ? "−" : "+"}</span>
      </button>
      {open && (
        <div className="mt-3 space-y-3 border-t border-stone-100 pt-3 text-sm">
          <div>
            <p className="font-medium text-stone-700">Shape</p>
            <ol className="mt-1 list-inside list-decimal text-stone-600">
              {t.structure.map((s, i) => <li key={i}>{s}</li>)}
            </ol>
          </div>
          <div>
            <p className="font-medium text-stone-700">Example</p>
            <p className="mt-1 rounded-lg bg-stone-50 p-3 italic text-stone-700">“{t.example}”</p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <p className="font-medium text-emerald-700">Do</p>
              <ul className="mt-1 list-inside list-disc text-stone-600">{t.dos.map((d, i) => <li key={i}>{d}</li>)}</ul>
            </div>
            <div>
              <p className="font-medium text-rose-700">Avoid</p>
              <ul className="mt-1 list-inside list-disc text-stone-600">{t.donts.map((d, i) => <li key={i}>{d}</li>)}</ul>
            </div>
          </div>
          <p className="rounded-lg bg-amber-50 p-2 text-xs text-amber-800 ring-1 ring-amber-100">ℹ {t.note}</p>
        </div>
      )}
    </div>
  );
}

function TemplateCard({ t }: { t: Template }) {
  return (
    <div className="rounded-2xl border border-stone-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-stone-800">{t.name}</h3>
        <span className="text-xs text-stone-400">~{t.length_words} words</span>
      </div>
      <p className="mt-1 text-sm text-stone-500">{t.best_for}</p>
      <ol className="mt-3 space-y-2">
        {t.sections.map((s, i) => (
          <li key={i} className="rounded-lg bg-stone-50 p-2.5 text-sm">
            <span className="font-medium text-stone-800">{s.title}</span>
            <span className="text-stone-500"> — {s.guidance}</span>
            <p className="mt-1 italic text-stone-500">e.g. “{s.example_line}”</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
