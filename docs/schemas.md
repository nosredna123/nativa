# NATIVA JSON Schemas

Draft v1, JSON Schema 2020-12. These schemas define the deterministic contracts between pipeline stages. They are intentionally strict (`additionalProperties: false`) so silent field drift fails validation.

| Schema | Producer | Consumer |
|---|---|---|
| `schemas/input.schema.json` | User | CLI validation |
| `schemas/evidence.schema.json` | Deterministic preprocessing | Judges, validator, report |
| `schemas/judge-answers.schema.json` | Judge A / Judge B | Comparison, scoring |
| `schemas/adjudication.schema.json` | Deterministic comparison + adjudicator | Scoring |
| `schemas/verdict.schema.json` | Deterministic scoring | Report, summary, benchmark |
| `schemas/run-manifest.schema.json` | CLI runtime | Cache/resume, audit, cost accounting |
| `schemas/summary.schema.json` | Batch runner | User, benchmark |
| `schemas/metrics.schema.json` | Metrics builder | Analysis, benchmark |
| `schemas/error.schema.json` | Any stage | Batch runner, user |
| `schemas/rule-set.schema.json` | User / builtin preset | Deterministic scoring, rescore, compare-rules |

## Semantic validation beyond JSON Schema

JSON Schema cannot express every NATIVA rule. Deterministic code must also verify:

1. Judge answers contain each of the 38 rubric question IDs exactly once.
2. Every cited evidence/counterevidence ID exists in the evidence pack.
3. Positive strength is capped by evidence tier: metadata/README alone cannot justify strength 2–3 on gate/family questions.
4. `unknown` answers have `strength: null`; `absent` answers have `strength: 0`.
5. Evidence permalinks, when present, use the analyzed commit SHA.
6. Verdict family labels are official only for `llm_native`; otherwise families are traits/none.
7. Benchmark labels never appear in input, evidence, prompts, or judge outputs.
8. Manifest total cost equals the sum of completed LLM call costs within rounding tolerance.
9. Cache key includes repository URL, commit SHA, subject path, rubric/prompt/scoring versions, model IDs, execution mode, rule-set hash, judge-panel identity, prompt-template hash, and relevant config hash.

## Versioning

`schema_version` is the contract version, independent from rubric, prompt, and scoring versions recorded in the run manifest. Breaking field changes require a new schema version; prior verdicts remain interpretable under their recorded versions.
