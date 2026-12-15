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
