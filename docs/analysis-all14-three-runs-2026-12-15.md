# Comparative analysis: three fresh all-14 runs (1732, 1844, 2008)

Base main `69e2f0edf21009c9d5f336016ecfc06805aafdc9` (PR #30 merged; no open PRs at
start). New run:
`2026-12-15_2008_gesad-extensao3_all14_reference-default_balanced-v1.1` — the first
run under the current default configuration, where builtin `balanced` resolves to
balanced v1.1. Fresh Kimi/Sonnet/Sol batch answers on the same pinned evidence packs
as 1732, so evidence, commits, prompts, gates, and paradigm rules are held fixed and
only judge stochasticity varies. Cost USD 1.770937812 (OpenRouter key usage
6.182646169 → 7.953583981), under the USD 3.50 cap; 854,200 input / 200,964 output /
99,229 reasoning tokens.

The 1801 run is **not** a fourth fresh run: it is an offline rescore of the 1732
answers under the balanced v1.1 family-rank rule (no new LLM calls, USD 0). It isolates
the deterministic rule effect — family labels changed, paradigms did not — while the
fresh reruns isolate the stochastic judge effect. Balanced v1.1 changed family-rank
labeling only; paradigm/gate rules are unchanged from v1.0, so every paradigm flip
below is attributable to fresh judge answers, not to the rule change.

## Headline

| | 1732 (v1.0) | 1801 rescore (v1.1) | 1844 fresh (v1.1) | 2008 fresh (default v1.1) |
|---|---:|---:|---:|---:|
| LLM-based | 8 | 8 | 10 | **11** |
| LLM-native | 4 | 4 | 2 | **2** |
| Borderline | 1 | 1 | 1 | 1 |
| Insufficient evidence | 1 | 1 | 1 | **0** |
| Mean confidence | 0.907 | — | 0.914 | 0.923 |
| Judge agreement | 0.923 | — | 0.929 | 0.944 |
| Disputes/repo | 2.93 (41) | — | 2.71 (38) | 2.14 (30) |
| Cost (USD) | 1.874783 | 0 | 1.685535137 | 1.770937812 |

**11/14 repositories (78.6%) kept the same paradigm in all three fresh runs.**
Pairwise paradigm agreement: 1732→1844 = 12/14, 1844→2008 = 13/14,
1732→2008 = 11/14. Three repositories flipped at least once; each flipped exactly
once and then held its new label, so the majority paradigm is defined for every
repository: 10 LLM-based, 2 LLM-native, 1 borderline, 1 insufficient evidence.

## Aggregated panel (three fresh runs)

Family shown is the effective family: v1.0 stored it in `secondary_families`,
v1.1 in `primary_family`; `undetermined` = LLM-native with no qualifying family.

| Repository | 1732 | 1844 | 2008 | Majority | Stable? |
|---|---|---|---|---|---|
| Uecencontra (team_01) | borderline | borderline | borderline | borderline (3/3) | yes |
| EstudaAI | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| Career Path AI | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| Bulicoso | LLM-native · RAG-centric | LLM-based | LLM-based | LLM-based (2/3) | **flips** |
| EcoRoteiro | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| Research Flow | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| ExamForge | insufficient | insufficient | LLM-based | insufficient (2/3) | **flips** |
| SoFiA | LLM-native · tool-heavy | LLM-native · tool-heavy | LLM-native · tool-heavy | LLM-native (3/3) | yes |
| Synapse | LLM-native · RAG-centric | LLM-based | LLM-based | LLM-based (2/3) | **flips** |
| FoodGuard | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| RevisAI | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| Interview | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |
| SmartFlow | LLM-native · undetermined | LLM-native · undetermined | LLM-native · undetermined | LLM-native (3/3) | yes |
| EnemBot | LLM-based | LLM-based | LLM-based | LLM-based (3/3) | yes |

## The three flips

- **Bulicoso and Synapse** (LLM-native in 1732 only): both stayed LLM-based in 2008,
  so their native verdict is now the minority outcome (1/3). Their top family score
  remains RAG-centric (Bulicoso 0.553, Synapse 0.459) but the paradigm gate does not
  pass with fresh judges. The RAG-centric native boundary is judge-sensitive; a
  single run would have overstated both cases.
- **ExamForge** (insufficient evidence in 1732/1844, LLM-based in 2008): the new
  flip. In 1732 nine questions were unknown (including gates GATE-01/02/05); in 1844
  the same three gates were unknown; in 2008 fresh judges answered everything —
  agreement 1.000, 0 disputes, confidence 0.944, no unknown questions — and the
  verdict became LLM-based. So the *insufficient-evidence* boundary is also
  judge-sensitive: whether evidence is judged sufficient to answer gate questions
  varies across panels. Majority remains insufficient evidence (2/3), but this label
  should be reported with its run distribution, not as a point label.

No family flips occurred among stable LLM-native repositories: SoFiA was primary
tool-heavy in all three runs (0.445 / 0.445 / 0.416) and SmartFlow was LLM-native with
undetermined/diffuse family in all three — the diffuse-family pattern now replicates
three times, strengthening it as a taxonomy-coverage candidate (still n=1 system; do
not claim a new family from one case).

## Dimensions (mean score)

| Dimension | 1732 | 1844 | 2008 |
|---|---:|---:|---:|
| Orchestration | 0.103 | 0.071 | 0.087 |
| Tool use | 0.135 | 0.127 | 0.127 |
| Knowledge integration | 0.325 | 0.310 | 0.302 |
| Context/memory | 0.278 | 0.270 | 0.278 |
| Governance | 0.183 | 0.151 | 0.155 |
| Observability/provenance | 0.008 | 0.008 | 0.024 |
| Adaptivity | 0.095 | 0.079 | 0.099 |
| Multimodality | 0.151 | 0.159 | 0.143 |

Dimension means move little across fresh panels; observability/provenance remains
near zero — the native-but-immature pattern persists. Mean confidence and judge
agreement rose slightly in 2008 while disputes fell (41 → 38 → 30), but with three
runs this is descriptive only, not a trend claim.

## Operational findings

- One transient failure: Interview Judge B batch submission was provider
  rate-limited; the failed response is preserved in the run folder and only that
  role was resubmitted, with no repayment of completed calls.
- Cost per repository ≈ USD 0.13; three fresh all-14 runs cost USD 5.33 total.
  Repeated-run reliability measurement is cheap relative to its evidentiary value.

## Paper implications

Safe: evidence-first classification is feasible and cheap; family-rank semantics
behave across fresh runs; SoFiA tool-heavy and SmartFlow diffuse-family replicate
3/3; observability gap replicates; paradigm stability is 11/14 with flips
concentrated at two boundaries (RAG-centric native gate, insufficient-evidence
gate). Report boundary repositories as distributions over runs (e.g., Bulicoso
native 1/3, ExamForge insufficient 2/3), not point labels.

Unsafe yet: exact native count from any single run (4 → 2 → 2), RAG-centric native
claims for Bulicoso/Synapse, ExamForge's final label, threshold calibration.
Next: extend to k≥5 repeats for flip-rate confidence intervals, human benchmark
(fallible reference, multiple raters + kappa), external controls, then scale.
