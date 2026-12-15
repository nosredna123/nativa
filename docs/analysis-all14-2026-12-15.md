# NATIVA all-14 deep analysis (2026-12-15)

Offline analysis only; no new LLM calls. Based on NATIVA main
`d837c697933581ba2ea32f596707ca516504acfc`, run
`2026-12-15_1732_gesad-extensao3_all14_reference-v1_balanced`, and family
rescore `2026-12-15_1801_gesad-extensao3_all14_balanced-v1.1-family-rank_rescore`.

## Executive summary

Under reference configuration `nativa-reference-v1` (balanced v1.0), the
14 GESAD Extensao 3 repositories classify as: LLM-based 8, LLM-native 4,
borderline 1, insufficient evidence 1. LLM-native repositories are Bulicoso,
SoFiA, Synapse, and SmartFlow. Balanced v1.1 family-rank rescore (offline,
no paradigm change) assigns Bulicoso and Synapse primary RAG-centric, SoFiA
primary tool-heavy, and SmartFlow LLM-native with undetermined/diffuse family.

The safest interpretation is feasibility and diagnostic value, not validated
accuracy: there are no human gold labels yet, thresholds are initial
hypotheses, and the corpus is one student-project context.

## Per-repository results

| Repository | Paradigm | Conf. | Judge agree | Disputes | Unknown | Top family score/dominance | v1.1 family |
|---|---:|---:|---:|---:|---:|---|---|
| Uecencontra (team_01) | borderline | .946 | .974 | 1 | 0 | memory .051/0 | n/a |
| EstudaAI | llm_based | .918 | .947 | 2 | 1 | RAG .526/3 | n/a |
| career-path-ai | llm_based | .954 | .947 | 2 | 0 | governance .070/0 | n/a |
| Bulicoso | llm_native | .945 | .974 | 1 | 0 | RAG .553/3 | rag_centric |
| ecoroteiro-ex3 | llm_based | .920 | .974 | 1 | 1 | RAG .402/2 | n/a |
| Research-Flow | llm_based | .862 | .816 | 7 | 3 | RAG .175/0 | n/a |
| ExamForge | insufficient_evidence | .755 | .816 | 7 | 9 | RAG .510/3 | n/a |
| SoFiA | llm_native | .898 | .947 | 2 | 2 | tool .445/2 | tool_heavy |
| Synapse | llm_native | .899 | .816 | 7 | 0 | RAG .476/2 | rag_centric |
| foodguard | llm_based | .928 | .921 | 3 | 0 | memory .399/1 | n/a |
| revisai | llm_based | .875 | .974 | 1 | 3 | memory .051/0 | n/a |
| interview | llm_based | .925 | .921 | 3 | 0 | memory .066/0 | n/a |
| SmartFlow | llm_native | .938 | .947 | 2 | 0 | agentic .226/0 | undetermined |
| enembot | llm_based | .935 | .947 | 2 | 0 | memory .191/0 | n/a |

Mean confidence .907; mean judge agreement .923. Confidence is a heuristic
aggregation signal, not calibrated probability of correctness.

## Dimension profile

Mean dimension scores: knowledge integration .325, context/memory .278,
governance .183, multimodality .151, tool use .135, orchestration .103,
adaptivity .095, observability/provenance .008. The corpus is strongest in
knowledge/context features and weakest in observability/provenance: only
interview scored above zero (.111). This supports a maturity-gap finding:
student LLM systems may integrate knowledge/context while rarely implementing
provenance/observability. It does not by itself negate LLM-native status
under the current gate design.

## Judge disagreement and adjudication

Adjudicator was called for 14/14 repositories; 41 material disputes total
(2.93/repository over 38 questions). Highest dispute counts: Research-Flow,
ExamForge, Synapse (7 each). A prior no-adjudicator conservative-merge
simulation changed paradigm in 3 of first 13 (Uecencontra, ExamForge,
Synapse), so adjudication is materially important near boundaries. This is
consistent with a sensitive material-dispute policy, but also a cost/policy
ablation target: narrower policies may preserve most verdicts cheaper.

## Case studies

