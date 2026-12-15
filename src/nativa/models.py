"""Small typed models used by the deterministic core."""

from dataclasses import dataclass


@dataclass(frozen=True)
class RubricAnswer:
    question_id: str
    strength: int | None
    confidence: float = 0.0
    evidence_ids: tuple[str, ...] = ()
    counterevidence_ids: tuple[str, ...] = ()
    rationale: str = ""
