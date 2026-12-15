"""Extensive deterministic metrics for NATIVA evidence, calls, answers, and verdicts."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections import Counter
from pathlib import Path

from nativa.rubric import QUESTION_IDS

METRICS_VERSION = "1.0"


def canonical_hash(value: object) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _stats(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "mean": None, "median": None, "min": None, "max": None, "stdev": None}
    return {
        "count": len(values),
        "mean": round(statistics.fmean(values), 6),
        "median": round(statistics.median(values), 6),
        "min": min(values),
        "max": max(values),
        "stdev": round(statistics.pstdev(values), 6) if len(values) > 1 else 0.0,
    }


def _counter(values) -> dict[str, int]:
    return dict(sorted(Counter(str(value) for value in values).items()))


def evidence_metrics(pack: dict) -> dict:
    evidence = pack.get("evidence", [])
    paths = [item.get("path", "") for item in evidence]
    return {
        "repository": pack.get("repository", {}),
        "evidence_pack_hash": canonical_hash(pack),
        "component_count": len(pack.get("components", [])),
        "components": pack.get("components", []),
        "evidence_count": len(evidence),
        "coverage": pack.get("coverage", {}),
        "tier_counts": _counter(item.get("tier", "unknown") for item in evidence),
        "kind_counts": _counter(item.get("kind", "unknown") for item in evidence),
        "polarity_counts": _counter(item.get("polarity", "unknown") for item in evidence),
        "signal_counts": _counter(signal for item in evidence for signal in item.get("signals", [])),
        "top_level_path_counts": _counter(path.split("/")[0] if path else "" for path in paths),
        "extension_counts": _counter(Path(path).suffix.lower() or "<none>" for path in paths),
        "unique_files": len(set(paths)),
        "redacted_count": sum(bool(item.get("redacted")) for item in evidence),
        "excerpt_chars": _stats([float(len(item.get("excerpt", ""))) for item in evidence]),
        "excerpt_lines": _stats([
            float(max(0, int(item.get("end_line", 0)) - int(item.get("start_line", 0)) + 1))
            for item in evidence
        ]),
        "evidence_ids": [item.get("id") for item in evidence],
    }


def answer_metrics(document: dict, pack: dict, *, adjudication: bool = False) -> dict:
    answers = document.get("final_answers" if adjudication else "answers", [])
    by_id = {item["id"]: item for item in pack.get("evidence", [])}
    cited = [eid for answer in answers for eid in answer.get("evidence_ids", [])]
    counter = [eid for answer in answers for eid in answer.get("counterevidence_ids", [])]
    cited_items = [by_id[eid] for eid in cited if eid in by_id]
    groups = {
        "gate": [a for a in answers if a["question_id"].startswith("GATE-")],
        "dimension": [a for a in answers if a["question_id"].startswith("DIM-")],
        "family": [a for a in answers if a["question_id"].startswith("FAM-")],
    }
    return {
        "answer_count": len(answers),
        "expected_answer_count": len(QUESTION_IDS) if not adjudication else None,
        "status_counts": _counter(a.get("status", "unknown") for a in answers),
        "strength_counts": _counter(
            "unknown" if a.get("strength") is None else a.get("strength") for a in answers
        ),
        "strength_by_group": {
            name: _counter("unknown" if a.get("strength") is None else a.get("strength") for a in group)
            for name, group in groups.items()
        },
        "confidence": _stats([float(a["confidence"]) for a in answers if a.get("confidence") is not None]),
        "unknown_question_ids": [a["question_id"] for a in answers if a.get("strength") is None],
        "positive_question_ids": [
            a["question_id"] for a in answers if a.get("strength") is not None and a["strength"] > 0
        ],
        "strong_question_ids": [
            a["question_id"] for a in answers if a.get("strength") is not None and a["strength"] >= 2
        ],
        "citation_count": len(cited),
        "unique_cited_evidence_count": len(set(cited)),
        "unique_cited_evidence_ids": sorted(set(cited)),
        "countercitation_count": len(counter),
        "unique_countercited_evidence_count": len(set(counter)),
        "unique_countercited_evidence_ids": sorted(set(counter)),
        "citations_per_answer": _stats([float(len(a.get("evidence_ids", []))) for a in answers]),
        "countercitations_per_answer": _stats([
            float(len(a.get("counterevidence_ids", []))) for a in answers
        ]),
        "answers_without_citation": [
            a["question_id"] for a in answers if not a.get("evidence_ids")
        ],
        "cited_tier_counts": _counter(item.get("tier", "unknown") for item in cited_items),
        "cited_signal_counts": _counter(
            signal for item in cited_items for signal in item.get("signals", [])
        ),
        "cited_top_level_path_counts": _counter(
            item.get("path", "").split("/")[0] for item in cited_items
        ),
        "rationale_chars": _stats([float(len(a.get("rationale", ""))) for a in answers]),
        "document_hash": canonical_hash(document),
    }


def _jaccard(left: set, right: set) -> float | None:
    if not left and not right:
        return 1.0
    union = left | right
    return round(len(left & right) / len(union), 6) if union else None


def comparison_metrics(judge_a: dict, judge_b: dict, disputes: list[dict]) -> dict:
    a_by = {a["question_id"]: a for a in judge_a.get("answers", [])}
    b_by = {a["question_id"]: a for a in judge_b.get("answers", [])}
    rows = []
    for qid in QUESTION_IDS:
        a, b = a_by[qid], b_by[qid]
        strength_diff = (
            None if a["strength"] is None or b["strength"] is None
            else abs(a["strength"] - b["strength"])
        )
        rows.append({
            "question_id": qid,
            "group": "gate" if qid.startswith("GATE-") else "family" if qid.startswith("FAM-") else "dimension",
            "judge_a_strength": a["strength"],
            "judge_b_strength": b["strength"],
            "strength_abs_diff": strength_diff,
            "exact_strength_match": a["strength"] == b["strength"],
            "within_one_strength": strength_diff is not None and strength_diff <= 1,
            "judge_a_confidence": a["confidence"],
            "judge_b_confidence": b["confidence"],
            "confidence_abs_diff": round(abs(a["confidence"] - b["confidence"]), 6),
            "citation_jaccard": _jaccard(set(a["evidence_ids"]), set(b["evidence_ids"])),
            "countercitation_jaccard": _jaccard(
                set(a["counterevidence_ids"]), set(b["counterevidence_ids"])
            ),
            "judge_a_evidence_ids": a["evidence_ids"],
            "judge_b_evidence_ids": b["evidence_ids"],
        })
    known_diffs = [row["strength_abs_diff"] for row in rows if row["strength_abs_diff"] is not None]

    def group_summary(name: str) -> dict:
        group = [row for row in rows if row["group"] == name]
        diffs = [row["strength_abs_diff"] for row in group if row["strength_abs_diff"] is not None]
        return {
            "question_count": len(group),
            "exact_match_count": sum(row["exact_strength_match"] for row in group),
            "exact_match_rate": round(sum(row["exact_strength_match"] for row in group) / len(group), 6) if group else None,
            "within_one_count": sum(row["within_one_strength"] for row in group),
            "mean_abs_strength_diff": round(statistics.fmean(diffs), 6) if diffs else None,
        }

    all_a = {eid for a in judge_a["answers"] for eid in a["evidence_ids"]}
    all_b = {eid for a in judge_b["answers"] for eid in a["evidence_ids"]}
    return {
        "question_count": len(rows),
        "exact_match_count": sum(row["exact_strength_match"] for row in rows),
        "exact_match_rate": round(sum(row["exact_strength_match"] for row in rows) / len(rows), 6),
        "within_one_count": sum(row["within_one_strength"] for row in rows),
        "within_one_rate": round(sum(row["within_one_strength"] for row in rows) / len(rows), 6),
        "mean_abs_strength_diff": round(statistics.fmean(known_diffs), 6) if known_diffs else None,
        "max_abs_strength_diff": max(known_diffs) if known_diffs else None,
        "confidence_abs_diff": _stats([row["confidence_abs_diff"] for row in rows]),
        "citation_jaccard": _stats([row["citation_jaccard"] for row in rows]),
        "countercitation_jaccard": _stats([row["countercitation_jaccard"] for row in rows]),
        "overall_cited_evidence_jaccard": _jaccard(all_a, all_b),
        "groups": {name: group_summary(name) for name in ("gate", "dimension", "family")},
        "dispute_count": len(disputes),
        "dispute_rate": round(len(disputes) / len(rows), 6),
        "disputes_by_reason": _counter(d["reason"] for d in disputes),
        "disputes": disputes,
        "per_question": rows,
    }


def call_totals(calls: list[dict]) -> dict:
    def total(field: str) -> float:
        return sum(float(call.get(field) or 0) for call in calls)

    input_tokens = total("input_tokens")
    output_tokens = total("output_tokens")
    reasoning_tokens = total("reasoning_tokens")
    cost = total("cost_usd")
    latency = total("latency_ms")
    return {
        "call_count": len(calls),
        "completed_call_count": sum(call.get("status") == "completed" for call in calls),
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "reasoning_tokens": int(reasoning_tokens),
        "total_tokens": int(input_tokens + output_tokens),
        "cost_usd": round(cost, 8),
        "latency_ms_total": round(latency, 3),
        "latency_ms_mean": round(latency / len(calls), 3) if calls else None,
        "cost_per_1k_total_tokens_usd": round(cost / ((input_tokens + output_tokens) / 1000), 8)
        if input_tokens + output_tokens else None,
        "roles": _counter(call.get("role", "unknown") for call in calls),
        "models": _counter(call.get("model_id", "unknown") for call in calls),
        "providers": _counter(call.get("provider") or "unknown" for call in calls),
        "execution_modes": _counter(call.get("execution_mode", "unknown") for call in calls),
        "statuses": _counter(call.get("status", "unknown") for call in calls),
        "cost_known_call_count": sum(call.get("cost_usd") is not None for call in calls),
        "usage_known_call_count": sum(bool(call.get("usage")) for call in calls),
    }


def verdict_metrics(verdict: dict) -> dict:
    dimensions = verdict.get("dimensions", {})
    families = verdict.get("families", [])
    return {
        "paradigm": verdict.get("paradigm"),
        "confidence": verdict.get("confidence"),
        "judge_agreement": verdict.get("judge_agreement"),
        "dimension_scores": {name: value.get("score") for name, value in dimensions.items()},
        "dimension_coverage": {name: value.get("coverage") for name, value in dimensions.items()},
        "family_scores": {item["family"]: item["score"] for item in families},
        "family_labels": {item["family"]: item["label"] for item in families},
        "primary_family": next((item["family"] for item in families if item["label"] == "primary"), None),
        "secondary_families": [item["family"] for item in families if item["label"] == "secondary"],
        "cross_cutting_traits": verdict.get("cross_cutting_traits", []),
        "unknown_question_count": len(verdict.get("unknown_question_ids", [])),
        "adjudicated_question_count": len(verdict.get("adjudicated_question_ids", [])),
        "key_evidence_count": len(verdict.get("key_evidence_ids", [])),
        "counterevidence_count": len(verdict.get("counterevidence_ids", [])),
        "verdict_hash": canonical_hash(verdict),
    }


def build_metrics(
    *,
    pack: dict,
    calls: list[dict],
    judge_a: dict | None = None,
    judge_b: dict | None = None,
    adjudication: dict | None = None,
    disputes: list[dict] | None = None,
    verdict: dict | None = None,
    normalization_repairs: list[dict] | None = None,
    generated_at: str,
) -> dict:
    disputes = disputes or []
    metrics = {
        "schema_version": "1.0",
        "metrics_version": METRICS_VERSION,
        "generated_at": generated_at,
        "repository_id": pack["repository"]["id"],
        "commit_sha": pack["repository"]["commit_sha"],
        "evidence": evidence_metrics(pack),
        "calls": calls,
        "call_totals": call_totals(calls),
        "answers": {},
        "comparison": None,
        "adjudication": None,
        "verdict": verdict_metrics(verdict) if verdict else None,
        "normalization_repairs": normalization_repairs or [],
        "normalization_repair_count": len(normalization_repairs or []),
    }
    if judge_a:
        metrics["answers"]["judge_a"] = answer_metrics(judge_a, pack)
    if judge_b:
        metrics["answers"]["judge_b"] = answer_metrics(judge_b, pack)
    if judge_a and judge_b:
        metrics["comparison"] = comparison_metrics(judge_a, judge_b, disputes)
    if adjudication:
        metrics["answers"]["adjudicator"] = answer_metrics(adjudication, pack, adjudication=True)
        metrics["adjudication"] = {
            "dispute_count": len(disputes),
            "final_answer_count": len(adjudication.get("final_answers", [])),
            "disputes_by_reason": _counter(d["reason"] for d in disputes),
            "question_ids": [d["question_id"] for d in disputes],
        }
    elif disputes:
        metrics["adjudication"] = {
            "dispute_count": len(disputes),
            "final_answer_count": 0,
            "disputes_by_reason": _counter(d["reason"] for d in disputes),
            "question_ids": [d["question_id"] for d in disputes],
        }
    # Guard against NaN/Infinity leaking into JSON artifacts.
    json.dumps(metrics, allow_nan=False)
    if any(isinstance(value, float) and not math.isfinite(value) for value in [metrics["call_totals"]["cost_usd"]]):
        raise ValueError("non-finite metric")
    return metrics
