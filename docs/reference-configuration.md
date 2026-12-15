# NATIVA Reference Configuration and Extension Points

Status: design and initial complete parameterized implementation, 2026-12-15. This document defines how NATIVA can
serve both as a reproducible reference implementation for LLM-native
architecture classification and as an extensible toolkit that other
scientists can adapt in future work.

## 1. Purpose

NATIVA is not only a classifier with one fixed opinion. It is a research
instrument for operationalizing software-architecture taxonomies, starting
with Maia et al.'s LLM-native paradigm.

The scientific value comes from two properties held together:

1. **A standard reference configuration** that future work can reuse,
   cite, and compare against.
2. **Explicit extension points** where other scientists can propose
   alternative gate sets, rule sets, prompts, judge models, evidence
   extractors, or adjudication policies and measure the effect of each
   change.

Customization must never silently change the meaning of a verdict. Every
verdict is bound to the exact configuration that produced it.

## 2. Reference configuration

The reference configuration is a frozen, versioned, citable baseline. A
reference verdict means: this repository commit, analyzed with this
evidence extractor, these gate/dimension/family questions, these prompts,
these judge models, this adjudication policy, and these deterministic
rules, produced this classification.

The reference configuration contains:

| Layer | Reference content | Why it is frozen |
|---|---|---|
| Corpus input | Public GitHub repository URL plus exact commit SHA | Prevents moving-target analysis |
| Evidence extraction | Deterministic inventory, signal detection, cited excerpts, counterevidence, secret redaction, token budget | Makes the stochastic step auditable |
| Rubric | 38 questions: 8 paradigm gates, 24 dimension questions, 6 family-dominance questions | Fixes question meaning for comparability |
| Gate set | GATE-01..GATE-08 semantics from rubric v1 | Preserves paradigm interpretation |
| Prompts | Versioned judge and adjudicator prompt templates | Prompt wording is part of the method |
| Judge panel | Judge A, Judge B, and adjudicator model/provider/mode settings | Model identity affects answers and cost |
| Adjudication policy | Material-dispute triggers and targeted adjudication | Controls when a third model may change answers |
| Rule set | Deterministic paradigm, dimension, family, confidence, borderline, and insufficient-evidence logic | Converts answers into verdicts reproducibly |
| Metrics/provenance | Evidence, answer, comparison, call, cost, latency, and verdict metrics plus exact call artifacts | Enables post-hoc analysis and replication |

Reference names should be stable and explicit, for example:

```text
nativa-reference-v1
rubric-v1
gate-set-maia-v1
prompt-judge-v2
rules-balanced-v1
judge-panel-openrouter-batch-v1
```

A future reference release may supersede `nativa-reference-v1`, but it must
not mutate it. Corrections create a new version.

## 3. Extension points

Other scientists may customize NATIVA at several layers. The layers differ
in cost, comparability, and whether existing judge answers can be reused.

| Customization | Example | Reuse existing answers? | Comparability note |
|---|---|---:|---|
| Rule set only | Strict, balanced, or lenient thresholds; different unknown handling; different family margins | Yes | Same evidence and answers, different deterministic interpretation |
| Gate logic only | Require GATE-03 AND GATE-04; treat counterevidence as blocking vs confidence-reducing | Yes, if gate questions unchanged | Same gate meanings, different combination logic |
| Dimension/family weights | Emphasize governance or memory in family profiles | Yes | Same answers, different profile scoring |
| Prompt wording | Alternative instructions, examples, language, evidence formatting | No | New stochastic answers are required |
| Judge models/providers | Different model families, local models, sync vs batch, temperature, reasoning effort | No | New stochastic answers and cost profile |
| Adjudication policy | Adjudicate all disagreements, only gate conflicts, or use three independent judges | Sometimes | Depends whether adjudicator answers already exist |
| Evidence extractor | AST-based extraction, whole-digest baseline, different token budget, metadata ablation | No | Judges see different evidence |
| Gate questions | Add human-approval gate, remove planning gate, split tool-use gate | No | New rubric/gate set; verdicts are not directly comparable to reference |
| Dimension/family taxonomy | Add security dimension, split agentic family, domain-specific families | No | New operationalization of the taxonomy |

The key rule is simple:

```text
Change deterministic interpretation  -> rescore existing answers.
Change what judges see or who judges -> run judges again.
Change question meaning              -> new rubric/gate-set version.
```

## 4. Gate sets and rule sets

### 4.1 Gate questions are versioned semantics

In the reference rubric, gate questions have fixed meanings:

