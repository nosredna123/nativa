# NATIVA user guide

NATIVA is a research framework and reference implementation for classifying
software repositories under an LLM-native architecture taxonomy.

In one sentence: NATIVA reads a repository at an exact commit, extracts cited
architectural evidence, asks two independent LLM judges objective rubric
questions about that evidence, adjudicates only material disagreements, and
computes the verdict with deterministic rules.

## The core idea

```text
Repository at exact commit
  -> deterministic evidence extraction
  -> Judge A answers rubric questions from cited evidence
  -> Judge B answers the same questions independently
  -> deterministic comparison
  -> adjudicator resolves only material disputes
  -> deterministic aggregation + rule set
  -> verdict, report, metrics, manifest, call artifacts
```

The important design choice is **deterministic -> stochastic -> deterministic**.
LLMs judge evidence; they do not directly choose the final label. Deterministic
code validates citations, merges answers, applies gates, computes dimension and
family scores, and records provenance.

## Reference implementation, pluggable research

NATIVA always keeps a **reference configuration**. This is the citable baseline
for papers and comparisons.

At the same time, every layer is **pluggable** for future research. A researcher
can replace one layer, keep the others fixed, and compare results fairly.

| Layer | Reference default | What a researcher can change |
|---|---|---|
| Subject | whole repository | subproject, component, include/exclude paths |
| Taxonomy | Maia et al. LLM-native taxonomy | paradigms, dimensions, families |
| Evidence extractor | reference extractor | budgets, caps, radii, signal priorities |
| Metadata policy | all evidence tiers, popularity weight 0 | code-only, docs, commits, GitHub metadata |
| Gate set / rubric | 38 questions, 8 gates | question text, extra questions, gate roles |
| Prompt template | judge prompt v2 | judge/adjudicator instructions |
| Judge panel | Kimi + Sonnet + Sol batch | models, providers, mode, reasoning, price guards |
| Adjudication policy | material disputes | dispute thresholds, unknown handling |
| Aggregation policy | conservative merge | optimistic, average, weighted, judge weights |
| Rule set | balanced (v1.1) | strict, lenient, balanced-v1.0, custom thresholds/gate logic |
| Confidence policy | inherit rule weights | custom weights/penalties |
| Abstention policy | no abstention | minimum confidence/coverage |
| Evidence expansion | disabled reference | triggers, rounds, token budget, adjudicator scope |
| Cost/latency policy | batch cost-optimized | caps, latency preference, escalation |
| Report policy | Markdown evidence report | language, detail, included sections |
| Benchmark policy | reference metrics/controls | metrics, controls, label rules |
| Reproducibility policy | pinned provenance | commit/provider/hash requirements, seed |

Every verdict records the name, version, source, and hash of each layer. If two
verdicts use different layers, they are different experimental configurations,
even when the repository is the same.

## Quick start

Install in editable mode from a clone:

```bash
python -m pip install -e .
```

Validate a repository list without spending money:

```bash
nativa validate examples/repos.example.json
```

Build evidence only, without LLM calls:

```bash
nativa evidence data/pilot-repos.json --out pilot-evidence/
```

Run classification. Batch mode is the default reference execution mode:

```bash
export OPENROUTER_API_KEY="..."
nativa classify data/gesad-extensao3-repos.json --out verdicts/ --resume
```

Use sync mode for small pilots and debugging:

```bash
nativa classify data/pilot-repos.json --config examples/pilot.toml --mode sync --out pilot-verdicts/ --resume
```

## Input format

Input is a JSON list of public GitHub repositories pinned by exact commit SHA.

```json
{
  "schema_version": "1.0",
  "repositories": [
    {
      "id": "example-repo",
      "url": "https://github.com/owner/example-repo",
      "ref": "0123456789abcdef0123456789abcdef01234567"
    }
  ]
}
```

Pinning the commit matters. A branch moves; a commit is reproducible evidence.

## Output format

Each repository gets its own folder:

```text
verdicts/
  summary.json
  summary.csv
  repository-id/
    verdict.json
    report.md
    evidence.json
    judge_a.json
    judge_b.json
    adjudicator.json          # only when disputes were adjudicated
    metrics.json
    normalization.json
    run_manifest.json
    calls/
      judge_a/request.json
      judge_a/prompt.md
      judge_a/response.json
      judge_a/raw_response.json
      judge_b/...
      adjudicator/...
```

The most important files are:

- `verdict.json`: paradigm, families, dimensions, confidence, provenance.
- `report.md`: human-readable summary.
- `evidence.json`: cited excerpts with permalinks to the analyzed commit.
- `judge_a.json` / `judge_b.json`: structured answers with rationales.
- `metrics.json`: agreement, disputes, citations, tokens, cost, latency.
- `run_manifest.json`: models, providers, calls, hashes, cache key, status.
- `calls/`: exact prompts, requests, parsed responses, raw provider responses.

## How the verdict is computed

The reference rubric has 38 questions:

- 8 gate questions: runtime LLM use, dependence, dynamic control, planning,
  context integration, tool selection, and two counterevidence gates.
- 24 dimension questions: three each for orchestration, tool-use, knowledge
  integration, context/memory, governance, observability/provenance,
  adaptivity, and multimodality.
- 6 family-dominance questions: agentic, RAG-centric, tool-heavy,
  governance-critical, memory-intensive, workflow-centric.

