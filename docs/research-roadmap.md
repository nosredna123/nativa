# NATIVA Research Roadmap

> Purpose: collect research questions around NATIVA for discussion with the supervisor and decide the sequence. This is a roadmap, not a commitment to run everything. Each idea states the question, hypothesis, method, metrics, cost/feasibility, risks, paper potential, and priority.

## Where we are

NATIVA (*Native Architecture Taxonomy Identification, Verdict and Assessment*) classifies repositories under Maia et al.'s LLM-native paradigm (traditional / LLM-augmented / LLM-based / LLM-native) and, when applicable, non-exclusive LLM-native families (agentic, RAG-centric, tool-heavy, governance-critical, memory-intensive, workflow-centric).

Reference method: deterministic evidence extraction → two independent LLM judges answer 38 objective rubric questions from cited evidence → deterministic comparison → adjudicator only for material disputes → deterministic aggregation/rule scoring. Repository code is never executed; repository text is untrusted data; benchmark labels are never sent to prompts.

First all-14 GESAD run (`2026-12-15_1732_gesad-extensao3_all14_reference-v1_balanced`, balanced v1.1 family rescore `2026-12-15_1801_...`): 8 LLM-based, 4 LLM-native, 1 borderline, 1 insufficient evidence; cost USD 1.874783. LLM-native: Bulicoso and Synapse (primary RAG-centric), SoFiA (primary tool-heavy), SmartFlow (LLM-native, family undetermined/diffuse).

## Anderson's ideas

### 1. Undefined/diffuse family for LLM-native systems (taxonomy gap)

- **Research question:** When a system is LLM-native but no family dominates, is that measurement noise, an immature system, a diffuse/generalist architecture, or a missing family in the taxonomy?
- **Hypothesis:** A non-trivial share of LLM-native systems are diffuse or conversational/channel-native and are poorly covered by the six families.
- **Method:** Collect undetermined cases across corpora; qualitative coding of their evidence/dimensions; compare dimension profiles vs family-labelled cases; propose candidate family definitions only after multiple cases.
- **Metrics:** % LLM-native undetermined; dimension-profile clustering; inter-coder agreement on qualitative codes.
- **Cost/feasibility:** Low offline; needs more LLM-native cases from larger corpora.
- **Risks:** Inventing a family from one case (SmartFlow); confusing low maturity with new family.
- **Paper potential:** High — taxonomy-coverage finding / extension proposal.
- **Priority:** High, but evidence-gated: do not claim a new family from n=1.

### 2. Repeated runs, same config (stochastic stability)

- **Research question:** How stable are verdicts when the same config runs repeatedly on the same repositories, given LLM stochasticity?
- **Hypothesis:** Paradigm verdicts are mostly stable; family labels and borderline cases flip more often.
- **Method:** Repeat reference config k times (e.g., 5–10) on all-14; keep evidence/prompts/rules fixed; vary only judge sampling/provider routing.
- **Metrics:** Per-repo verdict flip rate; Fleiss' kappa; family-label stability; confidence variance; dispute/adjudication rate variance; cost variance.
- **Cost/feasibility:** ~USD 1.9/run at current scale; 10 runs ≈ USD 19. Very feasible.
- **Risks:** Provider/model version drift confounds pure stochasticity; record exact model/provider/date.
- **Paper potential:** High — reliability section every reviewer will ask for.
- **Priority:** Very high / early.

### 3. Many config-set variations, same repositories (sensitivity)

- **Research question:** Which configuration choices actually change verdicts: rule thresholds, judge panel, prompts, evidence extractor, adjudication policy, metadata policy?
- **Hypothesis:** A small number of choices (gate thresholds, evidence selection) drive most flips; many knobs are inert.
- **Method:** Factorial / one-factor-at-a-time config sweep on same corpus; offline rescore where answers can be reused; fresh judge calls only where prompts/evidence/panel change.
- **Metrics:** Verdict flip matrix vs reference; sensitivity index per factor; cost per flip; agreement between configs.
- **Cost/feasibility:** Offline rescoring free; prompt/panel variants ~USD 1.9 each.
- **Risks:** Combinatorial explosion; cherry-picking config that gives desired labels. Pre-register reference config.
- **Paper potential:** High — robustness/sensitivity analysis.
- **Priority:** High, after stability baseline.

