# Comparative analysis: all-14 rerun (1844) vs first run (1732) and v1.1 rescore (1801)

Base main `4c4d37f0190dd7e113b09eaabb5338f4343979f9` (PR #28 merged; no open PRs at start).
New run: `2026-12-15_1844_gesad-extensao3_all14_reference-default_balanced-v1.1`.
Fresh batch answers (Kimi/Sonnet/Sol), balanced v1.1 family-rank explicitly selected —
note the builtin default preset `balanced` still resolves to v1.0, so "latest default"
required naming `balanced-v1.1`; making v1.1 the default preset is a pending decision.
Same pinned evidence packs as 1732 (cloning TLS-blocked; reuse isolates judge
stochasticity + rule change). Cost USD 1.685535137 (key usage 4.497111032 → 6.182646169),
under the USD 3.50 cap; 873,959 input / 186,844 output / 87,687 reasoning tokens
(1732: 874,373 / 189,044 / 89,988).

## Headline: paradigm stability is the finding

| | 1732 (v1.0) | 1801 rescore (v1.1) | 1844 fresh (v1.1) |
|---|---|---|---|
| LLM-based | 8 | 8 | **10** |
| LLM-native | 4 | 4 | **2** |
| Borderline | 1 | 1 | 1 |
| Insufficient | 1 | 1 | 1 |
| Mean confidence | 0.907 | — | 0.914 |
| Judge agreement | 0.923 | — | 0.929 |
| Disputes/repo | 2.93 (41) | — | 2.71 (38) |

12/14 paradigms stable. **Bulicoso and Synapse flipped LLM-native → LLM-based** with fresh
judges on identical evidence. Both were RAG-centric primaries in the rescore; in 1844 their
top family scores remain RAG-centric (0.545 / 0.429) but the paradigm gate no longer passes.
SoFiA (tool-heavy primary, 0.445) and SmartFlow (undetermined family) stayed LLM-native;
Uecencontra stayed borderline; ExamForge stayed insufficient evidence.

Rule vs stochastic separation: balanced v1.1 changed family-rank labeling only; paradigm/gate rules are unchanged. The 1801 rescore isolates the deterministic rule effect (family labels changed, paradigms did not); 1844 fresh answers isolate stochastic judge variation, which caused the paradigm flips. Interpretation: the LLM-native boundary for RAG-centric student systems is judge-sensitive.
A single run overstates certainty: report paradigm as a distribution over repeated runs
(e.g., Bulicoso native in 1/2 runs), not a point label, until stability is measured.
This directly motivates repeated-run reliability (roadmap quick win) before scale claims.

## Dimensions (mean score)

Orchestration 0.103→0.071, tool-use 0.135→0.127, knowledge 0.325→0.310,
context/memory 0.278→0.270, governance 0.183→0.151, observability 0.008→0.008,
adaptivity 0.095→0.079, multimodality 0.151→0.159. Fresh judges scored slightly
more conservatively overall; observability/provenance remains near zero — the
native-but-immature pattern persists.

## Families

v1.1 semantics worked as designed in a fresh run: primaries only for LLM-native
(SoFiA tool-heavy), SmartFlow undetermined/diffuse again (top memory-intensive 0.245,
no dominance), no secondary families, no primary for non-native repos even when a
family score exceeds 0.40 (Bulicoso RAG 0.545, ExamForge RAG 0.510).

## Operational findings

- Two adjudicator rationales exceeded the 600-char schema max; deterministic
  truncation normalization (with repair record, raw preserved) fixed resume without
  repayment. Included in this PR with the run.
- Adjudicator still called broadly (38 disputes); narrower policies remain an ablation.
- Cost/repo ≈ USD 0.12; batch trio economics stable across runs.

## Paper implications

Safe: evidence-first classification is feasible/cheap; family-rank semantics behave;
observability gap; diffuse-family case replicates (SmartFlow twice undetermined).
Unsafe yet: exact native count (4 vs 2 across runs), RAG-centric native claims for
Bulicoso/Synapse, any threshold calibration. Next: repeated runs (k≥5) for flip rates,
human labels + external controls, then scale.
