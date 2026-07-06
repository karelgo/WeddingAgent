"use client";

import Link from "next/link";
import { useState } from "react";
import { copilot, type CopilotResponse, type Suggestion } from "@/lib/api";

type Turn = { role: "user" | "assistant"; text: string; meta?: CopilotResponse };

const SUGGESTIONS = [
  "I don't know where to start",
  "Help me remember how we met",
  "Write me a first draft",
  "This sounds too generic — fix it",
  "How long should vows be?",
  "Show me traditional examples",
];

const SCREEN_ROUTE: Record<string, string> = {
  write: "/write",
  inspire: "/inspire",
  deliver: "/deliver",
  balance: "/balance",
  interview: "/interview",
};

const QUICK = [
  { href: "/interview", emoji: "🎙️", title: "Guided interview", body: "Answer a few warm questions; get the real material." },
  { href: "/write", emoji: "✍️", title: "Write & refine", body: "Draft from your moments, then strip the clichés." },
  { href: "/inspire", emoji: "❦", title: "Inspiration library", body: "Traditions, structures, and quotes to borrow from." },
  { href: "/deliver", emoji: "🎤", title: "Delivery coach", body: "Timing, breath marks, and a teleprompter." },
  { href: "/balance", emoji: "💞", title: "Partner balance", body: "Match length & promises without spoiling the surprise." },
];

export default function Home() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(message: string) {
    if (!message.trim() || busy) return;
    setTurns((t) => [...t, { role: "user", text: message }]);
    setInput("");
    setBusy(true);
    try {
      const res = await copilot(message);
      setTurns((t) => [...t, { role: "assistant", text: res.result, meta: res }]);
    } catch (e) {
      setTurns((t) => [...t, { role: "assistant", text: `⚠ Could not reach the copilot: ${String(e)}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <section className="rounded-3xl border border-stone-200 bg-white p-6 md:p-8">
        <h1 className="text-3xl font-semibold tracking-tight text-stone-800">
          Vows that sound like <span className="text-rose-600">you</span>.
        </h1>
        <p className="mt-2 max-w-xl text-stone-500">
          A private, agentic studio that helps you remember the real moments and say them in your own
          voice — grounded in your own memories, and never sent to the cloud.
        </p>
        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK.map((q) => (
            <Link
              key={q.href}
              href={q.href}
              className="group rounded-2xl border border-stone-200 p-4 transition hover:border-rose-300 hover:bg-rose-50/40"
            >
              <div className="text-2xl">{q.emoji}</div>
              <div className="mt-1 font-semibold text-stone-800 group-hover:text-rose-700">{q.title}</div>
              <div className="mt-0.5 text-sm text-stone-500">{q.body}</div>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-8">
        <h2 className="text-lg font-semibold text-stone-800">Ask the copilot</h2>
        <p className="text-sm text-stone-500">
          It routes you to the right tool and does a little work inline — grounded in your memories.
        </p>

        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              disabled={busy}
              className="rounded-full border border-stone-200 bg-white px-3 py-1.5 text-sm text-stone-600 hover:border-rose-300 hover:text-rose-700 disabled:opacity-50"
            >
              {s}
            </button>
          ))}
        </div>

        <div className="mt-5 space-y-4">
          {turns.map((turn, i) => (
            <div key={i} className={turn.role === "user" ? "flex justify-end" : "flex justify-start"}>
              <div
                className={
                  turn.role === "user"
                    ? "max-w-[80%] rounded-2xl rounded-br-sm bg-rose-600 px-4 py-2.5 text-white"
                    : "max-w-[88%] rounded-2xl rounded-bl-sm border border-stone-200 bg-white px-4 py-3"
                }
              >
                <p className="whitespace-pre-wrap leading-relaxed">{turn.text}</p>
                {turn.meta && <CopilotMeta meta={turn.meta} />}
              </div>
            </div>
          ))}
          {busy && <p className="text-sm text-stone-400">Thinking…</p>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="mt-5 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask anything about your vows…"
            className="flex-1 rounded-xl border border-stone-300 bg-white px-4 py-3 outline-none focus:border-rose-400"
          />
          <button
            type="submit"
            disabled={busy}
            className="rounded-xl bg-stone-800 px-5 py-3 font-medium text-white hover:bg-stone-700 disabled:opacity-50"
          >
            Send
          </button>
        </form>
      </section>
    </div>
  );
}

function CopilotMeta({ meta }: { meta: CopilotResponse }) {
  const isLocal = meta.route_used?.startsWith("local");
  return (
    <div className="mt-2.5 border-t border-stone-100 pt-2">
      <div className="flex flex-wrap items-center gap-1.5 text-xs">
        <Badge tone="indigo">{meta.intent}</Badge>
        {isLocal && <Badge tone="emerald">local route</Badge>}
        {meta.pii_in_context && <Badge tone="rose">kept private</Badge>}
        {meta.retrieved_docs?.length > 0 && <Badge tone="stone">{meta.retrieved_docs.length} source(s)</Badge>}
      </div>
      {meta.suggestions?.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {meta.suggestions.map((s: Suggestion, i) => (
            <Link
              key={i}
              href={SCREEN_ROUTE[s.screen] ?? "/"}
              className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-1.5 text-sm font-medium text-rose-700 hover:bg-rose-100"
            >
              {s.label} →
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

function Badge({ children, tone }: { children: React.ReactNode; tone: string }) {
  const tones: Record<string, string> = {
    emerald: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    rose: "bg-rose-50 text-rose-700 ring-rose-200",
    indigo: "bg-indigo-50 text-indigo-700 ring-indigo-200",
    stone: "bg-stone-100 text-stone-600 ring-stone-200",
  };
  return (
    <span className={`rounded-full px-2 py-0.5 font-medium ring-1 ${tones[tone] ?? tones.stone}`}>
      {children}
    </span>
  );
}