### 4. Human benchmark comparison

- **Research question:** How well does NATIVA agree with trained human classifiers using the same taxonomy?
- **Hypothesis:** Agreement is high on clear LLM-based/traditional cases, lower on borderline and family labels.
- **Method:** Labeling guide from rubric; ≥2 independent human raters per repo, blind to NATIVA verdicts; adjudicated gold labels; compare.
- **Metrics:** Accuracy, Cohen/Fleiss kappa, per-paradigm precision/recall/F1, family multi-label F1, confusion matrix, human-human vs human-NATIVA agreement.
- **Cost/feasibility:** Human time is main cost; start all-14 + external controls.
- **Risks:** Humans using README claims vs code evidence; guide ambiguity becomes the finding.
- **Paper potential:** Very high — validity evidence.
- **Priority:** Very high; design guide early.

### 5. 100 / 1,000 random GitHub repositories (discovery at scale)

- **Research question:** What paradigm/family distribution appears in the wild, and what taxonomy lacks appear at scale?
- **Hypothesis:** Most repos are traditional/LLM-augmented; LLM-native is rare; undetermined/borderline cases reveal taxonomy gaps.
- **Method:** Stratified sampling (language, stars, activity, AI keywords vs random); pinned SHAs; batch runs; qualitative review of undetermined/borderline/insufficient cases.
- **Metrics:** Distribution with confidence intervals; undetermined rate; cost/repo at scale; failure/insufficient rate; new pattern candidates.
- **Cost/feasibility:** ~USD 0.13/repo observed → 100 ≈ USD 13, 1,000 ≈ USD 130 plus engineering for sampling/rate limits. Feasible in stages: 100 first.
- **Risks:** Sampling bias (GitHub ≠ software world); empty/tutorial repos; license/privacy for dataset release; provider rate limits.
- **Paper potential:** Very high — empirical landscape + taxonomy improvement proposals.
- **Priority:** Medium-high; after reliability + human benchmark design, pilot 100 before 1,000.

## Additional ideas

### 6. External controls (known-answer repositories)

- **Question:** Does NATIVA correctly classify clear traditional, LLM-augmented, LLM-based, and LLM-native exemplars outside the student corpus?
- **Hypothesis:** Controls expose gate/threshold miscalibration hidden by a homogeneous corpus.
- **Method:** Curate controls per paradigm/family with documented rationale; run reference config blind.
- **Metrics:** Control accuracy; gate pass/fail patterns.
- **Cost:** Low. **Risks:** Contested “known” labels. **Paper:** High (validity). **Priority:** Very high / early.

### 7. Judge panel / model ablation

- **Question:** How much do judge model choice, panel size (1 vs 2 vs 3), and provider routing matter?
- **Hypothesis:** Two judges + adjudicator beats one judge mainly on borderline cases; model family bias exists.
- **Method:** Swap panels, single-judge, three-judge majority vs adjudication; same evidence/prompts.
- **Metrics:** Agreement with reference/human labels; flip rate; cost/accuracy frontier.
- **Cost:** Medium (~USD 2/panel/corpus). **Risks:** Model version churn. **Paper:** High. **Priority:** High.

### 8. Adjudication policy ablation

- **Question:** Is calling the adjudicator on every repo (14/14, 41 disputes) worth it vs narrower material-dispute policies or no adjudicator?
- **Hypothesis:** Narrower policies keep most verdicts and cut cost/latency substantially.
- **Method:** Offline simulation on saved answers first (no-adjudicator changed 3/13 paradigms in first check), then fresh runs for promising policies.
- **Metrics:** Verdict changes vs reference; disputes/repo; cost saved; human-label agreement.
- **Cost:** Free offline. **Risks:** Optimizing to reference instead of truth. **Paper:** Medium-high. **Priority:** High (cheap).

### 9. Evidence extractor ablation + metadata bias

