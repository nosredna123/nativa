# Run 2026-12-15_2008 — GESAD all-14, current default (balanced v1.1)

Third fresh all-14 batch run, and the first using the current default configuration after PR #30 made builtin `balanced` resolve to balanced v1.1 (`balanced-v1.0` remains explicit). Base main `69e2f0edf21009c9d5f336016ecfc06805aafdc9`; no open PRs at start.

Fresh Kimi/Sonnet/Sol batch judge/adjudicator answers on the same pinned evidence packs as `2026-12-15_1732_gesad-extensao3_all14_reference-v1_balanced`, isolating judge stochasticity (evidence, commits, prompts, gates, and paradigm rules unchanged; balanced v1.1 changed family-rank labeling only). Cap USD 3.50; OpenRouter key usage 6.182646169 → 7.953583981 = **USD 1.770937812**. Tokens: 854,200 input / 200,964 output / 99,229 reasoning (successful-call totals from `summary.csv`; `cost_usd` there is 0 for batch runs, so spend is the key-usage delta above).

Result: **11 LLM-based, 2 LLM-native** (SoFiA primary tool-heavy; SmartFlow undetermined/diffuse family), **1 borderline** (Uecencontra), **0 insufficient evidence**. Versus 1844, only ExamForge flipped (insufficient evidence → LLM-based; fresh judges unanimous, agreement 1.000, 0 disputes, no unknown gate questions). Bulicoso and Synapse remained LLM-based, confirming their 1732 LLM-native verdicts as the minority outcome (1/3 runs).

Operational note: Interview Judge B batch `batch-1797376494-8E9Ygh7U7f0Z25DGg7h7` first failed with a provider rate-limit on batch submission; the failed response is preserved at `extensao3-2026_1-team3-interview/calls/judge_b/failed_batch_response.json` and only that role was resubmitted. All prompts, requests, responses, metrics, manifests, and batch states are preserved in this folder.

Paper-candidate: yes, as the third repeated-run reliability observation. See `docs/analysis-all14-three-runs-2026-12-15.md`.
