# NATIVA

**Native Architecture Taxonomy Identification, Verdict and Assessment**

*An evidence-based classifier for LLM-native software architectures.*

NATIVA classifies GitHub repository systems under Maia et al.'s LLM-native paradigm — traditional, LLM-augmented, LLM-based, or LLM-native — and, when applicable, identifies their non-exclusive LLM-native families: agentic, RAG-centric, tool-heavy, governance-critical, memory-intensive, and workflow-centric.

## Design principle

```text
Deterministic preprocessing
→ stochastic LLM judgment over cited evidence
→ deterministic scoring and verdict computation
```

Repository code is never executed. NATIVA builds a commit-pinned, cited evidence pack; two independent LLM judges answer a fixed 38-question rubric; deterministic code validates citations, compares answers, triggers targeted adjudication on important disagreement, and computes the final verdict.

## Status

Design phase with initial CLI scaffold. The MVP is a local Python CLI monolith:

```bash
nativa validate repos.json
nativa classify repos.json --out verdicts/
nativa classify repos.json --out verdicts/ --resume
nativa benchmark verdicts/ --labels labels.json
```

Default execution is all-batch through OpenRouter:

- Judge A: `moonshotai/kimi-k3.1-pro:batch`
- Judge B: `anthropic/claude-sonnet-5.5:batch`
- Adjudicator: `openai/gpt-6.1-sol:batch`

Estimated average cost for the initial 14-repository corpus is about **USD 0.16 per repository** including 20% contingency, subject to pilot validation and current provider prices.

## Documents

- [Architecture](docs/architecture.md)
- [Rubric v1](docs/rubric-v1.md)
- [GESAD Extensão 3 exploratory analysis](docs/gesad-extensao3-exploratory-analysis.md)
- [Example configuration](examples/classifier.example.toml)
- [Example repository list](examples/repos.example.json)
- [Initial target corpus manifest](data/gesad-extensao3-repos.json)

## Next steps

1. Implement repository acquisition, inventory, and evidence-pack generation.
2. Implement OpenRouter batch judge/adjudicator execution with cache/resume.
3. Pilot on SmartFlow, Bulicoso, and RevisAI.
4. Run the 14-repository target corpus and calibrate against human labels and external controls.