### Uecencontra: borderline
Very low dimension scores (max .111), high agreement (.974), no unknowns.
Borderline here is not evidence scarcity; it is weak/ambiguous architectural
signal under gates. Human review should decide whether this is traditional/
augmented/based boundary or a rubric/gate wording issue.

### ExamForge: insufficient evidence
Lowest confidence (.755), agreement .816, 7 disputes, 9 unknown questions,
despite RAG family score .510/3. This is the clearest evidence-expansion
candidate: family signal exists, but gate evidence is incomplete. Do not
report it as non-native; report as abstention/insufficient evidence.

### SmartFlow: diffuse LLM-native
SmartFlow has broad dimension presence (orchestration .444, tool .333,
knowledge .444, context .556, multimodality .222) but all family dominance
strengths are 0 and top family score only .226. Interpretation options:
diffuse/generalist LLM-native, conversational/channel-native candidate,
immature LLM-native, or taxonomy coverage gap. One case cannot justify a new
family; it motivates external controls and human labeling.

## Sensitivity

Saved-answer rule comparison: strict = LLM-based 11, LLM-native 0,
borderline 1, insufficient 2; balanced v1.0 = 8/4/1/1; lenient = same as
balanced. Thus balanced/lenient paradigm boundary is stable on this corpus,
while strict rules erase LLM-native class. Family v1.1 threshold 0.40 lies
in a stable plateau (about .23-.44 same outcome; .45 flips SoFiA), but the
corpus cannot calibrate the exact value. Explicit LLM-native condition is
essential: EstudaAI, ExamForge, and ecoroteiro pass family score/dominance
thresholds but are not LLM-native.

## Cost and tokens

Successful calls: 874,373 input, 189,044 output, 89,988 reasoning tokens.
OpenRouter key-usage delta USD 1.874783 (about USD .134/repository),
including two failed length-truncated Judge A responses; under USD 3.50 cap.
Batch per-call cost was not returned, so generated cost_usd=0 must be
reconciled in prose, not quoted as free.

## Hypotheses vs results

Exploratory hypotheses expected SmartFlow strongest LLM-native candidate,
Bulicoso/SoFiA/Synapse borderline, most others LLM-based. Results broadly
match, with Bulicoso/SoFiA/Synapse crossing to LLM-native under balanced
rules. These hypotheses are not human labels and must not be used as accuracy
ground truth.

## Paper-safe claims

- NATIVA reference pipeline completed all 14 pinned repositories with full
  evidence/prompt/response provenance at low batch cost.
- Under stated reference rules, distribution was 8 LLM-based, 4 LLM-native,
  1 borderline, 1 insufficient evidence.
- Observability/provenance was near-absent in this corpus.
- Adjudication materially affects boundary cases; family labeling needed
  v1.1 rank semantics; SmartFlow is a diffuse-family case study.
- Strict rules collapse LLM-native class on saved answers.

## Unsafe claims

- Accuracy/precision/recall, validated thresholds, general prevalence of
  LLM-native systems, calibrated confidence, new SmartFlow family, or that
  ExamForge/Uecencontra are definitively non-native.
- Cost per repository as universal; prices/models/providers change.
- Family labels for non-LLM-native repositories.

## Threats to validity

Single-context student corpus; no human gold labels; threshold/rule
hypotheses; evidence extraction recall; judge/model/provider bias; prompt
sensitivity; metadata bias; adjudication policy sensitivity; batch failures/
retries; taxonomy interpretation; small n=14; confidence uncalibrated.

## Next validation design

1. Human labeling guide: two independent raters, blind to NATIVA verdicts,
   paradigm + family + evidence citations; adjudicate disagreements; report
   inter-rater agreement.
2. External controls: known traditional, LLM-augmented, LLM-based,
   LLM-native/RAG/agentic/tool-heavy/governance/memory/workflow examples.
3. Ablations on saved answers first: adjudication policy width, strict/
   balanced/lenient, family threshold, metadata on/off where possible.
4. Evidence-expansion loop for insufficient cases (ExamForge first).
5. Repeatability: same config rerun subset; judge-panel substitution.
6. Only then consider a new paid run with explicit cap and frozen protocol.
