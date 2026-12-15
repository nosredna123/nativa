import json
from pathlib import Path

import pytest

from nativa.config import Config
from nativa.judges import JudgeValidationError, classify_evidence, compare_judges, normalize_answers, validate_answers
from nativa.openrouter import OpenRouterClient, provider_safe_schema, request_body
from nativa.prompts import rubric_questions
from nativa.rubric import QUESTION_IDS


def evidence_pack() -> dict:
    return {
        "schema_version": "1.0",
        "repository": {"id": "demo", "url": "https://github.com/owner/demo", "commit_sha": "a" * 40},
        "components": [{"id": "component-1", "kind": "backend", "paths": ["backend"]}],
        "evidence": [
            {
                "id": "E001", "tier": "runtime_code", "kind": "code_excerpt",
                "path": "backend/app.py", "start_line": 1, "end_line": 3,
                "excerpt": "agent.invoke()", "content_hash": "sha256:" + "b" * 64,
                "signals": ["llm_call"], "polarity": "supporting", "redacted": False,
            }
        ],
        "coverage": {"files_inventoried": 1, "files_selected": 1, "estimated_tokens": 10},
    }


def judge_document(role: str, model: str, gate_strength: int = 3) -> dict:
    answers = []
    for question_id in QUESTION_IDS:
        strength = gate_strength if question_id in {"GATE-01", "GATE-02", "GATE-03", "GATE-06"} else 0
        answers.append(
            {
                "question_id": question_id,
                "status": "present" if strength else "absent",
                "strength": strength,
                "evidence_ids": ["E001"] if strength else [],
                "counterevidence_ids": [],
                "confidence": 0.9,
                "rationale": "Evidence supports this answer.",
            }
        )
    return {
        "schema_version": "1.0", "repository_id": "demo", "commit_sha": "a" * 40,
        "rubric_version": "1.0", "judge_role": role, "model_id": model, "answers": answers,
    }


def test_rubric_questions_extracted() -> None:
    assert set(rubric_questions()) == set(QUESTION_IDS)


def test_validate_answers_rejects_unknown_citation() -> None:
    document = judge_document("judge_a", "model-a")
    document["answers"][0]["evidence_ids"] = ["E999"]
    with pytest.raises(JudgeValidationError, match="unknown evidence"):
        validate_answers(document, evidence_pack())


def test_compare_judges_finds_gate_conflict() -> None:
    disputes = compare_judges(
        judge_document("judge_a", "model-a", 3),
        judge_document("judge_b", "model-b", 1),
    )
    assert disputes
    assert all(dispute["reason"] == "gate_conflict" for dispute in disputes)


