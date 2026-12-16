# NATIVA Research Roadmap

> Purpose: collect research questions around NATIVA, decide sequence by quick wins
> (best effort/results ratio), and keep the current state understandable at a glance.
> A roadmap, not a commitment to run everything.

> Engineering counterpart: [Technical roadmap: refactors](technical-roadmap-refactors.md)
> — dependency-ordered refactor sequence (pluggable layers, unified experiment
> configuration, ingestion v2, data/repository organization, judge layer,
> verdict reporting). This document keeps the research questions; that one
> keeps the implementation sequence.

## Where we are

### Origin: the problem and the gap

Maia et al. ("LLM-native applications as a paradigm for AI-driven software architecture",
*Journal of Systems & Software* 245, 2027) propose that some applications are not merely
*using* an LLM but are architected *around* it: orchestration, tool use, knowledge
integration, context/memory, governance, observability/provenance, adaptivity, and
multimodality become first-class architectural dimensions, with non-exclusive families
(agentic, RAG-centric, tool-heavy, governance-critical, memory-intensive,
workflow-centric). The paper gives the taxonomy; it does not give an operational,
repeatable way to decide, from a real repository, which paradigm a system belongs to.

That is the gap NATIVA fills. Manual classification does not scale and is hard to audit;
asking one LLM "is this LLM-native?" is neither evidence-bound nor reproducible.
NATIVA (*Native Architecture Taxonomy Identification, Verdict and Assessment*) turns the
taxonomy into a measurement instrument: deterministic evidence extraction → two
independent LLM judges answer 38 objective rubric questions from cited evidence →
deterministic comparison → adjudicator only for material disputes → deterministic
aggregation/rule scoring. Repository code is never executed; repository text is
untrusted data; benchmark labels are never sent to prompts. Every verdict is bound to
exact gates, rules, prompts, judge panel, evidence, policies, versions, and hashes.

### Tool or framework? Framework.

NATIVA is best named a **research framework with a reference implementation**, not just
a tool. A tool answers one question one way; NATIVA is designed so future researchers
can ask better questions: swap rule sets, gate sets, prompts, judge panels/models,
evidence extractors, adjudication/aggregation/confidence/metadata/abstention policies —
each versioned and hashed in verdict provenance — while the preserved reference
configuration (`nativa-reference-v1`) keeps results comparable across studies.
Flexibility and expansion/updating by design are the core contribution: when models,
taxonomies, or research questions change, the framework absorbs the change as a new
versioned configuration instead of a rewrite, and old runs remain immutable and citable
by run ID under `results/runs/`. The reference implementation (CLI today; library and
web surfaces below) proves the framework end to end and gives the paper its empirical
results. This is how NATIVA helps other scientists improve both the measurements and,
eventually, the taxonomy itself.

### Current state (2026-12-15)

- **Corpus:** 14 public `gesad-lab/extensao3-202*` student AI systems, pinned by SHA.
- **Run 1732** (balanced v1.0, USD 1.874783): 8 LLM-based, 4 LLM-native, 1 borderline,
  1 insufficient evidence. Family rescore 1801 (balanced v1.1 rank rule): Bulicoso and
  Synapse primary RAG-centric, SoFiA primary tool-heavy, SmartFlow LLM-native with
  undetermined/diffuse family.
- **Run 1844** (fresh judges, balanced v1.1, USD 1.685535137, cap USD 3.50):
  10 LLM-based, **2 LLM-native** (SoFiA, SmartFlow), 1 borderline, 1 insufficient.
  Bulicoso and Synapse flipped LLM-native → LLM-based on identical evidence. Crucially, balanced v1.1 changed family-rank labeling only — paradigm/gate rules are unchanged from v1.0 — so these paradigm flips are attributable to stochastic judge variation (fresh answers), not to the rule change; the rule effect is isolated by the 1801 rescore (same answers, new family labels, paradigms unchanged), while 1844 isolates stochastic effect. Separating rule effects from stochastic effects this way is itself a research opportunity the framework enables: rescore for deterministic config effects, rerun for stochastic effects.
  See `docs/analysis-all14-rerun-2026-12-15.md`.
