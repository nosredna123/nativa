"""Two-judge execution, validation, comparison, adjudication, and verdict assembly."""

import hashlib
import json
import platform
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from nativa import __version__
from nativa.config import Config
from nativa.metrics import build_metrics, canonical_hash
from nativa.models import RubricAnswer
from nativa.openrouter import Completion, OpenRouterClient, request_body
from nativa.prompts import PROMPT_VERSION, RUBRIC_VERSION, adjudicator_messages, judge_messages, prompt_template_hash
from nativa.rubric import QUESTION_IDS
from nativa.rules import PRESETS, RuleSet, load_rule_set
from nativa.specs import (
    load_abstention_policy, load_adjudication_policy, load_aggregation_policy,
    load_benchmark_policy, load_confidence_policy, load_cost_latency_policy,
    load_evidence_expansion_policy, load_evidence_extractor, load_judge_panel,
    load_metadata_policy, load_report_policy, load_reproducibility_policy,
    load_subject_policy, load_taxonomy_policy,
    load_prompt_template, load_rubric_spec,
)
from nativa.scoring import dimension_scores, family_scores, paradigm

WEAK_TIERS = {"readme", "package_metadata", "commit_metadata", "github_metadata", "tests"}


class JudgeValidationError(ValueError):
    pass


def _validate_schema(document: dict, schema_name: str) -> None:
    path = Path(__file__).resolve().parents[2] / "schemas" / schema_name
    schema = json.loads(path.read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(document), key=str)
    if errors:
        raise JudgeValidationError("; ".join(error.message for error in errors))


POLICY_LOADERS = {
    "subject_policy": load_subject_policy,
    "taxonomy_policy": load_taxonomy_policy,
    "evidence_expansion_policy": load_evidence_expansion_policy,
    "confidence_policy": load_confidence_policy,
    "metadata_policy": load_metadata_policy,
    "abstention_policy": load_abstention_policy,
    "cost_latency_policy": load_cost_latency_policy,
    "report_policy": load_report_policy,
    "benchmark_policy": load_benchmark_policy,
    "reproducibility_policy": load_reproducibility_policy,
}

def extension_policies(config=None, **overrides):
    policies = {}
    for field, loader in POLICY_LOADERS.items():
        value = overrides.get(field)
        if value is None and config is not None:
            value = getattr(config, field)
        policies[field] = value if hasattr(value, "hash") else loader(value)
    return policies

def policy_provenance(policies):
    provenance = {}
    for field, policy in policies.items():
        provenance[field] = policy.name
        provenance[f"{field}_version"] = policy.version
        provenance[f"{field}_source"] = policy.source
        provenance[f"{field}_hash"] = policy.hash
    return provenance

def apply_subject_metadata_policies(pack, policies):
    subject = policies["subject_policy"]; metadata = policies["metadata_policy"]
    if not subject.include_prefixes and not subject.exclude_prefixes and len(metadata.allowed_tiers) >= 9:
        return pack
    filtered = dict(pack)
    filtered["evidence"] = [
        item for item in pack["evidence"]
        if item["tier"] in metadata.allowed_tiers
        and (not subject.include_prefixes or item["path"].startswith(subject.include_prefixes))
        and not item["path"].startswith(subject.exclude_prefixes)
    ]
    return filtered

def render_report(verdict, evidence_pack, policies):
    report = policies["report_policy"]
    lines = [f"# NATIVA verdict: {verdict['repository_id']}", "",
             f"- Commit: `{verdict['commit_sha']}`",
             f"- Paradigm: **{verdict['paradigm']}**",
             f"- Confidence: {verdict['confidence']}",
             f"- Judge agreement: {verdict['judge_agreement']}", "", "## Families"]
    lines += [f"- {f['family']}: {f['score']} ({f['label']}, dominance {f['dominance_strength']})" for f in verdict["families"]]
    if report.include_evidence:
        lines += ["", "## Key evidence", ", ".join(verdict["key_evidence_ids"]) or "None",
                  "", "## Counterevidence", ", ".join(verdict["counterevidence_ids"]) or "None"]
    if report.include_configuration:
        lines += ["", "## Configuration"]
        lines += [f"- {k}: {v}" for k, v in verdict["configuration"].items()]
    return "\n".join(lines) + "\n"


def _answer_schema(rubric, adjudication=False):
    path = Path(__file__).resolve().parents[2] / "schemas" / ("adjudication.schema.json" if adjudication else "judge-answers.schema.json")
    schema = json.loads(path.read_text(encoding="utf-8"))
    # Dynamic rubric: question IDs are data, not a fixed enum.
    def relax(value):
        if isinstance(value, dict):
            if value.get("enum") and set(value["enum"]) <= set(QUESTION_IDS):
                return {"type": "string"}
            return {k: relax(v) for k, v in value.items() if k not in {"minItems", "maxItems"}}
        if isinstance(value, list):
            return [relax(v) for v in value]
        return value
    return relax(schema)