- GATE-01: runtime LLM invocation.
- GATE-02: main behavior depends on LLM inference.
- GATE-03: LLM output dynamically influences control flow.
- GATE-04: LLM reasoning supports planning, decomposition, delegation, or
  iterative problem solving.
- GATE-05: LLM reasoning is integrated with contextual knowledge, retrieval,
  memory, or observations.
- GATE-06: LLM selects, parameterizes, or sequences tools/APIs/services.
- GATE-07: substantial deterministic core remains if the LLM is removed.
- GATE-08: LLM is mainly optional/supporting in a deterministic workflow.

A user rule set may change how these answers are combined. It may not
silently redefine GATE-03 to mean something else. Redefinition requires a
new gate set with a new name, version, and hash.

### 4.2 Rule sets are deterministic interpretation

A rule set is data, not arbitrary code. It should be schema-validated
TOML or JSON containing thresholds and policies such as:

- minimum runtime/core-dependence strengths;
- dynamic-control requirement: GATE-03, GATE-04, either, or both;
- deep-integration requirement: GATE-05, GATE-06, either, or both;
- unknown handling: strict insufficient evidence, balanced downgrade,
  lenient borderline/native-candidate;
- counterevidence effect: block, downgrade, or confidence penalty;
- dimension question weights and coverage requirements;
- family profile weights, primary/secondary thresholds, and margins;
- borderline distance and confidence penalties.

Built-in presets should include at least:

- `strict`: conservative native classification; unknowns block stronger
  claims; counterevidence downgrades aggressively.
- `balanced`: reference interpretation.
- `lenient`: exploratory interpretation; weaker dynamic/integration
  evidence may still produce borderline or native-candidate outcomes.

Presets are convenience names for versioned rule-set files. They are not
mutable hidden constants.

### 4.3 Custom gate sets are advanced operationalizations

A scientist may propose a wholly custom gate set, for example adding
gates for human approval, multi-agent delegation, runtime adaptation, or
safety-critical governance. NATIVA should support this as an advanced
extension, with three requirements:

1. The gate set has its own name, version, authorship/source, and hash.
2. Judge answers are collected for the custom questions.
3. Reports state that custom-gate verdicts are not directly comparable to
   reference-gate verdicts unless a mapping/comparison study is provided.

This protects the reference baseline while allowing taxonomy evolution.

## 5. Prompts and judge panels

Prompts and judge models are part of the experimental configuration, not
implementation details.

A judge-panel configuration should record:

- role: Judge A, Judge B, adjudicator, or additional judges;
- model identifier and provider routing policy;
- execution mode: sync, batch, local, or other;
- temperature and reasoning effort when supported;
- structured-output schema and provider-safe transform version;
- prompt template name, version, and hash;
- evidence-pack hash and rubric/gate-set hash;
- token usage, reasoning tokens, latency, cost, generation identifiers, and
  raw provider response artifact when available.

Changing prompts or judge models creates a new answer set. NATIVA should
make it easy to compare answer sets on the same evidence packs: agreement,
unknown rate, citation validity, dispute rate, adjudication rate, verdict
changes, cost, and latency.

## 6. Verdict provenance fingerprint

Every verdict, manifest, report, and summary row should carry a
configuration fingerprint sufficient to reproduce or challenge the result:

```text
repository URL + commit SHA
evidence extractor version + evidence pack hash
rubric version + gate-set name/version/hash
prompt template version/hash
judge panel configuration hash
adjudication policy version/hash
rule-set name/version/hash
NATIVA code version
metrics schema version
```

The fingerprint does not need to be one opaque string only. Human-readable
fields should remain available, with hashes used for exact identity and
cache keys.

Cache identity must follow the same principle. A cached verdict may be
reused only when every layer that can change the verdict is identical.
Rule-only changes may reuse judge answers but must produce a new verdict
identity.

## 7. CLI shape

The design implies commands such as:

```bash
nativa classify repos.json --reference nativa-reference-v1 --out verdicts/
nativa classify repos.json --rules rules/strict.toml --out verdicts-strict/
nativa rescore verdicts/ --rules rules/lenient.toml --out verdicts-lenient/
nativa compare-rules verdicts/ --rules strict,balanced,lenient
nativa classify repos.json --gate-set gate-sets/my-gates.toml --out verdicts-custom/
nativa classify repos.json --judge-panel panels/local-models.toml --out verdicts-local/
nativa benchmark verdicts/ --labels labels.json
```

Exact command names may evolve, but the separation should remain:
classification collects evidence and answers; rescoring changes only
deterministic interpretation; benchmarking compares configurations against
labels and controls.

