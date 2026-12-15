from nativa.models import RubricAnswer
from nativa.rubric import QUESTION_IDS
from nativa.scoring import dimension_scores, family_scores, paradigm


def answers(**strengths: int) -> dict[str, RubricAnswer]:
    return {
        question_id: RubricAnswer(question_id, strengths.get(question_id, 0), confidence=0.9)
        for question_id in QUESTION_IDS
    }


def test_rubric_has_38_questions() -> None:
    assert len(QUESTION_IDS) == 38
    assert len(set(QUESTION_IDS)) == 38


def test_llm_native_gate() -> None:
    result = paradigm(
        answers(**{"GATE-01": 3, "GATE-02": 3, "GATE-03": 3, "GATE-06": 3})
    )
    assert result == "llm_native"


def test_llm_based_without_dynamic_control() -> None:
    result = paradigm(answers(**{"GATE-01": 3, "GATE-02": 3, "GATE-05": 2}))
    assert result == "llm_based"


def test_dimension_and_family_scores() -> None:
    data = answers(**{"ORCH-01": 3, "ORCH-02": 2, "ORCH-03": 3, "FAM-AGENTIC": 3})
    assert dimension_scores(data)["orchestration"]["score"] == 8 / 9
    assert family_scores(data)["agentic"] > 0.5



def test_unknown_dynamic_gate_does_not_erase_llm_based() -> None:
    answers = {
        "GATE-01": RubricAnswer("GATE-01", 3, 0.9, ("E001",)),
        "GATE-02": RubricAnswer("GATE-02", 3, 0.9, ("E001",)),
        "GATE-03": RubricAnswer("GATE-03", None, 0.5),
        "GATE-04": RubricAnswer("GATE-04", 0, 0.9),
        "GATE-05": RubricAnswer("GATE-05", 3, 0.9, ("E001",)),
        "GATE-06": RubricAnswer("GATE-06", 1, 0.9, ("E001",)),
        "GATE-07": RubricAnswer("GATE-07", 0, 0.9),
        "GATE-08": RubricAnswer("GATE-08", 0, 0.9),
    }
    assert paradigm(answers) == "llm_based"


def test_rule_presets_change_gate_logic() -> None:
    from nativa.rules import load_rule_set

    data = answers(**{"GATE-01": 3, "GATE-02": 3, "GATE-03": 2, "GATE-06": 2})
    assert paradigm(data, load_rule_set("balanced")) == "llm_native"
    assert paradigm(data, load_rule_set("strict")) == "llm_based"
    assert paradigm(data, load_rule_set("lenient")) == "llm_native"


def test_rule_set_hash_and_provenance() -> None:
    from nativa.rules import load_rule_set

    rules = load_rule_set("balanced")
    assert rules.hash.startswith("sha256:")
    assert rules.provenance()["rule_set_name"] == "balanced"
    assert rules.provenance()["gate_set"] == "gate-set-maia-v1"
    assert rules.version == "1.1"
    assert load_rule_set("balanced-v1.1").hash == rules.hash
    legacy = load_rule_set("balanced-v1.0")
    assert legacy.version == "1.0" and legacy.family_label_mode == "legacy"
    assert legacy.hash != rules.hash


def test_parameterized_specs_load_and_hash() -> None:
    from nativa.specs import (
        load_adjudication_policy, load_evidence_extractor, load_judge_panel,
        load_prompt_template, load_rubric_spec,
    )

    rubric = load_rubric_spec()
    assert len(rubric.question_ids) == 38
    assert rubric.gate_roles["dynamic"] == "GATE-03"
    for loader in (
        load_prompt_template, load_judge_panel,
        load_evidence_extractor, load_adjudication_policy,
    ):
        assert loader().hash.startswith("sha256:")