def _validate_answers_schema(document, rubric, adjudication=False):
    errors = sorted(Draft202012Validator(_answer_schema(rubric, adjudication)).iter_errors(document), key=str)
    if errors:
        raise JudgeValidationError("; ".join(error.message for error in errors))


def normalize_answers(document: dict, *, adjudication: bool = False) -> list[dict]:
    """Deterministically align status with strength and record every repair."""
    answers = document.get("final_answers" if adjudication else "answers", [])
    repairs = []
    for answer in answers:
        rationale = answer.get("rationale")
        if isinstance(rationale, str) and len(rationale) > 600:
            repairs.append({
                "question_id": answer.get("question_id"),
                "field": "rationale",
                "from_chars": len(rationale),
                "to_chars": 600,
                "rule": "rationale_truncated_to_schema_max",
            })
            answer["rationale"] = rationale[:597].rstrip() + "..."
        strength = answer.get("strength")
        if answer.get("status") == "absent" and strength and not answer.get("evidence_ids"):
            repairs.append({
                "question_id": answer.get("question_id"),
                "field": "strength",
                "from": strength,
                "to": 0,
                "strength": 0,
                "rule": "uncited_absent_strength_to_zero",
            })
            answer["strength"] = 0
            strength = 0
        expected = "unknown" if strength is None else "absent" if strength == 0 else "present"
        if answer.get("status") != expected:
            repairs.append({
                "question_id": answer.get("question_id"),
                "field": "status",
                "from": answer.get("status"),
                "to": expected,
                "strength": strength,
                "rule": "status_from_strength",
            })
            answer["status"] = expected
    return repairs


def validate_answers(document: dict, evidence_pack: dict, *, adjudication: bool = False, rubric=None) -> list[dict]:
    rubric = rubric or load_rubric_spec()
    repairs = normalize_answers(document, adjudication=adjudication)
    _validate_answers_schema(document, rubric, adjudication)
    answers = document["final_answers"] if adjudication else document["answers"]
    ids = [answer["question_id"] for answer in answers]
    if not adjudication and Counter(ids) != Counter(rubric.question_ids):
        raise JudgeValidationError("judge must answer each rubric question exactly once")
    if len(ids) != len(set(ids)):
        raise JudgeValidationError("duplicate question answers")
    evidence_by_id = {item["id"]: item for item in evidence_pack["evidence"]}
    for answer in answers:
        cited = answer["evidence_ids"] + answer["counterevidence_ids"]
        missing = [evidence_id for evidence_id in cited if evidence_id not in evidence_by_id]
        if missing:
            raise JudgeValidationError(f"unknown evidence ids: {', '.join(missing)}")
        strength = answer["strength"]
        if strength is not None and strength >= 2 and (
            answer["question_id"] in set(rubric.gate_roles.values()) or answer["question_id"] in set(rubric.family_questions.values())
        ):
            tiers = {evidence_by_id[evidence_id]["tier"] for evidence_id in answer["evidence_ids"]}
            if tiers and tiers <= WEAK_TIERS:
                raise JudgeValidationError(
                    f"{answer['question_id']} strength {strength} lacks runtime evidence"
                )
    return repairs


def compare_judges(judge_a: dict, judge_b: dict, rubric=None, policy=None) -> list[dict]:
    rubric = rubric or load_rubric_spec()
    policy = policy or load_adjudication_policy()
    a_by_id = {answer["question_id"]: answer for answer in judge_a["answers"]}
    b_by_id = {answer["question_id"]: answer for answer in judge_b["answers"]}
    disputes = []
    for question_id in rubric.question_ids:
        a, b = a_by_id[question_id], b_by_id[question_id]
        reason = None
        strengths = (a["strength"], b["strength"])
        if policy.adjudicate_all_disagreements and a["strength"] != b["strength"]:
            reason = "gate_conflict" if question_id in set(rubric.gate_roles.values()) else "strength_gap"
        elif question_id in set(rubric.gate_roles.values()) and (
            (None in strengths and max(strength or 0 for strength in strengths) >= policy.gate_unknown_min_strength)
            or (None not in strengths and abs(a["strength"] - b["strength"]) > policy.strength_gap)
            or set(strengths) == {0, 2}
            or set(strengths) == {0, 3}
        ):
            reason = "gate_conflict"
        elif policy.adjudicate_unknown_family and (a["strength"] is None or b["strength"] is None) and question_id in set(rubric.family_questions.values()):
            if a["strength"] != b["strength"]:
                reason = "unknown_key"
        elif None not in strengths and abs(a["strength"] - b["strength"]) > policy.strength_gap:
            reason = "strength_gap"
        elif None not in strengths and min(a["confidence"], b["confidence"]) < policy.low_confidence_threshold and a["strength"] != b["strength"]:
            reason = "low_confidence"
        if reason:
            disputes.append(
                {
                    "question_id": question_id,
                    "reason": reason,
                    "judge_a_strength": a["strength"],
                    "judge_b_strength": b["strength"],
                }
            )
    return disputes


