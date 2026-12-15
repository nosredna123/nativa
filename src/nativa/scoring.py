"""Deterministic scoring from rubric answers.

Weights and thresholds are rubric v1 initial hypotheses for benchmark calibration.
"""

from collections.abc import Mapping

from nativa.models import RubricAnswer
from nativa.rubric import DIMENSIONS, FAMILY_QUESTIONS

FAMILY_PROFILES: dict[str, dict[str, float]] = {
    "agentic": {
        "orchestration": 0.35,
        "tool_use": 0.20,
        "observability_provenance": 0.15,
        "adaptivity": 0.15,
        "context_memory": 0.15,
    },
    "rag_centric": {
        "knowledge_integration": 0.45,
        "observability_provenance": 0.20,
        "governance": 0.20,
        "orchestration": 0.15,
    },
    "tool_heavy": {
        "tool_use": 0.45,
        "orchestration": 0.25,
        "observability_provenance": 0.20,
        "governance": 0.10,
    },
    "governance_critical": {
        "governance": 0.45,
        "observability_provenance": 0.25,
        "knowledge_integration": 0.15,
        "orchestration": 0.15,
    },
    "memory_intensive": {
        "context_memory": 0.45,
        "governance": 0.20,
        "observability_provenance": 0.20,
        "orchestration": 0.15,
    },
    "workflow_centric": {
        "orchestration": 0.35,
        "context_memory": 0.25,
        "governance": 0.20,
        "adaptivity": 0.20,
    },
}


def _strength(answers: Mapping[str, RubricAnswer], question_id: str) -> int | None:
    answer = answers.get(question_id)
    return None if answer is None else answer.strength


def dimension_scores(
    answers: Mapping[str, RubricAnswer],
) -> dict[str, dict[str, float | None]]:
    """Return normalized dimension score and coverage for each dimension."""
    result: dict[str, dict[str, float | None]] = {}
    for dimension, question_ids in DIMENSIONS.items():
        known = [
            strength
            for question_id in question_ids
            if (strength := _strength(answers, question_id)) is not None
        ]
        result[dimension] = {
            "score": (sum(known) / (3 * len(known))) if known else None,
            "coverage": len(known) / len(question_ids),
        }
    return result


def paradigm(answers: Mapping[str, RubricAnswer]) -> str:
    """Compute the initial rubric v1 paradigm verdict."""
    gate = {f"GATE-{index:02d}": _strength(answers, f"GATE-{index:02d}") for index in range(1, 9)}
    if gate["GATE-01"] == 0:
        return "traditional"
    # Unknown dynamic/integration evidence prevents proving LLM-native, but it
    # does not erase proven runtime dependence. Only foundational unknowns, or
    # a whole gate pair unknown, are insufficient evidence.
    if gate["GATE-01"] is None or gate["GATE-02"] is None:
        return "insufficient_evidence"
    if gate["GATE-03"] is None and gate["GATE-04"] is None:
        return "insufficient_evidence"
    if gate["GATE-05"] is None and gate["GATE-06"] is None:
        return "insufficient_evidence"

    dimensions = dimension_scores(answers)
    runtime_core = (gate["GATE-01"] or 0) >= 2
    main_dependence = (gate["GATE-02"] or 0) >= 2
    dynamic_control = max(gate["GATE-03"] or 0, gate["GATE-04"] or 0) >= 2
    deep_integration = max(gate["GATE-05"] or 0, gate["GATE-06"] or 0) >= 2 or max(
        dimensions[name]["score"] or 0
        for name in ("knowledge_integration", "tool_use", "context_memory")
    ) >= 0.67
    deterministic_core = (gate["GATE-07"] or 0) >= 2
    optional_support = (gate["GATE-08"] or 0) >= 2

    if runtime_core and dynamic_control and deep_integration:
        if deterministic_core and optional_support:
            return "borderline"
        return "llm_native"
    if main_dependence and not dynamic_control:
        return "llm_based"
    if optional_support or deterministic_core:
        return "llm_augmented"
    return "borderline"


def family_scores(answers: Mapping[str, RubricAnswer]) -> dict[str, float]:
    """Compute family scores as 70% dimension profile + 30% dominance."""
    dimensions = dimension_scores(answers)
    scores: dict[str, float] = {}
    for family, profile in FAMILY_PROFILES.items():
        profile_score = sum(
            weight * (dimensions[dimension]["score"] or 0)
            for dimension, weight in profile.items()
        )
        dominance = _strength(answers, FAMILY_QUESTIONS[family]) or 0
        scores[family] = 0.70 * profile_score + 0.30 * (dominance / 3)
    return scores
