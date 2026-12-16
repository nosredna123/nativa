# NATIVA

**Native Architecture Taxonomy Identification, Verdict and Assessment**

*An evidence-based research framework and reference implementation for classifying LLM-native software architectures.*

NATIVA classifies GitHub repository systems under Maia et al.'s LLM-native paradigm — traditional, LLM-augmented, LLM-based, or LLM-native — and, when applicable, identifies their non-exclusive LLM-native families: agentic, RAG-centric, tool-heavy, governance-critical, memory-intensive, and workflow-centric.

## Design principle

```text
Deterministic preprocessing
→ stochastic LLM judgment over cited evidence
→ deterministic scoring and verdict computation
```

Repository code is never executed. NATIVA builds a commit-pinned, cited evidence pack; two independent LLM judges answer a fixed 38-question rubric; deterministic code validates citations, compares answers, triggers targeted adjudication on important disagreement, and computes the final verdict.

## Status

Working local Python CLI research framework. Start with the [user guide](docs/user-guide.md).

```bash
nativa validate repos.json
nativa classify repos.json --out verdicts/
nativa classify repos.json --out verdicts/ --resume
nativa benchmark verdicts/ --labels labels.json
nativa classify repos.json --rules strict --out verdicts-strict/
nativa rescore verdicts/ --rules lenient --out verdicts-lenient/
nativa compare-rules verdicts/ --rules strict,balanced,lenient
nativa classify repos.json --gate-set examples/specs/gate-set-reference.toml --prompt-template examples/specs/prompt-template-reference.toml --judge-panel examples/specs/judge-panel-reference.toml --evidence-extractor examples/specs/evidence-extractor-reference.toml --adjudication-policy examples/specs/adjudication-policy-reference.toml
```

Default execution is all-batch through OpenRouter:

- Judge A: `moonshotai/kimi-k3.1-pro:batch`
- Judge B: `anthropic/claude-sonnet-5.5:batch`
- Adjudicator: `openai/gpt-6.1-sol:batch`

Estimated average cost for the initial 14-repository corpus is about **USD 0.16 per repository** including 20% contingency, subject to pilot validation and current provider prices.

## Documents

- [User guide](docs/user-guide.md)
- [Architecture](docs/architecture.md)
- [Rubric v1](docs/rubric-v1.md)
- [Reference configuration and extension points](docs/reference-configuration.md)
- [Research roadmap](docs/research-roadmap.md)
- [Technical roadmap: refactors](docs/technical-roadmap-refactors.md)
- [GESAD Extensão 3 exploratory analysis](docs/gesad-extensao3-exploratory-analysis.md)
- [Example configuration](examples/classifier.example.toml)
- [Example repository list](examples/repos.example.json)
- [Initial target corpus manifest](data/gesad-extensao3-repos.json)

## Next steps

1. Complete the 14-repository reference batch run and commit all verdicts/results/data.
2. Calibrate against human labels and external controls.
