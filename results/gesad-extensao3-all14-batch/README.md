# GESAD Extensao 3 all-14 batch results

Reference configuration: `nativa-reference-v1`, balanced rules, Maia gate set,
judge prompt v2, OpenRouter batch judge panel, reference evidence extractor,
material-disputes adjudication, conservative aggregation.

## Final distribution

- LLM-based: 8
- LLM-native: 4 (Bulicoso, SoFiA, Synapse, SmartFlow)
- Borderline: 1 (Uecencontra)
- Insufficient evidence: 1 (ExamForge)
- Primary families: none
- Secondary families: RAG-centric (Bulicoso, Synapse), tool-heavy (SoFiA)

## Execution and cost

All 14 repositories completed. Recorded successful-call usage was 874,373
input tokens, 189,044 output tokens, and 89,988 reasoning tokens. Batch
responses did not include per-call cost, so `cost_usd` is 0 in generated
metrics. OpenRouter key usage increased from USD 2.622328 before the all-14
batch work to USD 4.497111 after completion, a difference of USD 1.874783,
under the authorized USD 3.50 cap. This difference includes two failed
Judge A length-truncated batch responses preserved under each repository's
`calls/judge_a/failed_length_raw_response.json` where applicable.

## Adjudication check

The adjudicator was called for all 14 repositories. There were 41 material
disputes total, averaging 2.93 per repository out of 38 questions. This is
consistent with the sensitive reference material-dispute policy. A no-adjudicator
conservative-merge simulation changed paradigm in 3 of the first 13 completed
repositories, showing adjudication materially affects borderline/native/
insufficient decisions. Narrower adjudication policies are a benchmark ablation.

## Rule-set comparison on saved answers

- Strict: LLM-based 11, LLM-native 0, borderline 1, insufficient evidence 2.
- Balanced: LLM-based 8, LLM-native 4, borderline 1, insufficient evidence 1.
- Lenient: LLM-based 8, LLM-native 4, borderline 1, insufficient evidence 1.

## Contents

This directory preserves summary files and, per repository, evidence, judge
answers, adjudicator answers, verdict, report, metrics, manifest, batch states,
normalization records, and call artifacts including prompts, requests, parsed
responses, and raw responses.
