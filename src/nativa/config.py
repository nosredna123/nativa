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
    gate_set: str = "gate-set-maia-v1"
    prompt_template: str = "prompt-judge-v2"
    evidence_extractor: str = "evidence-extractor-reference-v1"
    adjudication_policy: str = "material-disputes-v1"
    aggregation_policy: str = "material-dispute-conservative-merge-v1"
    reproducibility_policy: str = "pinned-provenance-v1"
    benchmark_policy: str = "reference-benchmark-v1"
    report_policy: str = "markdown-evidence-report-v1"
    cost_latency_policy: str = "batch-cost-optimized-v1"
    abstention_policy: str = "no-abstention-reference-v1"
    metadata_policy: str = "all-evidence-tiers-v1"
    confidence_policy: str = "inherit-rule-weights-v1"
    evidence_expansion_policy: str = "no-expansion-reference-v1"
    taxonomy_policy: str = "maia-llm-native-taxonomy-v1"
    subject_policy: str = "whole-repository-v1"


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
        gate_set=str(classification.get("gate_set", Config.gate_set)),
        prompt_template=str(classification.get("prompt_template", Config.prompt_template)),
        evidence_extractor=str(analysis.get("evidence_extractor", Config.evidence_extractor)),
        adjudication_policy=str(classification.get("adjudication_policy", Config.adjudication_policy)),
        aggregation_policy=str(classification.get("aggregation_policy", Config.aggregation_policy)),
        reproducibility_policy=str(classification.get("reproducibility_policy", Config.reproducibility_policy)),
        benchmark_policy=str(classification.get("benchmark_policy", Config.benchmark_policy)),
        report_policy=str(classification.get("report_policy", Config.report_policy)),
        cost_latency_policy=str(classification.get("cost_latency_policy", Config.cost_latency_policy)),
        abstention_policy=str(classification.get("abstention_policy", Config.abstention_policy)),
        metadata_policy=str(classification.get("metadata_policy", Config.metadata_policy)),
        confidence_policy=str(classification.get("confidence_policy", Config.confidence_policy)),
        evidence_expansion_policy=str(classification.get("evidence_expansion_policy", Config.evidence_expansion_policy)),
        taxonomy_policy=str(classification.get("taxonomy_policy", Config.taxonomy_policy)),
        subject_policy=str(classification.get("subject_policy", Config.subject_policy)),
    )


def apply_judge_panel(config: Config) -> Config:
    """Apply a named/file judge panel over legacy model fields."""
    from dataclasses import replace
    from nativa.specs import load_judge_panel
    panel = load_judge_panel(config.judge_panel)
    if panel.source == "builtin" and panel.name == "judge-panel-openrouter-batch-v1":
        return config
    return replace(
        config,
        judge_a_model=panel.judge_a_model,
        judge_b_model=panel.judge_b_model,
        adjudicator_model=panel.adjudicator_model,
        execution_mode=panel.execution_mode,
        temperature=panel.temperature,
        adjudication_policy=panel.adjudication_policy,
    )
