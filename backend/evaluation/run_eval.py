"""
Offline evaluation of the Agentic RAG advisor.

Metrics
-------
* Routing accuracy                      (predicted route vs. expected route)
* Retrieval hit-rate@k and MRR          (expected knowledge-base file among retrieved chunks)
* Context precision                     (share of retrieved chunks graded relevant)
* Groundedness / answer relevance       (in-graph evaluator, final answer)
* Faithfulness                          (independent LLM judge: supported claims / all claims)
* Latency per routing path              (mean / p50 / p95, ms)
* Self-correction statistics            (retrieval retries, regenerations, HITL pauses)

HITL pauses are answered automatically so the run is unattended:
  clarification   -> uses --plan-id and a canned clarification
  answer review   -> approve
  plan change     -> REJECT (so evaluation never modifies your data)

Usage (from backend/):
    python -m evaluation.run_eval                       # knowledge-base + routing items
    python -m evaluation.run_eval --plan-id <uuid>      # also personal / hybrid / action items
    MAX_RETRIEVAL_RETRIES=0 MAX_GENERATION_RETRIES=0 \
        python -m evaluation.run_eval --tag single_pass # ablation: no self-correction
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import time
from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel, Field

from agentic import service
from core.config import settings
from services.llm_service import structured_call

HERE = Path(__file__).resolve().parent
CLARIFICATION_ANSWER = "I want to build a monthly budget and start saving."


class Claim(BaseModel):
    claim: str
    supported: bool


class FaithfulnessJudgement(BaseModel):
    claims: list[Claim] = Field(default_factory=list)


JUDGE_SYSTEM = """You verify answers produced by a retrieval-augmented assistant.
Split the ANSWER into its atomic factual claims (ignore greetings, disclaimers and
citation tags). For each claim decide if it is directly supported by the CONTEXT."""


def judge_faithfulness(answer: str, context: str) -> float | None:
    if not answer.strip() or not context.strip():
        return None
    try:
        result = structured_call(
            FaithfulnessJudgement,
            JUDGE_SYSTEM,
            f"CONTEXT:\n{context}\n\nANSWER:\n{answer}",
            fast=False,
        )
    except Exception:  # noqa: BLE001
        return None
    if not result.claims:
        return None
    return sum(c.supported for c in result.claims) / len(result.claims)


def auto_resume(payload: dict, plan_id: str | None) -> dict:
    kind = payload.get("type")
    if kind == "clarification":
        return {"answer": CLARIFICATION_ANSWER, "plan_id": plan_id}
    if kind == "answer_review":
        return {"action": "approve"}
    if kind == "action_approval":
        return {"approved": False, "comment": "evaluation run - not applied"}
    return {}


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = (len(values) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def retrieval_metrics(trace: list[dict], expected: list[str]) -> dict:
    retrieves = [t for t in trace if t["node"] == "retrieve"]
    grades = [t for t in trace if t["node"] == "grade_documents"]
    out = {"hit": None, "mrr": None, "context_precision": None, "avg_similarity": None}

    if grades:
        total = sum(g["details"].get("graded", 0) for g in grades)
        rel = sum(g["details"].get("relevant_this_round", 0) for g in grades)
        out["context_precision"] = rel / total if total else 0.0

    if retrieves:
        first = retrieves[0]["details"].get("retrieved", [])
        sims = [d["score"] for d in first if d.get("score") is not None]
        out["avg_similarity"] = statistics.mean(sims) if sims else None

    if expected and retrieves:
        # titles are "Budgeting Frameworks" etc.; compare on source file via the KB mapping
        ranked_sources = []
        for r in retrieves:
            for d in r["details"].get("retrieved", []):
                ranked_sources.append(d.get("title", ""))
        expected_titles = {_title_for(s) for s in expected}
        rank = next(
            (i + 1 for i, title in enumerate(ranked_sources) if title in expected_titles), None
        )
        out["hit"] = 1.0 if rank else 0.0
        out["mrr"] = 1.0 / rank if rank else 0.0
    return out


_TITLE_CACHE: dict[str, str] = {}


def _title_for(source_file: str) -> str:
    """Knowledge-base chunks use the markdown H1 as their title."""
    if source_file not in _TITLE_CACHE:
        path = Path(settings.knowledge_base_dir) / source_file
        title = source_file
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break
        _TITLE_CACHE[source_file] = title
    return _TITLE_CACHE[source_file]


def run_item(item: dict, plan_id: str | None, review_mode: str) -> dict:
    start = time.perf_counter()
    result = service.start_run(item["question"], plan_id if item.get("needs_plan") else None, review_mode)
    hitl = []
    while result["status"] == "interrupted":
        payload = result["interrupt"]
        hitl.append(payload.get("type"))
        result = service.resume_run(result["thread_id"], auto_resume(payload, plan_id))
    latency = (time.perf_counter() - start) * 1000

    trace = result["trace"]
    evaluation = result.get("evaluation") or {}

    context = ""
    if result["route"] in ("knowledge_query", "personal_data_query", "hybrid_query"):
        from agentic.graph import get_advisor_graph
        from agentic.nodes import _context_docs, _format_context

        values = get_advisor_graph().get_state(
            {"configurable": {"thread_id": result["thread_id"]}}
        ).values
        context = _format_context(_context_docs(values))

    row = {
        "id": item["id"],
        "question": item["question"],
        "expected_route": item["expected_route"],
        "predicted_route": result["route"],
        "route_correct": result["route"] == item["expected_route"],
        "latency_ms": round(latency, 1),
        "retrieval_attempts": result["retrieval_attempts"],
        "generation_attempts": result["generation_attempts"],
        "hitl_events": "|".join(hitl),
        "groundedness": evaluation.get("groundedness"),
        "answer_relevance": evaluation.get("answer_relevance"),
        "faithfulness_judge": judge_faithfulness(result["final_answer"], context) if context else None,
        "answer": result["final_answer"],
    }
    row.update(retrieval_metrics(trace, item.get("expected_sources", [])))
    return row


def _mean(rows, key):
    vals = [r[key] for r in rows if isinstance(r.get(key), (int, float)) and r.get(key) is not None]
    return round(statistics.mean(vals), 3) if vals else None


def summarize(rows: list[dict]) -> dict:
    by_route = defaultdict(list)
    for r in rows:
        by_route[r["predicted_route"]].append(r["latency_ms"])

    rag_rows = [r for r in rows if r["predicted_route"] in ("knowledge_query", "personal_data_query", "hybrid_query")]
    return {
        "n_items": len(rows),
        "routing_accuracy": round(sum(r["route_correct"] for r in rows) / len(rows), 3) if rows else None,
        "retrieval_hit_rate": _mean(rows, "hit"),
        "retrieval_mrr": _mean(rows, "mrr"),
        "context_precision": _mean(rows, "context_precision"),
        "avg_top_similarity": _mean(rows, "avg_similarity"),
        "groundedness": _mean(rag_rows, "groundedness"),
        "answer_relevance": _mean(rag_rows, "answer_relevance"),
        "faithfulness_judge": _mean(rag_rows, "faithfulness_judge"),
        "retrieval_retry_rate": round(
            sum(r["retrieval_attempts"] > 1 for r in rag_rows) / len(rag_rows), 3
        ) if rag_rows else None,
        "regeneration_rate": round(
            sum(r["generation_attempts"] > 1 for r in rag_rows) / len(rag_rows), 3
        ) if rag_rows else None,
        "hitl_pause_rate": round(sum(bool(r["hitl_events"]) for r in rows) / len(rows), 3) if rows else None,
        "latency_by_route_ms": {
            route: {
                "n": len(v),
                "mean": round(statistics.mean(v), 1),
                "p50": round(percentile(v, 0.5), 1),
                "p95": round(percentile(v, 0.95), 1),
            }
            for route, v in sorted(by_route.items())
        },
    }


def write_outputs(rows: list[dict], summary: dict, tag: str) -> Path:
    out_dir = HERE / "results" / tag
    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "eval_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    lines = [f"# Evaluation summary ({tag})", "", "| Metric | Value |", "|---|---|"]
    for k, v in summary.items():
        if k != "latency_by_route_ms":
            lines.append(f"| {k} | {v} |")
    lines += ["", "## Latency by route (ms)", "", "| Route | n | mean | p50 | p95 |", "|---|---|---|---|---|"]
    for route, s in summary["latency_by_route_ms"].items():
        lines.append(f"| {route} | {s['n']} | {s['mean']} | {s['p50']} | {s['p95']} |")
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        routes = list(summary["latency_by_route_ms"].keys())
        means = [summary["latency_by_route_ms"][r]["mean"] / 1000 for r in routes]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(routes, means, color="#2a6fdb")
        ax.set_ylabel("Mean latency (s)")
        ax.set_title("Latency by routing path")
        ax.tick_params(axis="x", rotation=20)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        fig.tight_layout()
        fig.savefig(out_dir / "latency_by_route.png", dpi=150)
        plt.close(fig)

        metrics = ["retrieval_hit_rate", "context_precision", "groundedness", "answer_relevance", "faithfulness_judge"]
        values = [summary[m] or 0 for m in metrics]
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(metrics, values, color="#2a6fdb")
        ax.set_ylim(0, 1)
        ax.set_title("Retrieval and answer quality")
        ax.tick_params(axis="x", rotation=20)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        fig.tight_layout()
        fig.savefig(out_dir / "quality_metrics.png", dpi=150)
        plt.close(fig)
    except ImportError:
        pass

    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default=str(HERE / "eval_dataset.json"))
    parser.add_argument("--plan-id", default=None, help="Plan used for personal/hybrid/action items.")
    parser.add_argument("--review-mode", default="auto", choices=["always", "auto", "off"])
    parser.add_argument("--tag", default="agentic")
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    items = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    if not args.plan_id:
        items = [i for i in items if not i.get("needs_plan")]
        print("No --plan-id given: skipping personal/hybrid/action items.")
    if args.limit:
        items = items[: args.limit]

    rows = []
    for i, item in enumerate(items, 1):
        print(f"[{i}/{len(items)}] {item['id']}: {item['question'][:70]}")
        try:
            row = run_item(item, args.plan_id, args.review_mode)
        except Exception as exc:  # noqa: BLE001
            print(f"   ! failed: {exc}")
            continue
        print(
            f"   route={row['predicted_route']} ({'ok' if row['route_correct'] else 'WRONG'}) "
            f"latency={row['latency_ms']:.0f}ms retrieves={row['retrieval_attempts']} "
            f"gens={row['generation_attempts']} hitl={row['hitl_events'] or '-'}"
        )
        rows.append(row)

    if not rows:
        print("No results.")
        return
    summary = summarize(rows)
    out_dir = write_outputs(rows, summary, args.tag)
    print(json.dumps(summary, indent=2))
    print(f"\nResults written to {out_dir}")


if __name__ == "__main__":
    main()