- **Run 2008** (third fresh run, first under the current default — builtin
  `balanced` = v1.1 — USD 1.770937812, cap USD 3.50): 11 LLM-based, **2 LLM-native**
  (SoFiA primary tool-heavy, SmartFlow undetermined family), 1 borderline,
  0 insufficient. Bulicoso and Synapse stayed LLM-based (native in only 1/3 runs);
  ExamForge flipped insufficient evidence → LLM-based with unanimous fresh judges.
  Across the three fresh runs, **11/14 paradigms are stable**; flips concentrate at
  two boundaries — the RAG-centric LLM-native gate and the insufficient-evidence
  gate. SoFiA tool-heavy and SmartFlow diffuse family replicate 3/3. The 1801
  rescore remains separate: it isolates the deterministic family-rule effect, while
  fresh reruns isolate stochastic judge effects.
  See `docs/analysis-all14-three-runs-2026-12-15.md`.
- **What this means:** classification is feasible and cheap (~USD 0.12/repo, batch
  Kimi/Sonnet/Sol trio), family-rank semantics behave, observability/provenance is near
  zero across the corpus (native-but-immature), and SmartFlow's diffuse family
  replicated three times. But boundary verdicts are judge-sensitive: a single run
  overstates certainty, so boundary repositories should be reported as distributions
  over repeated runs. Reliability measurement comes before scale claims.
- **Default preset:** builtin `balanced` resolves to v1.1 (family rank rule);
  `balanced-v1.0` remains an explicit preset for reproducibility.

### Research questions: origin and what is already answered

Questions originate from three sources: (a) operationalizing Maia et al.'s taxonomy,
(b) anomalies observed in runs (diffuse family, flips, adjudicator load), and
(c) validity threats any reviewer will raise (human agreement, sampling, bias).

Already answered (preliminarily): Can repositories be classified evidence-first at low
cost? Yes. Do family labels need rank/threshold semantics? Yes — v1.1 fixed
secondary-without-primary. Is there a diffuse/undetermined LLM-native pattern? One
replicating case (SmartFlow). Are verdicts perfectly stable across fresh judges? No —
3/14 flipped at least once across three fresh runs (11/14 stable), which is itself a result. Not yet answered: human validity, threshold
calibration, distribution at scale, taxonomy completeness.

## Ideas, ordered by quick wins (effort/results)