- **Question:** How do evidence selection, pack size, and commit/metadata auxiliary evidence affect verdicts? Does metadata bias judges?
- **Hypothesis:** Missing agent-boundary evidence causes false insufficient/borderline; metadata helps retrieval but can bias if uncapped.
- **Method:** Variants: code-only, code+README, code+metadata, larger packs, boundary-focused extraction; metadata on/off ablation.
- **Metrics:** Flip rate; insufficient rate; citation quality; token cost.
- **Cost:** Medium. **Risks:** Evidence leakage of labels. **Paper:** High. **Priority:** High.

### 10. Prompt / rubric reliability

- **Question:** Are the 38 questions interpreted consistently? Which questions are ambiguous or redundant?
- **Hypothesis:** A few questions drive most disputes and can be reworded/split.
- **Method:** Per-question dispute/agreement analysis on saved answers; prompt paraphrase variants; question ablation in scoring.
- **Metrics:** Per-question kappa, dispute rate, score contribution.
- **Cost:** Mostly free offline. **Risks:** Overfitting rubric to corpus. **Paper:** Medium-high. **Priority:** High (cheap).

### 11. Calibration of thresholds

- **Question:** Are gate/family thresholds (e.g., family primary ≥0.40) calibrated or arbitrary?
- **Hypothesis:** 0.40 sits in a stable plateau on all-14 (0.23–0.44 identical) but needs external/human validation.
- **Method:** Threshold sweeps vs human labels + controls; ROC-style analysis per gate/family.
- **Metrics:** Accuracy vs threshold; plateau width; margin distribution.
- **Cost:** Free offline once labels exist. **Risks:** Small-n calibration. **Paper:** High. **Priority:** After human labels/controls.

### 12. Longitudinal repository evolution

- **Question:** How do repositories move between paradigms/families over time/commits?
- **Hypothesis:** Systems migrate LLM-augmented → LLM-based → LLM-native as orchestration/tools/memory are added.
- **Method:** Classify pinned snapshots at releases/time points for selected repos.
- **Metrics:** Transition matrix; time-to-native; dimension trajectories.
- **Cost:** Medium (multiplies runs). **Risks:** Snapshot evidence comparability. **Paper:** High novelty. **Priority:** Medium.

### 13. Language / framework bias

- **Question:** Does NATIVA systematically favor Python/LangChain-style repos over other stacks?
- **Hypothesis:** Framework idioms make evidence easier to detect, inflating native scores.
- **Method:** Stratify by language/framework; matched-functionality comparisons; extractor coverage audit.
- **Metrics:** Score/verdict by stack controlling for human labels; evidence recall.
- **Cost:** Medium. **Risks:** Confounding maturity with stack. **Paper:** Medium-high. **Priority:** Medium, with 100-repo study.

### 14. Cost / latency scaling

- **Question:** What is cost/latency per repo as repo size grows, and where is the efficient frontier?
- **Hypothesis:** Evidence-pack capping keeps cost near-linear in selected evidence, not repo size.
- **Method:** Instrument tokens/cost/latency vs repo files/LOC across corpora; batch vs sync comparison.
- **Metrics:** USD/repo, p50/p95 latency, tokens vs size regression.
- **Cost:** Low (telemetry exists). **Risks:** Price changes. **Paper:** Medium (practicality). **Priority:** Medium; report in every study.

### 15. Reproducibility / provenance

- **Question:** Can another researcher reproduce a verdict exactly from saved artifacts?
- **Hypothesis:** Full prompt/request/response/hash provenance enables exact rescore and near-exact rerun.
- **Method:** Reproduction package test by independent person/machine; hash verification; run registry (`results/index.json`).
- **Metrics:** Rescore identity rate; rerun agreement; missing-artifact count.
- **Cost:** Low. **Risks:** Provider non-determinism. **Paper:** Medium-high (open science). **Priority:** High as infrastructure.

### 16. Adversarial / prompt-injection repositories

- **Question:** Can repository text (README/comments) manipulate judges into false LLM-native verdicts?
- **Hypothesis:** Untrusted-text defenses + code-primary evidence hierarchy limit manipulation, but claims in docs still sway.
- **Method:** Synthetic repos with injected instructions/claims vs honest controls; measure verdict shift.
- **Metrics:** Attack success rate; score inflation; citation source of manipulated answers.
- **Cost:** Low-medium. **Risks:** Synthetic realism. **Paper:** High novelty/security angle. **Priority:** Medium-high.

