"""Two-judge execution, validation, comparison, adjudication, and verdict assembly."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator

from nativa.config import Config
from nativa.models import RubricAnswer
from nativa.openrouter import Completion, OpenRouterClient, request_body
from nativa.prompts import PROMPT_VERSION, RUBRIC_VERSION, adjudicator_messages, judge_messages
from nativa.rubric import QUESTION_IDS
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


def validate_answers(document: dict, evidence_pack: dict, *, adjudication: bool = False) -> None:
    _validate_schema(document, "adjudication.schema.json" if adjudication else "judge-answers.schema.json")
    answers = document["final_answers"] if adjudication else document["answers"]
    ids = [answer["question_id"] for answer in answers]
    if not adjudication and Counter(ids) != Counter(QUESTION_IDS):
        raise JudgeValidationError("judge must answer each of the 38 questions exactly once")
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
            answer["question_id"].startswith("GATE-") or answer["question_id"].startswith("FAM-")
        ):
            tiers = {evidence_by_id[evidence_id]["tier"] for evidence_id in answer["evidence_ids"]}
            if tiers and tiers <= WEAK_TIERS:
                raise JudgeValidationError(
                    f"{answer['question_id']} strength {strength} lacks runtime evidence"
                )


def compare_judges(judge_a: dict, judge_b: dict) -> list[dict]:
    a_by_id = {answer["question_id"]: answer for answer in judge_a["answers"]}
    b_by_id = {answer["question_id"]: answer for answer in judge_b["answers"]}
    disputes = []
    for question_id in QUESTION_IDS:
        a, b = a_by_id[question_id], b_by_id[question_id]
        reason = None
        if question_id.startswith("GATE-") and a["strength"] != b["strength"]:
            reason = "gate_conflict"
        elif a["strength"] is None or b["strength"] is None:
            if a["strength"] != b["strength"]:
                reason = "unknown_key"
        elif abs(a["strength"] - b["strength"]) > 1:
            reason = "strength_gap"
        elif min(a["confidence"], b["confidence"]) < 0.45 and a["strength"] != b["strength"]:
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


def merge_answers(judge_a: dict, judge_b: dict, adjudication: dict | None) -> dict[str, RubricAnswer]:
    a_by_id = {answer["question_id"]: answer for answer in judge_a["answers"]}
    b_by_id = {answer["question_id"]: answer for answer in judge_b["answers"]}
    final = {}
    if adjudication:
        final = {answer["question_id"]: answer for answer in adjudication["final_answers"]}
    merged: dict[str, RubricAnswer] = {}
    for question_id in QUESTION_IDS:
        if question_id in final:
            chosen = final[question_id]
        else:
            a, b = a_by_id[question_id], b_by_id[question_id]
            if a["strength"] is None:
                chosen = b
            elif b["strength"] is None:
                chosen = a
            else:
                # Conservative deterministic merge for non-disputed one-level gaps.
                chosen = a if a["strength"] <= b["strength"] else b
        merged[question_id] = RubricAnswer(
            question_id=question_id,
            strength=chosen["strength"],
            confidence=float(chosen["confidence"]),
            evidence_ids=tuple(chosen["evidence_ids"]),
            counterevidence_ids=tuple(chosen["counterevidence_ids"]),
            rationale=chosen["rationale"],
        )
    return merged


def build_verdict(
    evidence_pack: dict,
    judge_a: dict,
    judge_b: dict,
    adjudication: dict | None,
    disputes: list[dict],
) -> dict:
    answers = merge_answers(judge_a, judge_b, adjudication)
    paradigm_value = paradigm(answers)
    dimensions = dimension_scores(answers)
    families = family_scores(answers)
    dominance = {
        "agentic": answers["FAM-AGENTIC"].strength or 0,
        "rag_centric": answers["FAM-RAG"].strength or 0,
        "tool_heavy": answers["FAM-TOOL"].strength or 0,
        "governance_critical": answers["FAM-GOVERNANCE"].strength or 0,
        "memory_intensive": answers["FAM-MEMORY"].strength or 0,
        "workflow_centric": answers["FAM-WORKFLOW"].strength or 0,
    }
    ranked = sorted(families.items(), key=lambda item: item[1], reverse=True)
    family_entries = []
    primary_assigned = False
    for family, score in ranked:
        label = "none"
        if paradigm_value == "llm_native" and dominance[family] >= 2:
            if not primary_assigned and score >= 0.67:
                label = "primary"
                primary_assigned = True
            elif score >= 0.55 or (ranked and ranked[0][1] - score <= 0.12):
                label = "secondary"
        family_entries.append(
            {"family": family, "score": round(score, 4), "dominance_strength": dominance[family], "label": label}
        )
    known = [answer for answer in answers.values() if answer.strength is not None]
    coverage = len(known) / len(answers)
    agreement = 1 - (len(disputes) / len(QUESTION_IDS))
    confidence = round(max(0.0, min(1.0, 0.55 * coverage + 0.30 * agreement + 0.15 * (
        sum(answer.confidence for answer in known) / len(known) if known else 0
    ))), 4)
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
        "cross_cutting_traits": [
            trait
            for trait, dimension in (
                ("multimodality", "multimodality"),
                ("self_adaptation", "adaptivity"),
            )
            if (dimensions[dimension]["score"] or 0) >= 0.55
        ],
        "key_evidence_ids": key_evidence,
        "counterevidence_ids": counter,
        "unknown_question_ids": [qid for qid, answer in answers.items() if answer.strength is None],
        "judge_agreement": round(agreement, 4),
        "adjudicated_question_ids": [dispute["question_id"] for dispute in disputes] if adjudication else [],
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
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def _write_json(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _load_json(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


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
) -> Completion | None:
    result_path = output_dir / f"{role}.json"
    state_path = output_dir / f"{role}.batch-state.json"
    if resume and result_path.exists():
        document = _load_json(result_path)
        assert document is not None
        return Completion(document, None, {}, None, None)
    body = request_body(model, messages, schema_name, temperature)
    custom_id = f"{output_dir.name}-{role}"[:64]
    if mode == "sync":
        sync_model = model.removesuffix(":batch")
        body["model"] = sync_model
        completion = client.sync(body)
    elif mode == "batch":
        state = _load_json(state_path) if resume else None
        if state and state.get("model") == model:
            completion = client.poll_batch(state["batch_id"], custom_id)
            if completion is None:
                return None
        else:
            batch_id = client.submit_batch(model, custom_id, body)
            _write_json(state_path, {"batch_id": batch_id, "custom_id": custom_id, "model": model})
            return None
    else:
        raise ValueError("execution mode must be sync or batch")
    _write_json(result_path, completion.document)
    return completion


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
    mode = mode or config.execution_mode
    client = client or OpenRouterClient()
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_json(output_dir / "evidence.json", evidence_pack)
    manifest_path = output_dir / "run_manifest.json"
    key = cache_key(evidence_pack, config, mode)
    if resume:
        manifest = _load_json(manifest_path)
        verdict = _load_json(output_dir / "verdict.json")
        if manifest and verdict and manifest.get("cache_key") == key and manifest.get("status") == "completed":
            return {"status": "completed", "cache_hit": True, "verdict": verdict}

    calls: list[dict] = []
    completions: dict[str, Completion] = {}
    for role, model in (("judge_a", config.judge_a_model), ("judge_b", config.judge_b_model)):
        completion = _execute_role(
            client=client,
            mode=mode,
            role=role,
            model=model,
            messages=judge_messages(evidence_pack, role, model),
            schema_name="judge-answers.schema.json",
            temperature=config.temperature,
            output_dir=output_dir,
            resume=resume,
        )
        if completion is None:
            _write_json(manifest_path, {"cache_key": key, "status": "pending_batch", "mode": mode})
            return {"status": "pending_batch", "pending_role": role}
        validate_answers(completion.document, evidence_pack)
        completions[role] = completion
        calls.append({"role": role, "model_id": model, "cost_usd": completion.cost_usd, "usage": completion.usage})

    disputes = compare_judges(completions["judge_a"].document, completions["judge_b"].document)
    adjudication = None
    if disputes:
        completion = _execute_role(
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
            ),
            schema_name="adjudication.schema.json",
            temperature=config.temperature,
            output_dir=output_dir,
            resume=resume,
        )
        if completion is None:
            _write_json(manifest_path, {"cache_key": key, "status": "pending_batch", "mode": mode, "disputes": disputes})
            return {"status": "pending_batch", "pending_role": "adjudicator", "disputes": disputes}
        # Adjudicator must return disputes exactly as supplied.
        completion.document["disputes"] = disputes
        validate_answers(completion.document, evidence_pack, adjudication=True)
        _write_json(output_dir / "adjudicator.json", completion.document)
        adjudication = completion.document
        calls.append(
            {"role": "adjudicator", "model_id": config.adjudicator_model, "cost_usd": completion.cost_usd, "usage": completion.usage}
        )

    verdict = build_verdict(
        evidence_pack,
        completions["judge_a"].document,
        completions["judge_b"].document,
        adjudication,
        disputes,
    )
    _validate_schema(verdict, "verdict.schema.json")
    _write_json(output_dir / "verdict.json", verdict)
    total_cost = sum(call["cost_usd"] or 0 for call in calls)
    if total_cost > config.max_cost_per_repository_usd:
        raise JudgeValidationError(
            f"repository cost USD {total_cost:.4f} exceeded cap USD {config.max_cost_per_repository_usd:.2f}"
        )
    _write_json(
        manifest_path,
        {
            "cache_key": key,
            "status": "completed",
            "mode": mode,
            "rubric_version": RUBRIC_VERSION,
            "prompt_version": PROMPT_VERSION,
            "calls": calls,
            "total_cost_usd": total_cost,
            "disputes": disputes,
        },
    )
    return {"status": "completed", "cache_hit": False, "verdict": verdict, "total_cost_usd": total_cost}
