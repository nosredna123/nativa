# NATIVA classifying itself: recursive run analysis (2026-12-16)

Run `2026-12-16_0712_nativa_single_reference-default_balanced-v1.1` applied
the current default configuration (balanced v1.1) to NATIVA's own
repository at commit `327343b`. Cost USD 0.2924 under a USD 0.50 cap.

## Verdict

**insufficient_evidence**, confidence 0.5232, judge agreement 0.8684,
5 material disputes — all five on gate questions (GATE-01..GATE-05),
resolved by the adjudicator as unknown. Every gate question ended unknown,
24 of 38 questions were unknown, and no family was assigned
(`family_status: not_applicable`). Family scores were diffuse:
rag_centric 0.4083, governance_critical 0.4025, workflow_centric 0.3267,
agentic 0.3033, tool_heavy 0.245, memory_intensive 0.2333, all with
dominance strength 0. Dimension scores that could be computed were
moderate (orchestration 0.667, observability/provenance 0.667, adaptivity
0.667 at low coverage, knowledge integration 0.556, governance 0.5);
tool_use, context_memory and multimodality had zero coverage.

## Why: the evidence pack ate itself

The extractor inventoried 1,093 files and selected only 6 evidence items
(~42,937 estimated tokens). Four of the six came from `results/` — prior
run artifacts, including a 63k-character adjudicator prompt from the
Synapse run, the NEURON run's evidence pack, and two all-14 evidence
packs. Only one item came from runtime source (`src/nativa/signals.py`)
and one from docs. All six items were classified as counterevidence or
config excerpts.

So the judges mostly saw NATIVA's own previous prompts and evidence packs
about *other* repositories, not the classifier's runtime code
(`judges.py`, `openrouter.py`, `evidence.py`, `scoring.py` were not
selected). Faced with that, both judges largely answered unknown on the
gates, disagreed on five of them, and the deterministic rules correctly
abstained with insufficient_evidence.

## Recursive caveats

1. **Self-reference contamination.** The repository contains the rubric,
   prompts, judge code and prior verdicts. Even a clean evidence pack
   would let judges read the classification method itself, so this run is
   a stress test, not external validation.
2. **Artifact pollution is the real finding.** Committed `results/`
   artifacts are large, keyword-dense (LLM, judge, prompt, evidence) and
   crowd out runtime code under a fixed evidence budget. Any repository
   that commits LLM experiment artifacts — increasingly common — risks
   the same failure. The extractor should exclude or heavily down-weight
   result/run artifact directories, and reserve budget share for runtime
   source.
3. **Abstention worked.** Given polluted evidence, the system said
   "insufficient evidence" at low confidence instead of hallucinating a
   paradigm. That is the designed failure mode, and it fired correctly.
4. **What NATIVA probably is.** By construction NATIVA is an LLM-based
   (arguably LLM-native-adjacent) governed judge pipeline: deterministic
   evidence extraction, stochastic LLM judging, deterministic scoring,
   provenance everywhere. A rerun with `results/` excluded from evidence
   would test whether the verdict then matches that expectation; that is
   a configuration/evidence-policy experiment, not a repeat of this run.

## Paper-safe claims

- Safe: evidence-budget pollution by committed experiment artifacts can
  flip a repository to insufficient_evidence; abstention and unknown-gate
  handling behaved as designed; self-classification exposes extractor
  weaknesses that external corpora may hide.
- Unsafe: any paradigm claim about NATIVA itself from this run, or using
  this verdict as validation of the taxonomy.