### 17. Family co-occurrence / clustering

- **Question:** Which families co-occur, and do dimension profiles cluster into natural types?
- **Hypothesis:** Agentic+tool-heavy and RAG+memory clusters emerge; diffuse cases sit between clusters.
- **Method:** Co-occurrence matrix, clustering/embedding of dimension+family vectors on larger corpus.
- **Metrics:** Co-occurrence lift; cluster silhouette; cluster vs family alignment.
- **Cost:** Free offline after scale run. **Risks:** Small-n clusters. **Paper:** Medium-high. **Priority:** After 100-repo study.

### 18. Maturity vs paradigm

- **Question:** Should governance/observability weakness lower paradigm, or only maturity/confidence?
- **Hypothesis:** Many student LLM-native systems are native-but-immature (observability mean ≈0.008 in all-14); separating maturity clarifies taxonomy.
- **Method:** Two-axis reporting (paradigm × maturity); human raters score both; test correlation.
- **Metrics:** Maturity distribution by paradigm; rater agreement per axis.
- **Cost:** Low. **Risks:** Axis proliferation. **Paper:** High conceptual. **Priority:** High for discussion.

### 19. Active learning / human-in-the-loop

- **Question:** Which repos should humans label to most improve calibration per labeling hour?
- **Hypothesis:** Borderline/undetermined/high-dispute cases give most information.
- **Method:** Uncertainty sampling from disputes/margins; iterative label → recalibrate → relabel.
- **Metrics:** Accuracy gain per label; calibration error over iterations.
- **Cost:** Human time, targeted. **Risks:** Feedback loops. **Paper:** Medium-high. **Priority:** Medium, after benchmark v1.

### 20. Dataset release / benchmark governance

- **Question:** How to release repos, labels, verdicts, and runs as a reusable benchmark without label leakage or rot?
- **Hypothesis:** Pinned SHAs + versioned configs + held-out split make NATIVA a community benchmark.
- **Method:** Dataset card, license review, train/dev/test splits, versioning policy, leaderboard rules.
- **Metrics:** Reuse/citations; label stability across versions.
- **Cost:** Medium engineering/legal care. **Risks:** Repo deletion/license; benchmark gaming. **Paper:** High impact. **Priority:** Medium; design early, release after validation.

## Recommended sequence

### Phase 0 — Foundations (now)
1. External controls + human labeling guide design.
2. Offline ablations on saved answers: adjudication policy, rubric per-question, threshold plateaus.
3. Reproducibility package check.

**Decision point:** supervisor approves labeling guide + control set.

### Phase 1 — Reliability & validity (all-14 + controls)
4. Repeated runs same config (stability).
5. Human benchmark on all-14 + controls.
6. Judge panel + evidence/metadata ablations.

**Decision point:** are verdicts stable and human-valid enough to scale?

### Phase 2 — Sensitivity & calibration
7. Config-set sweep; threshold calibration vs human labels.
8. Maturity-vs-paradigm reporting; diffuse-family qualitative coding.

**Decision point:** freeze reference config v2 for scale study.

### Phase 3 — Scale & discovery
9. 100-repo stratified GitHub pilot → analysis → 1,000 if justified.
10. Family co-occurrence/clustering; language/framework bias; cost/latency scaling.
11. Adversarial repo study; longitudinal snapshots for selected repos.

**Decision point:** taxonomy extension proposal (new family? maturity axis?) with multi-case evidence.

### Phase 4 — Community
12. Dataset/benchmark release with governance; active-learning labeling rounds.

## Open decisions for supervisor discussion

1. Primary contribution: tool, empirical landscape, taxonomy extension, or benchmark?
2. Human labeling: how many raters, which repos first, student vs expert raters?
3. Scale target: 100 first, or design directly for 1,000?
4. Diffuse family: label as undetermined, propose candidate family, or add maturity axis?
5. Budget envelope per phase and acceptable cost/repo.
6. Publication target and timeline vs NEURON thesis priority.
