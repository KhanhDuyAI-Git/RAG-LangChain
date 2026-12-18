"""Ablation eval: paired before/after comparison on the same golden questions.

Variants per question:
- ``norank``  : hybrid BM25+vector fusion -> generator (no Cohere rerank)
- ``rerank``  : fusion -> Cohere rerank -> generator (current RAG path)
- ``agent``   : full tool-calling loop (``run_turn``, customer card)

Predictions are appended incrementally to ``ablation_*.jsonl`` so the run is
resume-safe. Scoring reuses the RAGAS collections metrics; the judge LLM is
``MEDIUM_LLM_MODEL`` to keep cost reasonable — all variants share the same
judge, so paired deltas stay comparable.
"""

import asyncio
import json
import time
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

from api.deps import CUSTOMER_TOOLS, PermissionCard, Role
from eval.generate_qa import append_pretty_json
from ingestion.config import Settings
from pipeline.generator import ask
from pipeline.reranker import reranker
from pipeline.retriever import (
    bm25_search,
    generate_fusion_queries,
    get_all_documents,
    get_retriever,
    load_store,
    rrf_fuse,
    search,
)
from router.turn import run_turn

GOLDEN_PATH = Path("src/golden_dataset/clinic_qa.jsonl")
DIR = GOLDEN_PATH.parent
VARIANTS = {
    "norank": DIR / "ablation_norank.jsonl",
    "rerank": DIR / "ablation_rerank.jsonl",
    "agent": DIR / "ablation_agent.jsonl",
}

_client_kwargs = {"api_key": Settings.OPENAI_API_KEY, "timeout": 120.0, "max_retries": 5}
llm_judge = llm_factory(
    Settings.MEDIUM_LLM_MODEL or Settings.LLM_MODEL,
    client=AsyncOpenAI(**_client_kwargs),
)
emb_judge = OpenAIEmbeddings(
    model="text-embedding-3-small", client=AsyncOpenAI(**_client_kwargs)
)


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def fusion_search(question: str, retriever, all_docs) -> list:
    """Shared hybrid retrieval: multi-query BM25+vector fused with RRF."""
    fusion_qrs = generate_fusion_queries(question) or [question]
    hybrid = None
    for qr in fusion_qrs:
        hybrid_i = rrf_fuse(bm25_search(all_docs, qr), search(retriever, qr))
        hybrid = hybrid_i if hybrid is None else rrf_fuse(hybrid, hybrid_i)
    return hybrid or []


def collect_predictions() -> None:
    """Run all three variants for every unanswered golden question."""
    store = load_store("user_store")
    retriever = get_retriever(store)
    all_docs = get_all_documents(store)
    # (source, page) -> full chunk text, to expand agent citations.
    doc_by_key = {
        (d.metadata.get("source"), d.metadata.get("page")): d.page_content
        for d in all_docs
    }
    card = PermissionCard(role=Role.CUSTOMER, stores=["user_store"], tools=CUSTOMER_TOOLS)

    done = {
        name: {o.get("question", "").strip() for o in read_jsonl(p)}
        for name, p in VARIANTS.items()
    }
    todo = [
        obj for obj in read_jsonl(GOLDEN_PATH)
        if obj.get("question", "").strip()
        and not all(
            obj["question"].strip() in done[name] for name in VARIANTS
        )
    ]
    print(f"todo_questions={len(todo)}")

    count = 0
    for obj in todo:
        question = obj["question"].strip()
        gt = (obj.get("ground_truth") or "").strip()

        hybrid = fusion_search(question, retriever, all_docs)

        # Cohere trial key: 10 calls/min — one rerank per question.
        if count > 0:
            time.sleep(7)
        reranked = reranker(hybrid, question)

        for name, docs in (("norank", hybrid), ("rerank", reranked)):
            if question in done[name]:
                continue
            answer = ask(docs, question).answer
            append_pretty_json(VARIANTS[name], {
                "question": question,
                "contexts": [d.page_content for d in docs],
                "answer": answer,
                "ground_truth": gt,
            })
            done[name].add(question)

        if question not in done["agent"]:
            res = run_turn(question, [], card)
            contexts = []
            for cit in res.get("citations") or []:
                key = (cit.get("source"), cit.get("page"))
                text = doc_by_key.get(key)
                if text:
                    contexts.append(text)
            append_pretty_json(VARIANTS["agent"], {
                "question": question,
                "contexts": contexts,
                "answer": res.get("answer", ""),
                "ground_truth": gt,
                "tool_used": res.get("tool_used", []),
            })
            done["agent"].add(question)

        count += 1
        print(f"done {count}/{len(todo)}: {question[:60]}")