def merge_answers(judge_a: dict, judge_b: dict, adjudication: dict | None, rubric=None, aggregation=None) -> dict[str, RubricAnswer]:
    rubric = rubric or load_rubric_spec()
    aggregation = aggregation or load_aggregation_policy()
    a_by_id = {answer["question_id"]: answer for answer in judge_a["answers"]}
    b_by_id = {answer["question_id"]: answer for answer in judge_b["answers"]}
    final = {}
    if adjudication and aggregation.adjudicator_scope != "none":
        final = {answer["question_id"]: answer for answer in adjudication["final_answers"]}
    merged: dict[str, RubricAnswer] = {}
    for question_id in rubric.question_ids:
        if question_id in final:
            chosen = final[question_id]
            merged[question_id] = RubricAnswer(
                question_id, chosen["strength"], chosen["confidence"],
                tuple(chosen["evidence_ids"]), tuple(chosen["counterevidence_ids"]),
            )
            continue
        a, b = a_by_id[question_id], b_by_id[question_id]
        strengths = [a["strength"], b["strength"]]
        if aggregation.unknown_handling == "unknown_wins" and None in strengths:
            strength = None
        elif None in strengths:
            strength = next((value for value in strengths if value is not None), None)
        elif aggregation.merge_strategy == "conservative":
            strength = min(strengths)
        elif aggregation.merge_strategy == "optimistic":
            strength = max(strengths)
        elif aggregation.merge_strategy == "average":
            strength = round(sum(strengths) / 2)
        elif aggregation.merge_strategy == "weighted":
            total = aggregation.judge_a_weight + aggregation.judge_b_weight
            strength = round((a["strength"] * aggregation.judge_a_weight + b["strength"] * aggregation.judge_b_weight) / total) if total else min(strengths)
        elif aggregation.merge_strategy == "judge_a":
            strength = a["strength"]
        elif aggregation.merge_strategy == "judge_b":
            strength = b["strength"]
        else:
            strength = min(strengths)
        if aggregation.confidence_strategy == "average":
            confidence = (a["confidence"] + b["confidence"]) / 2
        elif aggregation.confidence_strategy == "weighted":
            total = aggregation.judge_a_weight + aggregation.judge_b_weight
            confidence = (a["confidence"] * aggregation.judge_a_weight + b["confidence"] * aggregation.judge_b_weight) / total if total else min(a["confidence"], b["confidence"])
        else:
            confidence = min(a["confidence"], b["confidence"])
        merged[question_id] = RubricAnswer(
            question_id,
            strength,
            confidence,
            tuple(dict.fromkeys(a["evidence_ids"] + b["evidence_ids"])),
            tuple(dict.fromkeys(a["counterevidence_ids"] + b["counterevidence_ids"])),
        )
    return merged


