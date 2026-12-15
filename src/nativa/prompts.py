"""Versioned judge and adjudicator prompts."""

import hashlib
import json
import re
from pathlib import Path

PROMPT_VERSION = "judge-v2"
RUBRIC_VERSION = "1.0"


def rubric_questions() -> dict[str, str]:
    """Extract the 38 objective questions from the approved rubric document."""
    path = Path(__file__).resolve().parents[2] / "docs" / "rubric-v1.md"
    questions: dict[str, str] = {}
    pattern = re.compile(r"^\| ((?:GATE|ORCH|TOOL|KNOW|MEM|GOV|OBS|ADAPT|MULTI)-\d\d|FAM-[A-Z]+) \| (.+) \|$")
    for line in path.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line)
        if match:
            questions[match.group(1)] = match.group(2)
    if len(questions) != 38:
        raise ValueError(f"expected 38 rubric questions, found {len(questions)}")
    return questions


def judge_messages(evidence_pack: dict, role: str, model_id: str, rubric=None, template=None) -> list[dict]:
    from nativa.specs import PromptTemplate, RubricSpec
    rubric = rubric or RubricSpec().resolved()
    template = template or PromptTemplate()
    system = template.judge_system
    payload = {
        "repository_id": evidence_pack["repository"]["id"],
        "commit_sha": evidence_pack["repository"]["commit_sha"],
        "rubric_version": rubric.version,
        "gate_set": rubric.name,
        "prompt_template": template.name,
        "judge_role": role,
        "model_id": model_id,
        "questions": {qid: rubric.questions[qid] for qid in rubric.question_ids},
        "components": evidence_pack["components"],
        "coverage": evidence_pack["coverage"],
        "evidence": evidence_pack["evidence"],
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]


def adjudicator_messages(
    evidence_pack: dict,
    disputes: list[dict],
    judge_a: dict,
    judge_b: dict,
    model_id: str,
    rubric=None,
    template=None,
) -> list[dict]:
    from nativa.specs import PromptTemplate, RubricSpec
    rubric = rubric or RubricSpec().resolved()
    template = template or PromptTemplate()
    disputed_ids = {dispute["question_id"] for dispute in disputes}
    system = template.adjudicator_system
    payload = {
        "repository_id": evidence_pack["repository"]["id"],
        "commit_sha": evidence_pack["repository"]["commit_sha"],
        "rubric_version": rubric.version,
        "gate_set": rubric.name,
        "prompt_template": template.name,
        "model_id": model_id,
        "questions": {qid: rubric.questions[qid] for qid in disputed_ids},
        "disputes": disputes,
        "judge_a_answers": [a for a in judge_a["answers"] if a["question_id"] in disputed_ids],
        "judge_b_answers": [a for a in judge_b["answers"] if a["question_id"] in disputed_ids],
        "components": evidence_pack["components"],
        "coverage": evidence_pack["coverage"],
        "evidence": evidence_pack["evidence"],
    }
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]


def prompt_template_hash(rubric=None, template=None) -> str:
    """Hash rubric questions and prompt template, excluding evidence."""
    from nativa.specs import PromptTemplate, RubricSpec
    rubric = rubric or RubricSpec().resolved()
    template = template or PromptTemplate()
    payload = {"rubric": rubric.to_dict(), "template": template.to_dict()}
    return "sha256:" + hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
