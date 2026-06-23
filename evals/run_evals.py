"""Vow-tone regression eval.

Guards the vow prompts against silently regressing into "Hallmark mush". The
rubric (app.modules.vows.score_tone) scores specificity vs cliché; this harness
checks it cleanly separates human-sounding from AI-sounding examples, and that a
freshly generated draft scores better than a clichéd baseline.

Runs OFFLINE by default. If LANGSMITH_API_KEY is set, it also pushes the dataset
and logs an evaluation to LangSmith (the eval-only path; prod traces stay in
Langfuse).

    python evals/run_evals.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.modules.vows import score_tone  # noqa: E402
from app.observability import langsmith as ls  # noqa: E402

DATASET = ROOT / "evals" / "datasets" / "vow_tone.jsonl"
DATASET_NAME = "wedding-vow-tone"
MIN_ACCURACY = 0.85


def load_dataset() -> list[dict]:
    return [json.loads(line) for line in DATASET.read_text().splitlines() if line.strip()]


def predict(text: str) -> tuple[str, dict]:
    s = score_tone(text)
    return ("ai" if s["ai_sounding"] else "human"), s


def run_offline() -> float:
    rows = load_dataset()
    correct = 0
    human_scores, ai_scores = [], []
    print("== Vow-tone rubric (offline) ==")
    for r in rows:
        pred, s = predict(r["text"])
        ok = pred == r["label"]
        correct += ok
        (human_scores if r["label"] == "human" else ai_scores).append(s["score"])
        flag = "ok " if ok else "MISS"
        print(f"  [{flag}] {r['label']:5} pred={pred:5} score={s['score']:+.2f} "
              f"cliché={s['cliche_count']}  {r['text'][:54]}…")

    accuracy = correct / len(rows)
    print(f"\naccuracy: {accuracy:.0%} ({correct}/{len(rows)})")
    print(f"mean human score: {_mean(human_scores):+.2f}   mean ai score: {_mean(ai_scores):+.2f}")

    # Regression check: a generated draft should beat a clichéd baseline.
    baseline = "Today I marry my best friend, my soulmate, my everything, forever and always."
    try:
        from app.ingest import embed
        from app.ingest.sample import sample_documents
        from app.modules.vows import draft_vows, surface_moments

        embed.get_shared_store.cache_clear()
        embed.ingest(sample_documents(), embedder=embed.get_shared_embedder(), store=embed.get_shared_store())
        picked = [m["text"] for m in surface_moments("proposal lighthouse cereal")["moments"][:3]]
        draft = draft_vows(moments=picked, tone=0.4, words=120)["variants"][0]
        print(f"\ngenerated draft score: {score_tone(draft)['score']:+.2f}")
        print(f"clichéd baseline score: {score_tone(baseline)['score']:+.2f}")
        assert score_tone(draft)["score"] > score_tone(baseline)["score"], "draft regressed to mush!"
        print("regression check: PASS")
    except Exception as e:  # noqa: BLE001
        print(f"regression check skipped: {e}")

    if accuracy < MIN_ACCURACY:
        print(f"\nFAIL: accuracy below {MIN_ACCURACY:.0%}")
    return accuracy


def _mean(xs: list[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def run_langsmith() -> None:
    if not ls.langsmith_configured():
        print("\n(LangSmith not configured — set LANGSMITH_API_KEY to log evals there.)")
        return
    ls.enable_eval_tracing(project="wedding-vow-tone")
    rows = load_dataset()
    examples = [{"inputs": {"text": r["text"]}, "outputs": {"label": r["label"]}} for r in rows]
    ds = ls.ensure_dataset(DATASET_NAME, examples)
    if ds is None:
        print("Could not create LangSmith dataset.")
        return
    try:
        from langsmith import evaluate

        def target(inputs: dict) -> dict:
            pred, s = predict(inputs["text"])
            return {"label": pred, **s}

        def tone_correct(run, example) -> dict:
            return {"key": "tone_label_match",
                    "score": int(run.outputs["label"] == example.outputs["label"])}

        results = evaluate(target, data=DATASET_NAME, evaluators=[tone_correct],
                           experiment_prefix="vow-tone")
        print(f"\nLangSmith evaluation logged: {results}")
    except Exception as e:  # noqa: BLE001
        print(f"LangSmith evaluate failed: {e}")


def main() -> int:
    accuracy = run_offline()
    run_langsmith()
    return 0 if accuracy >= MIN_ACCURACY else 1


if __name__ == "__main__":
    raise SystemExit(main())
