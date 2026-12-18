"""Checkpointed RAGAS scorer for ablation predictions.

Reads ``ablation_{norank,rerank,agent}.jsonl`` and scores each variant with
the RAGAS collections metrics used by ``run_eval.py``. Results are appended to
``scores_<variant>.jsonl`` per metric, so an interrupted run resumes where it
stopped. Run with ``RAGAS_DO_NOT_TRACK=true`` to skip ragas telemetry calls
(each judge call otherwise pays a blocking analytics POST).

Usage:
    RAGAS_DO_NOT_TRACK=true PYTHONPATH=src python -u src/golden_dataset/score_ablation.py
"""

import asyncio
import json
import os
from pathlib import Path

import pandas as pd
from openai import AsyncOpenAI
from ragas.embeddings.openai_provider import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import (
    AnswerCorrectness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
    ContextRelevance,
    Faithfulness,
)

from ingestion.config import Settings

DIR = Path("src/golden_dataset")
VARIANTS = {
    "norank": DIR / "ablation_norank.jsonl",
    "rerank": DIR / "ablation_rerank.jsonl",
    "agent": DIR / "ablation_agent.jsonl",
}
SCORE_DIR = DIR / "ablation_scores"
SCORE_DIR.mkdir(exist_ok=True)

_client_kwargs = {"api_key": Settings.OPENAI_API_KEY, "timeout": 120.0, "max_retries": 5}
llm_judge = llm_factory(
    Settings.MEDIUM_LLM_MODEL or Settings.LLM_MODEL,
    client=AsyncOpenAI(**_client_kwargs),
)
emb_judge = OpenAIEmbeddings(
    model="text-embedding-3-small", client=AsyncOpenAI(**_client_kwargs)
)

_METRIC_KEYS = {
    "context_relevance": ("user_input", "retrieved_contexts"),
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "answer_correctness": ("user_input", "response", "reference"),
    "context_precision": ("user_input", "reference", "retrieved_contexts"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def checkpoint_path(variant: str, metric: str) -> Path:
    return SCORE_DIR / f"{variant}__{metric}.json"


def already_scored(variant: str, metric: str) -> bool:
    return checkpoint_path(variant, metric).exists()


def build_metrics() -> dict:
    metrics = {
        "context_relevance": ContextRelevance(llm=llm_judge),
        "faithfulness": Faithfulness(llm=llm_judge),
        "answer_relevancy": AnswerRelevancy(llm=llm_judge, embeddings=emb_judge),
        "answer_correctness": AnswerCorrectness(llm=llm_judge, embeddings=emb_judge),
        "context_precision": ContextPrecision(llm=llm_judge),
        "context_recall": ContextRecall(llm=llm_judge),
    }
    metrics["answer_relevancy"].prompt.instruction += (
        " Write the generated question in the SAME LANGUAGE as the answer."
    )
    return metrics


async def main() -> None:
    metrics = build_metrics()
    for variant, path in VARIANTS.items():
        records = read_jsonl(path)
        if not records:
            print(f"[{variant}] no records, skip", flush=True)
            continue
        samples = [
            {
                "user_input": r.get("question", ""),
                "response": r.get("answer", ""),
                "retrieved_contexts": r.get("contexts", []),
                "reference": r.get("ground_truth", ""),
            }
            for r in records
        ]
        for mname, metric in metrics.items():
            if already_scored(variant, mname):
                print(f"[{variant}] {mname}: already scored, skip", flush=True)
                continue
            keys = _METRIC_KEYS[mname]
            # RAGAS raises on empty retrieved_contexts — drop those samples
            # for context-dependent metrics (agent answers some questions
            # without any retrieval, which is legitimate).
            usable = [
                s for s in samples
                if not ({"retrieved_contexts"} & set(keys))
                or s["retrieved_contexts"]
            ]
            skipped = len(samples) - len(usable)
            inputs = [{k: s[k] for k in keys} for s in usable]
            print(
                f"[{variant}] scoring {mname} ({len(inputs)} samples"
                f"{f', skipped {skipped} empty-context' if skipped else ''})...",
                flush=True,
            )
            results = await metric.abatch_score(inputs)
            scores = [
                float(r.value) if r.value is not None else float("nan")
                for r in results
            ]
            checkpoint_path(variant, mname).write_text(
                json.dumps(
                    {
                        "variant": variant,
                        "metric": mname,
                        "questions": [s["user_input"] for s in usable],
                        "scores": scores,
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            valid = [s for s in scores if s == s]
            mean = sum(valid) / len(valid) if valid else float("nan")
            print(f"[{variant}] {mname}: mean={mean:.4f} (n={len(valid)})", flush=True)

    report()


def report() -> None:
    """Merge checkpoints into a CSV + print means and paired deltas."""
    frames: dict[str, pd.DataFrame] = {}
    for variant in VARIANTS:
        metric_files = sorted(SCORE_DIR.glob(f"{variant}__*.json"))
        if not metric_files:
            continue
        base = None
        for mf in metric_files:
            data = json.loads(mf.read_text(encoding="utf-8"))
            mname = data["metric"]
            df = pd.DataFrame(
                {"question": data["questions"], mname: data["scores"]}
            )
            base = df if base is None else base.merge(df, on="question", how="outer")
        records = {r["question"]: r for r in read_jsonl(VARIANTS[variant])}
        base["answer"] = base["question"].map(lambda q: records.get(q, {}).get("answer", ""))
        base["ground_truth"] = base["question"].map(
            lambda q: records.get(q, {}).get("ground_truth", "")
        )
        frames[variant] = base

    if not frames:
        print("no scores yet")
        return

    metric_names = [
        c for c in next(iter(frames.values())).columns
        if c not in ("question", "answer", "ground_truth")
    ]
    print("\n=================== ABLATION MEANS ===================")
    print(f"{'metric':<22}" + "".join(f"{n:>10}" for n in frames))
    for m in metric_names:
        row = f"{m:<22}"
        for name in frames:
            vals = [v for v in frames[name][m] if v == v]
            row += f"{sum(vals)/len(vals):>10.4f}" if vals else f"{'nan':>10}"
        print(row)
    print("======================================================\n")

    def paired(base_v: str, new_v: str) -> None:
        if base_v not in frames or new_v not in frames:
            return
        merged = frames[base_v][["question"] + metric_names].merge(
            frames[new_v][["question"] + metric_names],
            on="question", suffixes=("_base", "_new"), how="inner",
        )
        print(f"--- paired delta {new_v} - {base_v} (n={len(merged)}) ---")
        for m in metric_names:
            diffs = [
                nv - bv
                for bv, nv in zip(merged[f"{m}_base"], merged[f"{m}_new"])
                if bv == bv and nv == nv
            ]
            if not diffs:
                continue
            mean_d = sum(diffs) / len(diffs)
            improved = sum(1 for d in diffs if d > 0.01)
            worsened = sum(1 for d in diffs if d < -0.01)
            print(
                f"{m:<22} mean_delta={mean_d:+.4f} "
                f"improved={improved} worsened={worsened} n={len(diffs)}"
            )
        print()

    paired("norank", "rerank")
    paired("rerank", "agent")

    rows = []
    for name, df in frames.items():
        sub = df.copy()
        sub.insert(0, "variant", name)
        rows.append(sub)
    combined = pd.concat(rows)
    out = DIR / "ablation_report.csv"
    combined.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"--> saved {out}")


if __name__ == "__main__":
    asyncio.run(main())