_METRIC_KEYS = {
    "context_relevance": ("user_input", "retrieved_contexts"),
    "faithfulness": ("user_input", "response", "retrieved_contexts"),
    "answer_relevancy": ("user_input", "response"),
    "answer_correctness": ("user_input", "response", "reference"),
    "context_precision": ("user_input", "reference", "retrieved_contexts"),
    "context_recall": ("user_input", "retrieved_contexts", "reference"),
}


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


async def score_variant(name: str, records: list[dict], metrics: dict) -> dict[str, list[float]]:
    scores: dict[str, list[float]] = {}
    for mname, metric in metrics.items():
        keys = _METRIC_KEYS[mname]
        inputs = [
            {
                "user_input": r.get("question", ""),
                "response": r.get("answer", ""),
                "retrieved_contexts": r.get("contexts", []),
                "reference": r.get("ground_truth", ""),
            }
            for r in records
        ]
        inputs = [{k: s[k] for k in keys} for s in inputs]
        print(f"--> [{name}] scoring {mname} ({len(inputs)} samples)...")
        results = await metric.abatch_score(inputs)
        scores[mname] = [
            float(r.value) if r.value is not None else float("nan") for r in results
        ]
    return scores


def evaluate() -> None:
    """Score all variants and print paired deltas."""
    all_scores: dict[str, dict[str, list[float]]] = {}
    frames: dict[str, pd.DataFrame] = {}

    async def run_all():
        metrics = build_metrics()
        for name, path in VARIANTS.items():
            records = read_jsonl(path)
            if not records:
                print(f"--> [{name}] no records, skipping")
                continue
            scores = await score_variant(name, records, metrics)
            all_scores[name] = scores
            frames[name] = pd.DataFrame(
                {
                    "question": [r["question"] for r in records],
                    "answer": [r.get("answer", "") for r in records],
                    "ground_truth": [r.get("ground_truth", "") for r in records],
                    **{k: v for k, v in scores.items()},
                }
            )

    asyncio.run(run_all())

    metric_names = list(next(iter(all_scores.values())).keys()) if all_scores else []
    print("\n=================== ABLATION MEANS ===================")
    header = f"{'metric':<22}" + "".join(f"{n:>10}" for n in all_scores)
    print(header)
    for m in metric_names:
        row = f"{m:<22}"
        for name in all_scores:
            vals = [v for v in all_scores[name][m] if v == v]
            row += f"{sum(vals)/len(vals):>10.4f}" if vals else f"{'nan':>10}"
        print(row)
    print("======================================================\n")

    # Paired deltas on questions present in both variants.
    def paired(base: str, new: str) -> None:
        if base not in frames or new not in frames:
            return
        merged = frames[base][["question"] + metric_names].merge(
            frames[new][["question"] + metric_names],
            on="question", suffixes=("_base", "_new"), how="inner",
        )
        print(f"--- paired delta {new} - {base} (n={len(merged)}) ---")
        for m in metric_names:
            diffs = [
                nv - bv for bv, nv in zip(
                    merged[f"{m}_base"], merged[f"{m}_new"]
                ) if bv == bv and nv == nv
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

    out = DIR / "ablation_report.csv"
    if frames:
        combined = None
        for name, df in frames.items():
            sub = df.copy()
            sub.insert(0, "variant", name)
            combined = sub if combined is None else pd.concat([combined, sub])
        combined.to_csv(out, index=False, encoding="utf-8-sig")
        print(f"--> saved {out}")


if __name__ == "__main__":
    import sys
    if "--score-only" in sys.argv:
        evaluate()
    else:
        print("=== STEP 1: ablation predictions ===")
        collect_predictions()
        print("\n=== STEP 2: RAGAS scoring ===")
        evaluate()