Effort and impact scored 1 (low) – 5 (high); order ≈ impact/effort, ties broken by
dependency (cheap measurements that gate expensive ones first). Config-set variations
are merged into one sensitivity idea (#5): judge panel, adjudication, evidence/metadata,
prompt/rubric, and threshold variants are all "change one versioned config component,
measure flips" and share method, metrics, and infrastructure.

| # | Idea | Effort | Impact | Why this position |
|---|---|---|---|---|
| 1 | Repeated runs, same config (stability) | 1 | 5 | ~USD 1.7/run; flips already observed; gates every claim |
| 2 | External controls (known-answer repos) | 2 | 5 | Cheap validity; exposes gate miscalibration |
| 3 | Human benchmark (guide + blind raters) | 3 | 5 | Validity gold standard; guide design is the bottleneck |
| 4 | Offline ablations on saved answers | 1 | 4 | Free: adjudication policy, per-question disputes, threshold plateaus |
| 5 | Config sensitivity sweep (merged) | 3 | 4 | One framework for panel/policy/evidence/prompt/threshold variants |
| 6 | Diffuse/undetermined family study | 2 | 4 | Taxonomy-gap finding; needs more native cases, cheap offline coding |
| 7 | Maturity vs paradigm axis | 2 | 4 | Observability ≈0.008; conceptual clarity, mostly analysis |
| 8 | Reproducibility package check | 1 | 3 | Independent rerun/rescore; open-science credibility |
| 9 | Research platform surfaces (below) | 4 | 4 | Library/CLI/web BYOK; enables community experiments |
| 10 | 100 → 1,000 GitHub repos at scale | 4 | 5 | Landscape + taxonomy lacks; only after reliability/validity |
| 11 | Adversarial / prompt-injection repos | 3 | 4 | Security angle; synthetic controls |
| 12 | Longitudinal evolution, language/framework bias, family clustering, cost scaling | 3 | 3 | Ride along with scale corpus; analyses, not new infra |
| 13 | Active learning + dataset/benchmark release | 4 | 4 | Community impact; governance/license care, after validation |

### 1. Repeated runs, same config (stochastic stability)
RQ: How stable are verdicts under fresh judges? Hypothesis: clear cases stable,
boundary cases flip (observed: 3/14 flipped across three fresh runs; 11/14 stable). Method: k=5–10 repeats, fixed
evidence/prompts/rules. Metrics: flip rate, Fleiss' kappa, family stability, cost
variance. Paper: reliability section every reviewer will ask for.

### 2. External controls
RQ: Are clear traditional/augmented/based/native exemplars classified correctly?
Method: curated controls with documented rationale, blind reference runs.
Metrics: control accuracy, gate patterns. Paper: validity.

### 3. Human benchmark
RQ: Agreement with trained human classifiers? Method: labeling guide from rubric,
≥2 blind raters/repo, adjudicated gold. Metrics: kappa, per-paradigm F1, family multi-label F1, human-human vs human-NATIVA, disagreement analysis. Humans are a reference, not ground truth: raters have bias, subjectivity, and inter-rater variation, and can be wrong. Hypothesis: explicit gate rationality plus machine consistency may be more consistent and auditable than human classification. Method therefore uses multiple raters, adjudication, kappa, and disagreement analysis, treating human labels as a fallible reference distribution.

### 4. Offline ablations on saved answers
Free analyses: no/narrower adjudication (changed 3/13 paradigms in first check),
per-question dispute drivers, threshold plateaus (family 0.40 stable 0.23–0.44),
strict/balanced/lenient sensitivity. Paper: robustness at zero marginal cost.

### 5. Config sensitivity sweep (merged config variations)
RQ: Which versioned component changes verdicts? One-factor-at-a-time over rule
thresholds, judge panel (1/2/3 judges, model swaps), adjudication policy, evidence
extractor + metadata on/off, prompt/rubric variants. Offline rescore where answers
reuse; fresh calls only where prompts/evidence/panel change. Metrics: flip matrix vs
reference, sensitivity per factor, cost per flip. Pre-register reference config to
avoid cherry-picking. Paper: sensitivity/robustness.

### 6. Diffuse/undetermined family (taxonomy gap)
RQ: Noise, immaturity, diffuse architecture, or missing family? Method: collect
undetermined cases across corpora, qualitative coding, dimension-profile comparison.
Do not claim a new family from n=1 (SmartFlow). Paper: taxonomy-coverage extension.

### 7. Maturity vs paradigm
RQ: Should governance/observability weakness lower paradigm or only maturity?
Method: two-axis reporting, human raters score both. Paper: conceptual contribution.

### 8. Reproducibility / provenance
Independent researcher reproduces verdict from saved artifacts; hash verification;
run registry. Metrics: rescore identity, rerun agreement.

### 9. Research platform surfaces
Three surfaces over one framework core: (a) **Python package/library** for scripted
experiments; (b) **CLI/source** for local, private, reproducible runs (current);
(c) **web application** where researchers set config/parameters, inspect
classification/evidence, bring their own token (BYOK), and run experiments online.
Design requirements: BYOK security (keys never stored/logged, scoped, revocable) and
cost guardrails (caps, estimates before paid runs); a **config playground** that
rescores saved answers instantly before any paid run; reproducibility export (run
folder + config + hashes as a citable bundle); hosted mode for public repos vs
local/private mode so private code never leaves the researcher's machine. Paper:
framework adoption and community experimentation.

### 10. Scale: 100 / 1,000 GitHub repositories
Stratified sampling, pinned SHAs, batch runs; distribution with CIs, undetermined
rate, taxonomy lacks at scale. ~USD 13 / ~USD 130 at observed cost. Only after
reliability + validity gates.

### 11. Adversarial repositories
Synthetic prompt-injection/claim-inflation repos vs honest controls; attack success
rate, citation source of manipulated answers.

### 12. Analyses riding on the scale corpus
Longitudinal paradigm transitions, language/framework bias, family co-occurrence/
clustering, cost/latency scaling. Shared corpus, separate papers/sections.

### 13. Active learning + dataset/benchmark release
Uncertainty sampling for human labels; pinned-SHA dataset with versioning, splits,
label-leakage and license governance.

## Recommended sequence

- **Phase 0 (now):** repeated runs k≥5; external controls; human guide design;
  offline ablations. Decision: labeling guide + controls approved.
- **Phase 1:** human benchmark; config sensitivity sweep; diffuse-family coding;
  maturity axis. Decision: stable/valid enough to scale? Freeze reference v2
  (balanced-v1.1 already default).
- **Phase 2:** platform surfaces (library packaging, web BYOK playground);
  100-repo pilot. Decision: taxonomy extension evidence?
- **Phase 3:** 1,000-repo scale, adversarial + longitudinal/bias/clustering analyses,
  dataset release.

## Open decisions

1. Human labeling: raters, repos first, student vs expert?
2. Scale target: 100 first, or design directly for 1,000?
3. Diffuse family: undetermined label, candidate family, or maturity axis?
4. Budget envelope per phase; publication target and timeline.
