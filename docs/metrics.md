# NATIVA metrics and call artifacts

NATIVA saves extensive metrics and metadata for every classification run so pilot and full-corpus results can be explored later without rerunning paid calls.

## Per-repository artifacts

```text
<repository-id>/
  evidence.json
  judge_a.json
  judge_b.json
  adjudicator.json              # only when disputes exist
  verdict.json
  metrics.json
  run_manifest.json
  calls/
    judge_a/
      request.json              # exact request body, endpoint, hashes; no API key
      prompt.md                 # exact messages sent to the LLM, by role
      response.json             # parsed structured response, including rationales
      raw_response.json         # raw provider response envelope
    judge_b/
      request.json
      prompt.md
      response.json
      raw_response.json
    adjudicator/               # only when disputes exist
      request.json
      prompt.md
      response.json
      raw_response.json
```

For batch mode, `request.json` also contains the exact batch payload. Request artifacts are written before the provider call, so a failed or pending call still leaves the exact prompt/request available for inspection. API keys and authorization headers are never written.

Each judge/adjudicator answer keeps its `rationale`, evidence IDs, counterevidence IDs, strength, status, and confidence in both `<role>.json` and `calls/<role>/response.json`.

## `metrics.json`

`metrics.json` contains:

- evidence-pack hash, repository/commit, components, coverage, missing areas;
- evidence counts by tier, kind, polarity, signal, top-level path, and extension;
- unique selected files, redacted excerpt count, excerpt character/line statistics;
- every LLM call record and call totals;
- per-judge answer distributions by status, strength, and rubric group;
- confidence statistics, unknown/positive/strong question IDs;
- citation and countercitation counts, unique cited evidence, cited tiers/signals/paths;
- rationale length statistics and document hashes;
- judge comparison: exact/within-one agreement, mean/max strength difference, confidence differences, citation Jaccard, gate/dimension/family agreement, dispute counts/reasons, and per-question comparison rows;
- adjudication counts and disputed question IDs;
- verdict paradigm/confidence, dimension scores/coverage, family scores/labels, traits, unknown/adjudicated counts, and verdict hash.

## `run_manifest.json`

The manifest records run/repository/commit identity, timestamps, NATIVA/rubric/prompt/scoring/metrics/Python/platform versions, full non-secret config and config hash, cache key/hit, execution mode, evidence hash/count/estimated tokens, disputes, pending role, verdict summary, total cost, and whether cost is known for every call.

Each `llm_calls[]` entry records role, requested/effective model, provider, execution mode, status, custom/batch/generation IDs, input/output/reasoning/total tokens, cost, full usage object, response metadata, start/finish timestamps, latency, request settings, prompt size/hash, response document hash, artifact paths, and whether the result was resumed from file.

## Batch summary

`classify` writes `summary.json` and `summary.csv` after every repository, including failures and pending batch work. Rows include paradigm, families, confidence, judge agreement, disputes, cost, token totals, latency, evidence size, cache hit, and paths to verdict/metrics/manifest/error artifacts. Summary totals aggregate cost, tokens, and latency across the batch.
