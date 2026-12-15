"""Declarative, versioned NATIVA rule sets.

Rule sets parameterize deterministic interpretation only. They do not redefine
rubric question meaning; custom gate questions require a new gate-set/rubric
version and new judge answers.
"""

from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

RULE_SET_SCHEMA_VERSION = "1.0"
REFERENCE_CONFIGURATION = "nativa-reference-v1"
GATE_SET_NAME = "gate-set-maia-v1"


@dataclass(frozen=True)
class RuleSet:
    name: str = "balanced"
    version: str = "1.0"
    source: str = "builtin"
    runtime_min_strength: int = 2
    main_dependence_min_strength: int = 2
    dynamic_min_strength: int = 2
    dynamic_mode: str = "any"  # any | all | gate03 | gate04
    integration_min_strength: int = 2
    integration_mode: str = "any"  # any | all | gate05 | gate06
    integration_dimension_min_score: float = 0.67
    unknown_policy: str = "balanced"  # strict | balanced | lenient
    counterevidence_min_strength: int = 2
    counterevidence_policy: str = "both_block"  # both_block | either_block | ignore
    dimension_weights: dict[str, float] = field(default_factory=dict)
    family_profile_weights: dict[str, dict[str, float]] = field(default_factory=dict)
    family_profile_weight: float = 0.70
    family_dominance_weight: float = 0.30
    family_primary_min_score: float = 0.67
    family_primary_alt_min_score: float = 0.60
    family_primary_alt_min_margin: float = 0.20
    family_secondary_min_score: float = 0.55
    family_secondary_max_gap: float = 0.12
    family_min_dominance: int = 2
    family_label_mode: str = "legacy"  # legacy | rank_threshold
    family_diffuse_min_score: float = 0.40
    family_diffuse_max_gap: float = 0.05
    trait_min_score: float = 0.55
    confidence_coverage_weight: float = 0.55
    confidence_agreement_weight: float = 0.30
    confidence_answer_weight: float = 0.15

    def validate(self) -> "RuleSet":
        for name in (
            "runtime_min_strength", "main_dependence_min_strength",
            "dynamic_min_strength", "integration_min_strength",
            "counterevidence_min_strength", "family_min_dominance",
        ):
            value = getattr(self, name)
            if not isinstance(value, int) or not 0 <= value <= 3:
                raise ValueError(f"{name} must be an integer from 0 to 3")
        if self.dynamic_mode not in {"any", "all", "gate03", "gate04"}:
            raise ValueError("dynamic_mode must be any, all, gate03, or gate04")
        if self.integration_mode not in {"any", "all", "gate05", "gate06"}:
            raise ValueError("integration_mode must be any, all, gate05, or gate06")
        if self.unknown_policy not in {"strict", "balanced", "lenient"}:
            raise ValueError("unknown_policy must be strict, balanced, or lenient")
        if self.counterevidence_policy not in {"both_block", "either_block", "ignore"}:
            raise ValueError("counterevidence_policy must be both_block, either_block, or ignore")
        if self.family_label_mode not in {"legacy", "rank_threshold"}:
            raise ValueError("family_label_mode must be legacy or rank_threshold")
        for name in (
            "integration_dimension_min_score", "family_profile_weight",
            "family_dominance_weight", "family_primary_min_score",
            "family_primary_alt_min_score", "family_primary_alt_min_margin",
            "family_secondary_min_score", "family_secondary_max_gap",
            "family_diffuse_min_score", "family_diffuse_max_gap",
            "trait_min_score", "confidence_coverage_weight",
            "confidence_agreement_weight", "confidence_answer_weight",
        ):
            value = getattr(self, name)
            if not isinstance(value, (int, float)) or not 0 <= float(value) <= 1:
                raise ValueError(f"{name} must be a number from 0 to 1")
        if abs(self.family_profile_weight + self.family_dominance_weight - 1.0) > 1e-9:
            raise ValueError("family profile and dominance weights must sum to 1")
        return self

    def to_dict(self) -> dict[str, Any]:
        return {"schema_version": RULE_SET_SCHEMA_VERSION, **asdict(self)}

    @property
    def hash(self) -> str:
        payload = json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))
        return "sha256:" + hashlib.sha256(payload.encode()).hexdigest()

    def provenance(self) -> dict[str, str]:
        return {
            "reference_configuration": REFERENCE_CONFIGURATION,
            "gate_set": GATE_SET_NAME,
            "rule_set_name": self.name,
            "rule_set_version": self.version,
            "rule_set_source": self.source,
            "rule_set_hash": self.hash,
        }


_BALANCED_V1_1 = RuleSet(
    name="balanced", version="1.1", family_label_mode="rank_threshold",
    family_primary_min_score=0.40, family_primary_alt_min_score=0.40,
    family_primary_alt_min_margin=0.0, family_secondary_min_score=0.35,
    family_secondary_max_gap=0.12, family_min_dominance=2,
)

PRESETS: dict[str, RuleSet] = {
    # Default alias: latest balanced rule set. Saved verdicts record exact
    # version/hash, so promoting the alias does not rewrite provenance.
    "balanced": _BALANCED_V1_1,
    "balanced-v1.1": _BALANCED_V1_1,
    "balanced-v1.0": RuleSet(),
    "strict": RuleSet(
        name="strict", dynamic_min_strength=3, integration_min_strength=3,
        integration_dimension_min_score=0.80, unknown_policy="strict",
        counterevidence_policy="either_block", family_primary_min_score=0.75,
        family_primary_alt_min_score=0.70, family_primary_alt_min_margin=0.25,
        family_secondary_min_score=0.65, family_secondary_max_gap=0.08,
        trait_min_score=0.67,
    ),
    "lenient": RuleSet(
        name="lenient", dynamic_min_strength=1, integration_min_strength=1,
        integration_dimension_min_score=0.55, unknown_policy="lenient",
        counterevidence_policy="ignore", family_primary_min_score=0.55,
        family_primary_alt_min_score=0.50, family_primary_alt_min_margin=0.10,
        family_secondary_min_score=0.45, family_secondary_max_gap=0.18,
        trait_min_score=0.45,
    ),
}


def _from_mapping(data: dict[str, Any], source: str) -> RuleSet:
    payload = dict(data.get("rule_set", data))
    payload.pop("schema_version", None)
    payload.setdefault("source", source)
    unknown = set(payload) - set(RuleSet.__dataclass_fields__)
    if unknown:
        raise ValueError(f"unknown rule-set fields: {', '.join(sorted(unknown))}")
    return RuleSet(**payload).validate()


def load_rule_set(value: str | Path | None = None) -> RuleSet:
    """Load a builtin preset name or a TOML/JSON rule-set file."""
    if value is None:
        return PRESETS["balanced"]
    text = str(value)
    if text in PRESETS:
        return PRESETS[text]
    path = Path(text)
    if not path.exists():
        raise ValueError(f"unknown rule set or missing file: {value}")
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw) if path.suffix.lower() == ".json" else tomllib.loads(raw)
    return _from_mapping(data, str(path))