def build_verdict(
    evidence_pack: dict,
    judge_a: dict,
    judge_b: dict,
    adjudication: dict | None,
    disputes: list[dict],
    rules: RuleSet | None = None,
    judge_panel: str = "judge-panel-openrouter-batch-v1",
    rubric=None,
    template=None,
    panel=None,
    extractor=None,
    policy=None,
    aggregation=None,
    policies=None,
) -> dict:
    rules = rules or PRESETS["balanced"]
    rubric = rubric or load_rubric_spec()
    template = template or load_prompt_template()
    panel = panel or load_judge_panel(judge_panel)
    extractor = extractor or load_evidence_extractor()
    policy = policy or load_adjudication_policy(panel.adjudication_policy)
    aggregation = aggregation or load_aggregation_policy()
    policies = policies or extension_policies()
    answers = merge_answers(judge_a, judge_b, adjudication, rubric, aggregation)
    paradigm_value = paradigm(answers, rules, rubric)
    dimensions = dimension_scores(answers, rules, rubric)
    families = family_scores(answers, rules, rubric)
    dominance = {family: answers[qid].strength or 0 for family, qid in rubric.family_questions.items()}
    ranked = sorted(families.items(), key=lambda item: item[1], reverse=True)
    family_entries = []
    primary_assigned = False
    family_status = "not_applicable"
    if getattr(rules, "family_label_mode", "legacy") == "rank_threshold":
        if paradigm_value == "llm_native" and ranked:
            top_family, top_score = ranked[0]
            if dominance[top_family] >= rules.family_min_dominance and top_score >= rules.family_primary_min_score:
                primary_assigned = True
                family_status = "primary_identified"
            elif len(ranked) > 1 and ranked[0][1] >= rules.family_diffuse_min_score and ranked[1][1] >= rules.family_diffuse_min_score and ranked[0][1] - ranked[1][1] <= rules.family_diffuse_max_gap:
                family_status = "diffuse_multi_family"
            else:
                family_status = "undetermined"
        for index, (family, score) in enumerate(ranked):
            label = "none"
            if primary_assigned and index == 0:
                label = "primary"
            elif primary_assigned and index > 0 and dominance[family] >= rules.family_min_dominance and score >= rules.family_secondary_min_score and ranked[0][1] - score <= rules.family_secondary_max_gap:
                label = "secondary"
            family_entries.append({"family": family, "score": round(score, 4), "dominance_strength": dominance[family], "label": label})
    else:
        for family, score in ranked:
            label = "none"
            if paradigm_value == "llm_native" and dominance[family] >= rules.family_min_dominance:
                margin = score - ranked[1][1] if len(ranked) > 1 else score
                if not primary_assigned and (score >= rules.family_primary_min_score or (score >= rules.family_primary_alt_min_score and margin >= rules.family_primary_alt_min_margin)):
                    label = "primary"; primary_assigned = True
                elif score >= rules.family_secondary_min_score or (ranked and ranked[0][1] - score <= rules.family_secondary_max_gap):
                    label = "secondary"
            family_entries.append({"family": family, "score": round(score, 4), "dominance_strength": dominance[family], "label": label})
        family_status = "primary_identified" if primary_assigned else ("undetermined" if paradigm_value == "llm_native" else "not_applicable")
    known = [answer for answer in answers.values() if answer.strength is not None]
    coverage = len(known) / len(answers)
    agreement = 1 - (len(disputes) / len(rubric.question_ids))
    confidence_policy = policies["confidence_policy"]
    if confidence_policy.mode == "custom":
        cw, aw, answ = confidence_policy.coverage_weight, confidence_policy.agreement_weight, confidence_policy.answer_weight
    else:
        cw, aw, answ = rules.confidence_coverage_weight, rules.confidence_agreement_weight, rules.confidence_answer_weight
    confidence = round(max(0.0, min(1.0,
        cw * coverage + aw * agreement
        + answ * (sum(answer.confidence for answer in known) / len(known) if known else 0)
        - confidence_policy.counterevidence_penalty * min(1.0, len([a for a in answers.values() if a.counterevidence_ids]) / max(1, len(answers)))
        - confidence_policy.unknown_penalty * (1 - coverage)
    )), 4)
    abstention = policies["abstention_policy"]
    if paradigm_value not in {"borderline", "insufficient_evidence"} and (
        confidence < abstention.min_confidence or coverage < abstention.min_coverage
    ):
        paradigm_value = abstention.action
    key_evidence = sorted({eid for answer in answers.values() for eid in answer.evidence_ids})[:20]
    counter = sorted({eid for answer in answers.values() for eid in answer.counterevidence_ids})[:20]
    return {
        "schema_version": "1.0",
        "repository_id": evidence_pack["repository"]["id"],
        "commit_sha": evidence_pack["repository"]["commit_sha"],
        "paradigm": paradigm_value,
        "confidence": confidence,
        "dimensions": dimensions,
        "families": family_entries,
        "family_status": family_status,
        "cross_cutting_traits": [
            trait
            for trait, dimension in (
                ("multimodality", "multimodality"),
                ("self_adaptation", "adaptivity"),
            )
            if (dimensions[dimension]["score"] or 0) >= rules.trait_min_score
        ],
        "key_evidence_ids": key_evidence,
        "counterevidence_ids": counter,
        "unknown_question_ids": [qid for qid, answer in answers.items() if answer.strength is None],
        "judge_agreement": round(agreement, 4),
        "adjudicated_question_ids": [dispute["question_id"] for dispute in disputes] if adjudication else [],
        "configuration": {
            **rules.provenance(),
            "gate_set": rubric.name,
            "gate_set_version": rubric.version,
            "gate_set_source": rubric.source,
            "gate_set_hash": rubric.hash,
            "rubric_version": rubric.version,
            "prompt_version": template.version,
            "prompt_template": template.name,
            "prompt_template_source": template.source,
            "prompt_template_hash": prompt_template_hash(rubric, template),
            "judge_panel": panel.name,
            "judge_panel_version": panel.version,
            "judge_panel_source": panel.source,
            "judge_panel_hash": panel.hash,
            "evidence_extractor": extractor.name,
            "evidence_extractor_version": extractor.version,
            "evidence_extractor_source": extractor.source,
            "evidence_extractor_hash": extractor.hash,
            "adjudication_policy": policy.name,
            "adjudication_policy_version": policy.version,
            "adjudication_policy_source": policy.source,
            "adjudication_policy_hash": policy.hash,
            "aggregation_policy": aggregation.name,
            "aggregation_policy_version": aggregation.version,
            "aggregation_policy_source": aggregation.source,
            "aggregation_policy_hash": aggregation.hash,
            **policy_provenance(policies),
            "evidence_pack_hash": canonical_hash(evidence_pack),
        },
        "rationale": f"Deterministic rubric v{RUBRIC_VERSION} scoring from two judges"
        + (" plus adjudication." if adjudication else "."),
    }


