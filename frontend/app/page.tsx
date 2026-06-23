"use client";

import { useState } from "react";
import { chat, type ChatResponse } from "@/lib/api";

type Turn = { role: "user" | "assistant"; text: string; meta?: ChatResponse };

const SUGGESTIONS = [
  "What's the vendor status and any gaps in our day-of timeline?",
  "Are we over budget in any category?",
  "How many RSVPs do we have and what dietary needs are there?",
  "Help me with the Story of Us reveal",
];

export default function Dashboard() {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(message: string) {
    if (!message.trim() || busy) return;
    setTurns((t) => [...t, { role: "user", text: message }]);
    setInput("");
    setBusy(true);
    try {
      const res = await chat(message);
      setTurns((t) => [...t, { role: "assistant", text: res.result, meta: res }]);
    } catch (e) {
      setTurns((t) => [
        ...t,
        { role: "assistant", text: `⚠ Could not reach the concierge: ${String(e)}` },
      ]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight text-stone-800">Concierge</h1>
      <p className="mt-1 text-stone-500">
        Ask about logistics, budget, or guests. Answers are grounded in your own documents and
        stay on the local model.
      </p>

      <div className="mt-6 flex flex-wrap gap-2">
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

      <div className="mt-6 space-y-4">
        {turns.map((turn, i) => (
          <div key={i} className={turn.role === "user" ? "flex justify-end" : "flex justify-start"}>
            <div
              className={
                turn.role === "user"
                  ? "max-w-[80%] rounded-2xl rounded-br-sm bg-rose-600 px-4 py-2.5 text-white"
                  : "max-w-[85%] rounded-2xl rounded-bl-sm border border-stone-200 bg-white px-4 py-3"
              }
            >
              <p className="whitespace-pre-wrap leading-relaxed">{turn.text}</p>
              {turn.meta && <MetaBadges meta={turn.meta} />}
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
        className="mt-6 flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask the concierge…"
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
    </div>
  );
}

function MetaBadges({ meta }: { meta: ChatResponse }) {
  const isLocal = meta.route_used?.startsWith("local");
  return (
    <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-stone-100 pt-2 text-xs">
      <Badge tone="indigo">{meta.intent}</Badge>
      <Badge tone={isLocal ? "emerald" : "amber"}>
        {isLocal ? "local route" : meta.route_used}
      </Badge>
      {meta.pii_in_context && <Badge tone="rose">PII · kept local</Badge>}
      {meta.retrieved_docs?.length > 0 && (
        <Badge tone="stone">{meta.retrieved_docs.length} source(s)</Badge>
      )}
    </div>
  );
}

function Badge({ children, tone }: { children: React.ReactNode; tone: string }) {
  const tones: Record<string, string> = {
    emerald: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    amber: "bg-amber-50 text-amber-700 ring-amber-200",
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