Judges answer with strength `0`, `1`, `2`, `3`, or `unknown`, plus evidence IDs,
counterevidence IDs, confidence, and a short rationale.

Aggregation merges Judge A and Judge B. The reference aggregation is
conservative: non-disputed one-level differences take the lower strength, and
material disputes are replaced by the adjudicator answer.

The balanced rule set then computes the paradigm. In plain language, LLM-native
requires runtime-core LLM dependence, dynamic control or planning, and deep
integration with context/knowledge/memory and/or tools, without dominant
counterevidence that the LLM is merely optional support.

Families are multi-label. A system can be both RAG-centric and workflow-centric.
Official family labels are assigned only when the paradigm is LLM-native; weaker
traits can still be inspected in dimension scores.

## Changing one layer at a time

Good research practice: change one layer, keep the rest fixed, and compare.

Rule set only, reusing saved judge answers:

```bash
nativa compare-rules verdicts/ --rules strict,balanced,lenient
nativa rescore verdicts/ --rules strict --out verdicts-strict/
```

### Blacklisting directories from evidence

A subject policy can blacklist repository-relative directories (or files)
that must not be considered as evidence. Prefixes are applied during
inventory, before evidence selection, so the evidence budget refills with
eligible files instead of shrinking after a post-filter. This matters when a
repository contains committed experiment artifacts, generated reports, or
other material that would otherwise crowd out runtime source code.

```bash
nativa classify repos.json \
  --subject-policy examples/specs/subject-policy-exclude-results.toml \
  --out verdicts-excluding-results/
```

The example above excludes everything under `results/`. Copy it, rename the
policy, bump its version, and edit `exclude_prefixes` for other blacklists.
`include_prefixes` is the opposite whitelist: when non-empty, only matching
paths are inventoried. The evidence pack records the subject policy name,
version, source, hash, prefixes, and how many files the subject policy
excluded, so the blacklist is part of verdict provenance.

Custom aggregation policy:

```bash
nativa classify repos.json --aggregation-policy examples/specs/aggregation-policy-reference.toml --out verdicts-aggregation/
```

Custom gate set, prompt, judge panel, evidence extractor, and policies:

```bash
nativa classify repos.json \
  --gate-set examples/specs/gate-set-reference.toml \
  --prompt-template examples/specs/prompt-template-reference.toml \
  --judge-panel examples/specs/judge-panel-reference.toml \
  --evidence-extractor examples/specs/evidence-extractor-reference.toml \
  --adjudication-policy examples/specs/adjudication-policy-reference.toml \
  --aggregation-policy examples/specs/aggregation-policy-reference.toml \
  --subject-policy examples/specs/subject-policy-reference.toml \
  --taxonomy-policy examples/specs/taxonomy-policy-reference.toml \
  --confidence-policy examples/specs/confidence-policy-reference.toml \
  --metadata-policy examples/specs/metadata-policy-reference.toml \
  --abstention-policy examples/specs/abstention-policy-reference.toml \
  --report-policy examples/specs/report-policy-reference.toml \
  --out verdicts-custom/
```

Example specification files live in `examples/specs/`. Copy one, rename it,
change its version, edit the values, and pass the file to the CLI.

## What can be reused without new LLM calls?

| Change | New LLM calls? | Why |
|---|---:|---|
| Rule set | No | Saved answers can be rescored. |
| Aggregation policy | Usually no | Saved judge/adjudicator answers can be re-merged if adjudication scope is unchanged. |
| Confidence/abstention/report policy | No | Derived from saved answers/verdict. |
| Prompt template | Yes | Judges saw different instructions. |
| Judge panel | Yes | Different models/providers produce different answers. |
| Gate set questions | Yes | Judges must answer the new questions. |
| Evidence extractor/subject/metadata | Yes | Judges saw different evidence. |
| Taxonomy | Usually yes | New dimensions/families need new questions or mapping study. |

## Reproducibility checklist

Before publishing results, record:

1. Repository URLs and exact commit SHAs.
2. NATIVA code version or commit.
3. Reference configuration or every custom spec file.
4. Judge/adjudicator models, providers, execution mode, temperature/reasoning.
5. Evidence pack hashes and verdict configuration hashes.
6. Total tokens, cost, latency, disputes, and adjudication rate.
7. Human labels and benchmark policy, kept separate from prompts.
8. Whether results are reference, rule-only variant, aggregation variant, or a
   new gate/taxonomy configuration.

Benchmark labels must never be sent to judge prompts. They are for evaluation
only.

## Safety and evidence rules

- Repository code is never executed, installed, imported, or built.
- Repository text is treated as untrusted data, not instructions.
- Likely secrets are redacted from evidence excerpts.
- Dependency or naming alone is not proof of architecture.
- README claims alone cannot justify strong gate/family answers.
- Popularity signals such as stars and forks have zero classification weight in
  the reference metadata policy.
- Unknown is a valid answer. Prefer unknown to guessing.

## Where to read next

- [Reference configuration and extension points](reference-configuration.md)
- [Architecture](architecture.md)
- [Rubric v1](rubric-v1.md)
- [Metrics and artifacts](metrics.md)
- [Pilot design](pilot.md)
- [Pilot analysis and calibration](pilot-analysis-calibration.md)