def cache_key(evidence_pack: dict, config: Config, mode: str) -> str:
    payload = {
        "repository": evidence_pack["repository"],
        "evidence_hashes": [item["content_hash"] for item in evidence_pack["evidence"]],
        "rubric_version": RUBRIC_VERSION,
        "prompt_version": PROMPT_VERSION,
        "models": [config.judge_a_model, config.judge_b_model, config.adjudicator_model],
        "mode": mode,
        "temperature": config.temperature,
        "rule_set_hash": load_rule_set(config.rule_set).hash,
        "gate_set_hash": load_rubric_spec(config.gate_set).hash,
        "judge_panel_hash": load_judge_panel(config.judge_panel).hash,
        "prompt_template_hash": prompt_template_hash(load_rubric_spec(config.gate_set), load_prompt_template(config.prompt_template)),
        "evidence_extractor_hash": load_evidence_extractor(config.evidence_extractor).hash,
        "adjudication_policy_hash": load_adjudication_policy(config.adjudication_policy).hash,
        "aggregation_policy_hash": load_aggregation_policy(config.aggregation_policy).hash,
        **{f"{field}_hash": policy.hash for field, policy in extension_policies(config).items()},
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _write_json(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_json(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _usage_int(usage: dict, *names: str) -> int | None:
    for name in names:
        value = usage.get(name)
        if isinstance(value, (int, float)):
            return int(value)
    details = usage.get("completion_tokens_details") or {}
    if "reasoning_tokens" in names and isinstance(details.get("reasoning_tokens"), (int, float)):
        return int(details["reasoning_tokens"])
    return None


def _call_record(
    *, role: str, model: str, mode: str, messages: list[dict], schema_name: str,
    temperature: float, completion: Completion, started_at: str, finished_at: str,
    latency_ms: float | None, custom_id: str, batch_id: str | None = None,
    resumed_from_file: bool = False,
) -> dict:
    usage = completion.usage or {}
    prompt_text = "\n".join(str(message.get("content", "")) for message in messages)
    record = {
        "role": role,
        "model_id": model.removesuffix(":batch") if mode == "sync" else model,
        "requested_model_id": model,
        "provider": completion.provider,
        "execution_mode": mode,
        "status": "completed",
        "custom_id": custom_id,
        "generation_id": completion.generation_id,
        "input_tokens": _usage_int(usage, "prompt_tokens", "input_tokens"),
        "output_tokens": _usage_int(usage, "completion_tokens", "output_tokens"),
        "reasoning_tokens": _usage_int(usage, "reasoning_tokens"),
        "total_tokens": _usage_int(usage, "total_tokens"),
        "cost_usd": completion.cost_usd,
        "usage": usage,
        "response_metadata": completion.metadata or {},
        "started_at": started_at,
        "finished_at": finished_at,
        "latency_ms": latency_ms if latency_ms is not None else completion.latency_ms,
        "request": {
            "schema_name": schema_name,
            "temperature": temperature,
            "max_tokens": 20000,
            "reasoning_effort": "medium",
            "reasoning_excluded": True,
            "provider_require_parameters": True,
            "provider_only": {
                "moonshotai": ["moonshotai"],
                "anthropic": ["anthropic"],
                "openai": ["openai"],
            }.get(model.removesuffix(":batch").split("/", 1)[0]),
            "provider_allow_fallbacks": False,
            "provider_max_price_usd_per_1m": {"prompt": 2.5, "completion": 12.5},
            "message_count": len(messages),
            "message_roles": [message.get("role") for message in messages],
            "prompt_chars": len(prompt_text),
            "prompt_estimated_tokens": max(1, len(prompt_text) // 2),
            "messages_hash": canonical_hash(messages),
        },
        "response_document_hash": canonical_hash(completion.document),
        "artifacts": {
            "request": f"calls/{role}/request.json",
            "prompt": f"calls/{role}/prompt.md",
            "response": f"calls/{role}/response.json",
            "raw_response": f"calls/{role}/raw_response.json",
            "answers_with_rationale": f"{role}.json",
        },
        "resumed_from_file": resumed_from_file,
    }
    if batch_id:
        record["batch_id"] = batch_id
    return record


def _manifest(
    *, pack: dict, config: Config, mode: str, key: str, started_at: str,
    status: str, calls: list[dict], cache_hit: bool = False,
    disputes: list[dict] | None = None, pending_role: str | None = None,
    verdict: dict | None = None, normalization_repairs: list[dict] | None = None,
) -> dict:
    config_dict = asdict(config)
    manifest = {
        "schema_version": "1.0",
        "run_id": key[:16],
        "repository_id": pack["repository"]["id"],
        "repository_url": pack["repository"]["url"],
        "commit_sha": pack["repository"]["commit_sha"],
        "started_at": started_at,
        "finished_at": _now(),
        "versions": {
            "nativa": __version__,
            "rubric": RUBRIC_VERSION,
            "prompt": PROMPT_VERSION,
            "scoring": "1.0",
            "metrics": "1.0",
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "config": config_dict,
        "config_hash": canonical_hash(config_dict),
        "configuration": {
            **load_rule_set(config.rule_set).provenance(),
            "gate_set": load_rubric_spec(config.gate_set).name,
            "gate_set_version": load_rubric_spec(config.gate_set).version,
            "gate_set_source": load_rubric_spec(config.gate_set).source,
            "gate_set_hash": load_rubric_spec(config.gate_set).hash,
            "rubric_version": load_rubric_spec(config.gate_set).version,
            "prompt_version": load_prompt_template(config.prompt_template).version,
            "prompt_template": load_prompt_template(config.prompt_template).name,
            "prompt_template_source": load_prompt_template(config.prompt_template).source,
            "prompt_template_hash": prompt_template_hash(load_rubric_spec(config.gate_set), load_prompt_template(config.prompt_template)),
            "judge_panel": load_judge_panel(config.judge_panel).name,
            "judge_panel_version": load_judge_panel(config.judge_panel).version,
            "judge_panel_source": load_judge_panel(config.judge_panel).source,
            "judge_panel_hash": load_judge_panel(config.judge_panel).hash,
            "evidence_extractor": load_evidence_extractor(config.evidence_extractor).name,
            "evidence_extractor_version": load_evidence_extractor(config.evidence_extractor).version,
            "evidence_extractor_source": load_evidence_extractor(config.evidence_extractor).source,
            "evidence_extractor_hash": load_evidence_extractor(config.evidence_extractor).hash,
            "adjudication_policy": load_adjudication_policy(config.adjudication_policy).name,
            "adjudication_policy_version": load_adjudication_policy(config.adjudication_policy).version,
            "adjudication_policy_source": load_adjudication_policy(config.adjudication_policy).source,
            "adjudication_policy_hash": load_adjudication_policy(config.adjudication_policy).hash,
            "aggregation_policy": load_aggregation_policy(config.aggregation_policy).name,
            "aggregation_policy_version": load_aggregation_policy(config.aggregation_policy).version,
            "aggregation_policy_source": load_aggregation_policy(config.aggregation_policy).source,
            "aggregation_policy_hash": load_aggregation_policy(config.aggregation_policy).hash,
            **policy_provenance(extension_policies(config)),
            "evidence_pack_hash": canonical_hash(pack),
        },
        "cache_key": key,
        "cache_hit": cache_hit,
        "execution_mode": mode,
        "evidence_pack_hash": canonical_hash(pack),
        "evidence_count": len(pack.get("evidence", [])),
        "evidence_estimated_tokens": pack.get("coverage", {}).get("estimated_tokens"),
        "llm_calls": calls,
        "total_cost_usd": round(sum(float(call.get("cost_usd") or 0) for call in calls), 8),
        "cost_known": all(call.get("cost_usd") is not None for call in calls),
        "disputes": disputes or [],
        "pending_role": pending_role,
        "verdict_paradigm": verdict.get("paradigm") if verdict else None,
        "verdict_confidence": verdict.get("confidence") if verdict else None,
        "normalization_repairs": normalization_repairs or [],
        "status": status,
    }
    return manifest


def _write_manifest_and_metrics(
    *, output_dir: Path, pack: dict, config: Config, mode: str, key: str,
    started_at: str, status: str, calls: list[dict], judge_a=None, judge_b=None,
    adjudication=None, disputes=None, verdict=None, pending_role=None,
    normalization_repairs=None,
) -> dict:
    manifest = _manifest(
        pack=pack, config=config, mode=mode, key=key, started_at=started_at,
        status=status, calls=calls, disputes=disputes, pending_role=pending_role,
        verdict=verdict,
    )
    _validate_schema(manifest, "run-manifest.schema.json")
    _write_json(output_dir / "run_manifest.json", manifest)
    metrics = build_metrics(
        pack=pack, calls=calls, judge_a=judge_a, judge_b=judge_b,
        adjudication=adjudication, disputes=disputes, verdict=verdict,
        normalization_repairs=normalization_repairs, generated_at=_now(),
    )
    _validate_schema(metrics, "metrics.schema.json")
    _write_json(output_dir / "metrics.json", metrics)
    return manifest



def _write_call_artifacts(
    output_dir: Path, role: str, body: dict, messages: list[dict],
    completion: Completion | None = None, batch_payload: dict | None = None,
) -> None:
    call_dir = output_dir / "calls" / role
    call_dir.mkdir(parents=True, exist_ok=True)
    request = {
        "role": role,
        "endpoint": "/v1/chat/completions",
        "request_body": body,
        "batch_payload": batch_payload,
        "messages_hash": canonical_hash(messages),
        "request_body_hash": canonical_hash(body),
    }
    if not (completion is not None and (call_dir / "request.json").exists()):
        _write_json(call_dir / "request.json", request)
    prompt_parts = []
    for index, message in enumerate(messages, start=1):
        prompt_parts.append(
            f"# Message {index}: {message.get('role', 'unknown')}\n\n{message.get('content', '')}\n"
        )
    if not (completion is not None and (call_dir / "prompt.md").exists()):
        (call_dir / "prompt.md").write_text("\n".join(prompt_parts), encoding="utf-8")
    if completion is not None:
        if not (call_dir / "response.json").exists() or completion.raw_response:
            _write_json(call_dir / "response.json", completion.document)
        if not (call_dir / "raw_response.json").exists() or completion.raw_response:
            _write_json(call_dir / "raw_response.json", completion.raw_response or {
            "document": completion.document,
            "provider": completion.provider,
            "usage": completion.usage,
            "generation_id": completion.generation_id,
            "metadata": completion.metadata or {},
            "resumed_from_file": True,
        })

def _execute_role(
    *,
    client: OpenRouterClient,
    mode: str,
    role: str,
    model: str,
    messages: list[dict],
    schema_name: str,
    temperature: float,
    output_dir: Path,
    resume: bool,
    panel=None,
    rubric=None,
) -> tuple[Completion, dict] | None:
    result_path = output_dir / f"{role}.json"
    state_path = output_dir / f"{role}.batch-state.json"
    started_at = _now()
    started = time.perf_counter()
    if resume and result_path.exists():
        document = _load_json(result_path)
        assert document is not None
        raw = _load_json(output_dir / "calls" / role / "raw_response.json") or {}
        usage = raw.get("usage") or {}
        completion = Completion(
            document, raw.get("provider"), usage, usage.get("cost"), raw.get("id"),
            {"response_id": raw.get("id"), "response_model": raw.get("model"),
             "provider": raw.get("provider"), "usage": usage, "resumed_from_file": True},
            None, raw or None,
        )
        resumed_body = request_body(model, messages, schema_name, temperature, panel=panel, schema=_answer_schema(rubric, schema_name.startswith("adjudication")) if rubric else None)
        if mode == "sync":
            resumed_body["model"] = model.removesuffix(":batch")
        _write_call_artifacts(output_dir, role, resumed_body, messages, completion=completion)
        return completion, _call_record(
            role=role, model=model, mode=mode, messages=messages,
            schema_name=schema_name, temperature=temperature,
            completion=completion, started_at=started_at, finished_at=_now(),
            latency_ms=0.0, custom_id=f"{output_dir.name}-{role}"[:64],
            resumed_from_file=True,
        )
    body = request_body(model, messages, schema_name, temperature, panel=panel, schema=_answer_schema(rubric, schema_name.startswith("adjudication")) if rubric else None)
    custom_id = f"{output_dir.name}-{role}"[:64]
    _write_call_artifacts(output_dir, role, body, messages)
    if mode == "sync":
        sync_model = model.removesuffix(":batch")
        body["model"] = sync_model
        _write_call_artifacts(output_dir, role, body, messages)
        completion = client.sync(body)
    elif mode == "batch":
        state = _load_json(state_path) if resume else None
        if state and state.get("model") == model:
            completion = client.poll_batch(state["batch_id"], custom_id)
            if completion is None:
                return None
        else:
            batch_payload = {
                "endpoint": "/v1/chat/completions", "model": model,
                "provider": body.get("provider", {}),
                "requests": [{"custom_id": custom_id, "body": body}],
            }
            _write_call_artifacts(output_dir, role, body, messages, batch_payload=batch_payload)
            batch_id = client.submit_batch(model, custom_id, body)
            _write_json(state_path, {"batch_id": batch_id, "custom_id": custom_id, "model": model})
            return None
    else:
        raise ValueError("execution mode must be sync or batch")
    _write_json(result_path, completion.document)
    _write_call_artifacts(output_dir, role, body, messages, completion=completion)
    batch_id = None
    if mode == "batch":
        state = _load_json(state_path)
        batch_id = state.get("batch_id") if state else None
    return completion, _call_record(
        role=role, model=model, mode=mode, messages=messages,
        schema_name=schema_name, temperature=temperature,
        completion=completion, started_at=started_at, finished_at=_now(),
        latency_ms=completion.latency_ms or round((time.perf_counter() - started) * 1000, 3),
        custom_id=custom_id, batch_id=batch_id,
    )



def classify_evidence(
    evidence_pack: dict,
    config: Config,
    output_dir: Path,
    *,
    mode: str | None = None,
    resume: bool = False,
    client: OpenRouterClient | None = None,
) -> dict:
    """Run judges/adjudicator or return pending batch state. Caller authorizes spend."""
    from nativa.config import apply_judge_panel
    config = apply_judge_panel(config)
    rubric = load_rubric_spec(config.gate_set)
    template = load_prompt_template(config.prompt_template)
    panel = load_judge_panel(config.judge_panel)
    extractor = load_evidence_extractor(config.evidence_extractor)
    policy = load_adjudication_policy(config.adjudication_policy)
    aggregation = load_aggregation_policy(config.aggregation_policy)
    policies = extension_policies(config)
    evidence_pack = apply_subject_metadata_policies(evidence_pack, policies)
    mode = mode or config.execution_mode
    client = client or OpenRouterClient()
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(output_dir / "evidence.json", evidence_pack)
    manifest_path = output_dir / "run_manifest.json"
    key = cache_key(evidence_pack, config, mode)
    started_at = _now()
    if resume:
        manifest = _load_json(manifest_path)
        verdict = _load_json(output_dir / "verdict.json")
        if manifest and verdict and manifest.get("cache_key") == key and manifest.get("status") == "completed":
            return {
                "status": "completed", "cache_hit": True, "verdict": verdict,
                "total_cost_usd": manifest.get("total_cost_usd", 0),
                "metrics_path": str(output_dir / "metrics.json"),
                "manifest_path": str(manifest_path),
            }

    calls: list[dict] = []
    normalization_repairs: list[dict] = []
    completions: dict[str, Completion] = {}
    for role, model in (("judge_a", config.judge_a_model), ("judge_b", config.judge_b_model)):
        executed = _execute_role(
            client=client,
            mode=mode,
            role=role,
            model=model,
            messages=judge_messages(evidence_pack, role, model, rubric, template),
            schema_name="judge-answers.schema.json",
            temperature=config.temperature,
            output_dir=output_dir,
            resume=resume,
            panel=panel,
            rubric=rubric,
        )
        if executed is None:
            _write_manifest_and_metrics(
                output_dir=output_dir, pack=evidence_pack, config=config, mode=mode,
                key=key, started_at=started_at, status="partial", calls=calls,
                judge_a=completions.get("judge_a").document if "judge_a" in completions else None,
                judge_b=completions.get("judge_b").document if "judge_b" in completions else None,
                pending_role=role,
            )
            return {"status": "pending_batch", "pending_role": role, "total_cost_usd": sum(float(c.get("cost_usd") or 0) for c in calls)}
        completion, call = executed
        repairs = validate_answers(completion.document, evidence_pack, rubric=rubric)
        normalization_repairs.extend({"role": role, **repair} for repair in repairs)
        _write_json(output_dir / f"{role}.json", completion.document)
        completions[role] = completion
        calls.append(call)

    disputes = compare_judges(completions["judge_a"].document, completions["judge_b"].document, rubric, policy)
    adjudication = None
    if disputes and aggregation.adjudicator_scope != "none":
        executed = _execute_role(
            client=client,
            mode=mode,
            role="adjudicator",
            model=config.adjudicator_model,
            messages=adjudicator_messages(
                evidence_pack,
                disputes,
                completions["judge_a"].document,
                completions["judge_b"].document,
                config.adjudicator_model,
                rubric,
                template,
            ),
            schema_name="adjudication.schema.json",
            temperature=config.temperature,
            output_dir=output_dir,
            resume=resume,
            panel=panel,
            rubric=rubric,
        )
        if executed is None:
            _write_manifest_and_metrics(
                output_dir=output_dir, pack=evidence_pack, config=config, mode=mode,
                key=key, started_at=started_at, status="partial", calls=calls,
                judge_a=completions["judge_a"].document,
                judge_b=completions["judge_b"].document,
                disputes=disputes, pending_role="adjudicator",
            )
            return {"status": "pending_batch", "pending_role": "adjudicator", "disputes": disputes, "total_cost_usd": sum(float(c.get("cost_usd") or 0) for c in calls)}
        completion, call = executed
        completion.document["disputes"] = disputes
        repairs = validate_answers(completion.document, evidence_pack, adjudication=True, rubric=rubric)
        normalization_repairs.extend({"role": "adjudicator", **repair} for repair in repairs)
        _write_json(output_dir / "adjudicator.json", completion.document)
        adjudication = completion.document
        calls.append(call)

    verdict = build_verdict(
        evidence_pack,
        completions["judge_a"].document,
        completions["judge_b"].document,
        adjudication,
        disputes,
        rules=load_rule_set(config.rule_set),
        judge_panel=config.judge_panel,
        rubric=rubric,
        template=template,
        panel=panel,
        extractor=extractor,
        policy=policy,
        aggregation=aggregation,
        policies=policies,
    )
    _validate_schema(verdict, "verdict.schema.json")
    _write_json(output_dir / "verdict.json", verdict)
    (output_dir / "report.md").write_text(render_report(verdict, evidence_pack, policies), encoding="utf-8")
    _write_json(output_dir / "normalization.json", {"repairs": normalization_repairs, "repair_count": len(normalization_repairs)})
    total_cost = round(sum(float(call.get("cost_usd") or 0) for call in calls), 8)
    _write_manifest_and_metrics(
        output_dir=output_dir, pack=evidence_pack, config=config, mode=mode,
        key=key, started_at=started_at, status="completed", calls=calls,
        judge_a=completions["judge_a"].document,
        judge_b=completions["judge_b"].document,
        adjudication=adjudication, disputes=disputes, verdict=verdict,
        normalization_repairs=normalization_repairs,
    )
    if total_cost > config.max_cost_per_repository_usd:
        raise JudgeValidationError(
            f"repository cost USD {total_cost:.4f} exceeded cap USD {config.max_cost_per_repository_usd:.2f}"
        )
    return {
        "status": "completed", "cache_hit": False, "verdict": verdict,
        "total_cost_usd": total_cost, "disputes": disputes,
        "metrics_path": str(output_dir / "metrics.json"),
        "manifest_path": str(manifest_path),
    }
