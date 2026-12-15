"""NATIVA configuration loading."""

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    judge_a_model: str = "moonshotai/kimi-k3.1-pro:batch"
    judge_b_model: str = "anthropic/claude-sonnet-5.5:batch"
    adjudicator_model: str = "openai/gpt-6.1-sol:batch"
    execution_mode: str = "batch"
    temperature: float = 0.0
    max_cost_per_repository_usd: float = 1.0
    max_batch_cost_usd: float = 15.0
    target_evidence_tokens: int = 40_000
    max_evidence_tokens: int = 60_000
    rule_set: str = "balanced"
    judge_panel: str = "judge-panel-openrouter-batch-v1"


def load_config(path: Path | None = None) -> Config:
    if path is None:
        return Config()
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    llm = data.get("llm", {})
    analysis = data.get("analysis", {})
    classification = data.get("classification", {})
    judges = llm.get("judge_models", [])
    return Config(
        judge_a_model=judges[0] if len(judges) > 0 else Config.judge_a_model,
        judge_b_model=judges[1] if len(judges) > 1 else Config.judge_b_model,
        adjudicator_model=llm.get("adjudicator_model", Config.adjudicator_model),
        execution_mode=llm.get("execution_mode", Config.execution_mode),
        temperature=float(llm.get("temperature", Config.temperature)),
        max_cost_per_repository_usd=float(
            llm.get("max_cost_per_repository_usd", Config.max_cost_per_repository_usd)
        ),
        max_batch_cost_usd=float(llm.get("max_batch_cost_usd", Config.max_batch_cost_usd)),
        target_evidence_tokens=int(
            analysis.get("target_evidence_tokens", Config.target_evidence_tokens)
        ),
        max_evidence_tokens=int(analysis.get("max_evidence_tokens", Config.max_evidence_tokens)),
        rule_set=str(classification.get("rule_set", analysis.get("rule_set", Config.rule_set))),
        judge_panel=str(llm.get("judge_panel", Config.judge_panel)),
    )
