"""Deterministic scoring from rubric answers.

Weights and thresholds are rubric v1 initial hypotheses for benchmark calibration.
"""

from collections.abc import Mapping

from nativa.models import RubricAnswer
from nativa.rubric import DIMENSIONS, FAMILY_QUESTIONS
from nativa.rules import PRESETS, RuleSet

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
    answers: Mapping[str, RubricAnswer], rules: RuleSet | None = None,
) -> dict[str, dict[str, float | None]]:
    """Return normalized dimension score and coverage for each dimension."""
    rules = rules or PRESETS["balanced"]
    result: dict[str, dict[str, float | None]] = {}
    for dimension, question_ids in DIMENSIONS.items():
        known = []
        total_weight = 0.0
        known_weight = 0.0
        for question_id in question_ids:
            weight = float(rules.dimension_weights.get(question_id, 1.0))
            total_weight += weight
            strength = _strength(answers, question_id)
            if strength is not None:
                known.append((strength, weight))
                known_weight += weight
        result[dimension] = {
            "score": (sum(strength * weight for strength, weight in known) / (3 * known_weight)) if known else None,
            "coverage": known_weight / total_weight if total_weight else 0.0,
        }
    return result


def _pair_passes(first: int | None, second: int | None, minimum: int, mode: str) -> bool:
    values = {"first": first or 0, "second": second or 0}
    if mode == "all":
        return values["first"] >= minimum and values["second"] >= minimum
    if mode in {"gate03", "gate05"}:
        return values["first"] >= minimum
    if mode in {"gate04", "gate06"}:
        return values["second"] >= minimum
    return max(values.values()) >= minimum


def paradigm(answers: Mapping[str, RubricAnswer], rules: RuleSet | None = None) -> str:
    """Compute paradigm verdict under a declarative rule set."""
    rules = rules or PRESETS["balanced"]
    gate = {f"GATE-{index:02d}": _strength(answers, f"GATE-{index:02d}") for index in range(1, 9)}
    if gate["GATE-01"] == 0:
        return "traditional"
    if rules.unknown_policy == "strict" and any(gate[f"GATE-{i:02d}"] is None for i in range(1, 7)):
        return "insufficient_evidence"
    if gate["GATE-01"] is None or gate["GATE-02"] is None:
        return "insufficient_evidence"
    if rules.unknown_policy != "lenient":
        if gate["GATE-03"] is None and gate["GATE-04"] is None:
            return "insufficient_evidence"
        if gate["GATE-05"] is None and gate["GATE-06"] is None:
            return "insufficient_evidence"

    dimensions = dimension_scores(answers, rules)
    runtime_core = (gate["GATE-01"] or 0) >= rules.runtime_min_strength
    main_dependence = (gate["GATE-02"] or 0) >= rules.main_dependence_min_strength
    dynamic_control = _pair_passes(gate["GATE-03"], gate["GATE-04"], rules.dynamic_min_strength, rules.dynamic_mode)
    deep_integration = _pair_passes(gate["GATE-05"], gate["GATE-06"], rules.integration_min_strength, rules.integration_mode) or max(
        dimensions[name]["score"] or 0
        for name in ("knowledge_integration", "tool_use", "context_memory")
    ) >= rules.integration_dimension_min_score
    deterministic_core = (gate["GATE-07"] or 0) >= rules.counterevidence_min_strength
    optional_support = (gate["GATE-08"] or 0) >= rules.counterevidence_min_strength

    if runtime_core and dynamic_control and deep_integration:
        if rules.counterevidence_policy == "both_block" and deterministic_core and optional_support:
            return "borderline"
        if rules.counterevidence_policy == "either_block" and (deterministic_core or optional_support):
            return "borderline"
        return "llm_native"
    if main_dependence and not dynamic_control:
        return "llm_based"
    if optional_support or deterministic_core:
        return "llm_augmented"
    return "borderline"


def family_scores(answers: Mapping[str, RubricAnswer], rules: RuleSet | None = None) -> dict[str, float]:
    """Compute family scores from rule-set profile/dominance weights."""
    rules = rules or PRESETS["balanced"]
    dimensions = dimension_scores(answers, rules)
    scores: dict[str, float] = {}
    for family, default_profile in FAMILY_PROFILES.items():
        profile = rules.family_profile_weights.get(family, default_profile)
        profile_score = sum(
            weight * (dimensions[dimension]["score"] or 0)
            for dimension, weight in profile.items()
        )
        dominance = _strength(answers, FAMILY_QUESTIONS[family]) or 0
        scores[family] = rules.family_profile_weight * profile_score + rules.family_dominance_weight * (dominance / 3)
    return scores
