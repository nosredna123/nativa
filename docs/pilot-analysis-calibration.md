# NATIVA pilot analysis and calibration

Date: 2026-12-15. NATIVA main before calibration: `226a391`.
Pilot mode: sync. Repositories: SmartFlow, Bulicoso, RevisAI at pinned commits.

## Results

| Repository | Paradigm | Confidence | Agreement | Disputes | Recorded cost |
|---|---:|---:|---:|---:|---:|
| SmartFlow | insufficient_evidence | 0.7389 | 0.7105 | 11 | USD 0.217572 + missing Judge A usage |
| Bulicoso | llm_native, secondary rag_centric | 0.9141 | 0.8421 | 6 | USD 0.524772 |
| RevisAI | llm_based | 0.8738 | 0.8158 | 7 | USD 0.212337 |

Recorded total was USD 0.954680. OpenRouter key usage was USD 1.090724; the
USD 0.136044 difference is SmartFlow Judge A, whose raw usage artifact was lost
during an early resume overwrite. The USD 2 pilot cap was respected.

## Findings

1. **SmartFlow evidence boundary missed.** The pack included imports and callers
   but not the `create_agent(...)` construction with tools. Judges/adjudicator
   correctly returned unknown for dynamic control instead of inferring agency.
2. **Bulicoso corpus noise.** Many selected excerpts came from medication batch
   text files under `modules/batches/`, inflating tokens without architectural
   value.
3. **Token estimate was optimistic.** Portuguese/code prompts averaged about
   2.1 characters/token, not 4. Evidence and prompt estimates now use
   characters/2 as a conservative planning estimate.
4. **Status/strength repairs were frequent.** Bulicoso Judge B needed nine
   recorded repairs, mostly absent with strength 1. Prompt v2 states the exact
   status-strength mapping.
5. **Adjudication was over-triggered.** Unknown dimension answers and one-level
   gate differences caused disputes even when deterministic merge was safe.
   Calibration adjudicates material gate conflicts, family unknowns, strength
   gaps above one, and low-confidence differences.
6. **Family primary threshold was brittle.** Bulicoso RAG scored 0.6228 with
   dominance 3 and a 0.448 margin over the next family, but remained secondary
   under the fixed 0.67 threshold. Primary now also allows score >= 0.60 with
   margin >= 0.20 and dominance >= 2.

## Calibration implemented

- Boundary-pattern excerpts (`create_agent(`, `AgentExecutor(`, `tools=`,
  invoke/tool-call/function-call/StateGraph patterns) receive priority and a
  wider radius.
- Overlapping excerpts from the same file are suppressed, preventing import
  windows from consuming the per-file cap.
- Dataset/corpus/batch directories are downweighted and capped at four
  excerpts per directory; ordinary directories are capped at sixteen.
- Token estimates use characters/2.
- Prompt version is `judge-v2` with explicit status-strength mapping.
- Dispute detection is materiality-based.
- Family primary labeling uses the calibrated margin rule above.

## Rebuilt evidence check (no paid calls)

| Repository | Before excerpts / est. tokens | Calibrated excerpts / conservative est. tokens | Check |
|---|---:|---:|---|
| SmartFlow | 63 / 11,994 | 50 / 18,155 | `create_agent(` excerpt lines 58-98 included |
| Bulicoso | 116 / 25,406 | 59 / 25,572 | batch-corpus excerpts capped at 4 |
| RevisAI | 31 / 6,641 | 26 / 10,036 | no batch corpus |

Estimated tokens are not directly comparable because the estimator changed from
characters/4 to characters/2.

## Full-run cost implication

Pilot actual sync cost averaged about USD 0.364/repository. Repricing pilot
token volume at the approved batch trio gives roughly USD 0.15/repository,
or about USD 2.10 for 14 repositories before contingency. A prudent full-run
authorization cap is USD 3.50, subject to rechecking batch endpoints/prices
immediately before launch. This document does not authorize the full run.


## Calibrated rerun and unknown-gate rescore

The calibrated sync rerun cost USD 0.724834 recorded, under the USD 1.50 cap:

| Repository | Calibrated paradigm | Agreement | Disputes | Cost |
|---|---:|---:|---:|---:|
| SmartFlow | llm_native, secondary rag_centric | 0.9474 | 2 | USD 0.245659 |
| Bulicoso | insufficient_evidence before rescore | 0.9737 | 1 | USD 0.304550 |
| RevisAI | insufficient_evidence before rescore | 0.9211 | 3 | USD 0.174625 |

SmartFlow was fixed by boundary evidence. Bulicoso/RevisAI were blocked only by
unknown dynamic-control evidence. The paradigm rule now returns
`insufficient_evidence` only when GATE-01/GATE-02 is unknown, both dynamic
gates are unknown, or both integration gates are unknown. Rescoring the saved
answers without new paid calls gives SmartFlow `llm_native`, Bulicoso
`llm_based`, and RevisAI `llm_based`.