## 8. Paper framing

For a paper, NATIVA can be presented as an extensible toolkit and
reference implementation for evidence-based operationalization of
LLM-native software architecture taxonomy.

Suggested contribution claims:

1. A reference operationalization of Maia et al.'s paradigm, dimensions,
   and families into auditable gate, dimension, and family questions.
2. An evidence-first pipeline: deterministic evidence extraction,
   stochastic LLM judgment over cited evidence, deterministic scoring.
3. A multi-judge protocol with independent judges, material-dispute
   detection, targeted adjudication, citation validation, and extensive
   metrics/call artifacts.
4. A configuration/provenance model that binds every verdict to exact
   repository, evidence, gate-set, prompt, judge-panel, adjudication, and
   rule-set versions.
5. Extension points that let the scientific community propose and compare
   alternative operationalizations without losing the reference baseline.
6. Empirical evaluation on a target corpus plus external controls,
   including ablations for evidence, metadata, judge count, prompts,
   models, gate logic, and rule thresholds.

The paper should avoid claiming that the reference thresholds are the
taxonomy itself. They are one explicit, testable operationalization.

## 9. Risks and guardrails

- **Fragmentation:** many custom configurations can make results hard to
  compare. Guardrail: reference baseline, explicit fingerprints, and
  benchmark reports by configuration.
- **Threshold tuning to desired labels:** users may tune rules until a
  repository receives a preferred verdict. Guardrail: rule sets are
  published, hashed, and reported beside verdicts; benchmark labels remain
  separate from classifier inputs.
- **Prompt/model drift:** provider routing or model updates can change
  answers. Guardrail: pin model/provider settings where possible and
  record actual provider, usage, cost, and raw responses.
- **False precision:** scores can look exact while evidence is incomplete.
  Guardrail: unknown answers, coverage, counterevidence, borderline and
  insufficient-evidence outcomes remain first-class.
- **Arbitrary code in rule sets:** executable rules would harm safety and
  reproducibility. Guardrail: declarative schema-validated rule/gate
  specifications; code extensions use normal Python packaging and review.

## 10. Implementation sequence

Recommended order:

1. Extract current deterministic thresholds into a versioned balanced rule
   set without changing pilot verdicts.
2. Add rule-set schema, loader, hash, manifest/verdict provenance fields,
   and `rescore`/`compare-rules` commands.
3. Add strict and lenient presets and sensitivity reports on saved pilot
   answers.
4. Extract prompt templates and judge-panel settings into named,
   hashed configurations.
5. Add gate-set specification files for the reference gates, then custom
   gate-set support.
6. Add benchmark comparison across configurations: reference vs rule
   variants, prompt variants, judge panels, evidence ablations, and custom
   gate sets.

The first implementation step should preserve current behavior exactly.
Parameterization is successful only if the reference configuration
reproduces the calibrated pilot verdicts before any new option is used.


## 11. Implemented parameterization

The repository now implements declarative, hashed specification objects for:

- rule sets (`strict`, `balanced`, `lenient`, or TOML/JSON files);
- rubric/gate sets, including custom question text, additional questions,
  and semantic gate-role mapping;
- prompt templates for judges and adjudicator;
- judge panels, including models, mode, temperature, reasoning effort,
  token cap, provider price guard/fallback policy, and adjudication policy;
- evidence extractors, including token budgets, caps, radii, bonuses, and
  penalties;
- adjudication policies, including dispute thresholds and unknown-family
  handling;
- aggregation policies, including merge strategy, judge weights, unknown
  handling, adjudicator scope, and confidence strategy.

CLI flags expose each layer: `--rules`, `--gate-set`, `--prompt-template`,
`--judge-panel`, `--evidence-extractor`, `--adjudication-policy`, and
`--aggregation-policy`.
Verdicts and manifests record the name, version, source, and hash of every
layer. Rule-only changes can use `rescore`/`compare-rules`; gate, prompt,
panel, extractor, or adjudication changes create new answer/configuration
identities.


## 12. Pluggable extension policies with reference defaults

NATIVA keeps a reference implementation for every layer, while each layer is
pluggable for future research. Additional named/versioned/hashed policies cover
classification subject, taxonomy, evidence expansion, confidence calibration,
metadata inclusion, abstention, cost/latency, report rendering, benchmark
design, and reproducibility. Reference defaults preserve current behavior;
custom policies are explicit experimental variants and are recorded in verdict
and manifest provenance and in the cache key.