def test_sync_classify_with_fake_transport(tmp_path: Path) -> None:
    calls = []

    def transport(method: str, path: str, payload: dict | None) -> dict:
        calls.append((method, path, payload))
        assert payload is not None
        role = "judge_a" if "kimi" in payload["model"] else "judge_b"
        document = judge_document(role, payload["model"])
        return {
            "id": "gen-1", "provider": "Fake",
            "choices": [{"message": {"content": json.dumps(document)}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 10, "cost": 0.01},
        }

    result = classify_evidence(
        evidence_pack(), Config(), tmp_path / "demo", mode="sync",
        client=OpenRouterClient(transport=transport),
    )
    assert result["status"] == "completed"
    assert result["verdict"]["paradigm"] == "llm_native"
    assert len(calls) == 2
    assert (tmp_path / "demo" / "verdict.json").exists()
    assert (tmp_path / "demo" / "metrics.json").exists()
    assert (tmp_path / "demo" / "run_manifest.json").exists()
    for role in ("judge_a", "judge_b"):
        call_dir = tmp_path / "demo" / "calls" / role
        assert (call_dir / "request.json").exists()
        assert (call_dir / "prompt.md").exists()
        response = json.loads((call_dir / "response.json").read_text())
        assert response["answers"][0]["rationale"]
        assert (call_dir / "raw_response.json").exists()
    metrics = json.loads((tmp_path / "demo" / "metrics.json").read_text())
    assert metrics["comparison"]["exact_match_rate"] == 1.0
    assert metrics["call_totals"]["call_count"] == 2
    manifest = json.loads((tmp_path / "demo" / "run_manifest.json").read_text())
    assert manifest["llm_calls"][0]["artifacts"]["prompt"] == "calls/judge_a/prompt.md"


def test_batch_submit_then_resume_poll(tmp_path: Path) -> None:
    state = {"polls": 0}

    def transport(method: str, path: str, payload: dict | None) -> dict:
        if method == "POST" and path == "/batches":
            assert payload is not None
            assert list(payload)[:3] == ["endpoint", "model", "provider"]
            return {"id": "batch-" + payload["model"].split("/")[0]}
        state["polls"] += 1
        role = "judge_a" if "moonshotai" in path else "judge_b"
        model = "moonshotai/kimi-k3.1-pro:batch" if role == "judge_a" else "anthropic/claude-sonnet-5.5:batch"
        document = judge_document(role, model)
        return {
            "status": "completed",
            "results": [
                {
                    "custom_id": f"demo-{role}",
                    "response": {"body": {
                        "id": "gen-1", "provider": "Fake",
                        "choices": [{"message": {"content": json.dumps(document)}}],
                        "usage": {"cost": 0.01},
                    }},
                }
            ],
        }

    client = OpenRouterClient(transport=transport)
    first = classify_evidence(evidence_pack(), Config(), tmp_path / "demo", mode="batch", client=client)
    assert first["status"] == "pending_batch"
    second = classify_evidence(
        evidence_pack(), Config(), tmp_path / "demo", mode="batch", resume=True, client=client
    )
    assert second["status"] == "pending_batch"  # judge B submitted after judge A completed
    third = classify_evidence(
        evidence_pack(), Config(), tmp_path / "demo", mode="batch", resume=True, client=client
    )
    assert third["status"] == "completed"


def test_provider_schema_removes_conditional_constraints() -> None:
    body = request_body("model", [], "judge-answers.schema.json", 0.0)
    schema = body["response_format"]["json_schema"]["schema"]
    text = json.dumps(schema)
    for keyword in ('"allOf"', '"if"', '"then"', '"pattern"', '"uniqueItems"', '"const"'):
        assert keyword not in text
    assert schema["properties"]["schema_version"]["enum"] == ["1.0"]
    assert provider_safe_schema({"const": None}) == {"enum": [None]}


def test_official_provider_routing() -> None:
    for model, provider in (
        ("moonshotai/kimi-k3.1-pro", "moonshotai"),
        ("anthropic/claude-sonnet-5.5", "anthropic"),
        ("openai/gpt-6.1-sol", "openai"),
    ):
        routing = request_body(model, [], "judge-answers.schema.json", 0.0)["provider"]
        assert routing["only"] == [provider]
        assert routing["allow_fallbacks"] is False
        assert routing["max_price"] == {"prompt": 2.5, "completion": 12.5}
        assert "quantizations" not in routing


def test_temperature_omitted_for_official_anthropic_openai() -> None:
    assert "temperature" in request_body("moonshotai/kimi-k3.1-pro", [], "judge-answers.schema.json", 0.0)
    assert "temperature" not in request_body("anthropic/claude-sonnet-5.5", [], "judge-answers.schema.json", 0.0)
    assert "temperature" not in request_body("openai/gpt-6.1-sol", [], "adjudication.schema.json", 0.0)


def test_normalize_status_from_strength_records_repair() -> None:
    document = judge_document("judge_b", "model-b")
    answer = document["answers"][0]
    answer.update({"status": "absent", "strength": 1, "evidence_ids": ["E001"]})
    repairs = normalize_answers(document)
    assert answer["status"] == "present"
    assert repairs[0]["rule"] == "status_from_strength"


def test_provider_schema_requires_every_object_property() -> None:
    body = request_body("openai/gpt-6.1-sol", [], "adjudication.schema.json", 0.0)
    schema = body["response_format"]["json_schema"]["schema"]
    disputes = schema["properties"]["disputes"]["items"]
    assert set(disputes["required"]) == set(disputes["properties"])


def test_uncited_absent_positive_strength_normalizes_to_zero() -> None:
    document = {"answers": [{"question_id": "GOV-03", "status": "absent", "strength": 1,
                             "evidence_ids": []}]}
    repairs = normalize_answers(document)
    assert document["answers"][0]["strength"] == 0
    assert document["answers"][0]["status"] == "absent"
    assert repairs[0]["rule"] == "uncited_absent_strength_to_zero"
