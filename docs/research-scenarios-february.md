# NATIVA Research Scenarios to February

## Purpose

This document presents **three high-level research scenarios** for NATIVA between now
and the February deadline. It is a conversation starting point for choosing a
research direction, not a technical implementation plan.

The question is simple:

> With limited time to February, should NATIVA primarily become a large-scale
> empirical study, an open research platform, or a deeper study of how verdicts
> should be produced and validated?

Each scenario is feasible in a focused form. They differ in what they optimize:
**scale**, **adoption**, or **validity**.

## Where NATIVA stands

NATIVA already has a working research MVP:

- deterministic evidence extraction from a pinned repository snapshot;
- two independent LLM judges answering a 38-question rubric from cited evidence;
- adjudication only for material disputes;
- deterministic gates, dimension scores, family ranking, and verdict generation;
- parameterized rules, gates, prompts, judge panels, evidence extraction, and
  policies, with provenance recorded for every verdict;
- preserved prompts, requests, responses, rationales, metrics, manifests, and
  result runs;
- three fresh classifications of 14 repositories, with 11 of 14 keeping the same
  paradigm across runs;
- known weaknesses exposed by self-classification: generated/results artifacts can
  dominate evidence unless excluded, and some gates are judge-sensitive.

That is enough to choose a direction. It is not yet enough to claim a validated
classifier, a representative map of LLM-native software, or a community platform.
The February choice decides which of those claims NATIVA will earn first.

## Scenario A — The Thousand-Repository Empirical Map

### One-sentence idea

Run the same NATIVA configuration on approximately 1,000 stratified GitHub
repositories from the last three years, map the distribution of paradigms and
families, measure stability and cost, then send a small, carefully chosen subset
to human expert review.

### Research question

What does the current landscape of LLM-using software repositories look like when
measured with one explicit, reproducible taxonomy and pipeline?

Secondary questions:

- How common are traditional, LLM-augmented, LLM-based, and LLM-native designs?
- Which families appear, and how often is family undetermined or diffuse?
- How stable are verdicts under fresh judge runs?
- What does classification cost at scale, in money, time, and failures?
- Where do human experts agree or disagree with NATIVA?

### Hypothesis

Most public LLM-using repositories will be LLM-based rather than LLM-native;
LLM-native cases will be a minority, concentrated in agentic, RAG-centric, and
tool-heavy designs; and a meaningful borderline/insufficient-evidence band will
show where the taxonomy or repository evidence is weak.

### Design sketch

1. Define the sampling frame before collecting data: public repositories created
   or substantially active in the last three years, with explicit inclusion and
   exclusion rules.
2. Stratify by year, primary language, repository size, activity, and popularity
   band, so the sample is not only famous projects or only tiny experiments.
3. Pin every repository to an exact commit. Record sampling metadata separately
   from evidence sent to judges; popularity must not become classification
   evidence.
4. Run one frozen reference configuration for the main map.
5. Repeat a stability subsample with fresh judge answers to estimate flip rates.
6. Select a human-review subset by stratified and disagreement-aware sampling:
   typical cases, borderline cases, unstable cases, rare families, and
   insufficient-evidence cases.
7. Human reviewers label independently first, then reconcile. Human labels are a
   biased reference for comparison, not unquestionable ground truth.

### Deliverables by February

- A documented sampling protocol and repository list with pinned commits.
- Approximately 1,000 completed verdicts under one frozen configuration, or a
  smaller completed number with an explicit stopping rule if cost/time requires.
- Distribution analysis by paradigm, family, dimension, year, language, and size.
- Stability estimate from a repeated subsample.
- Cost, latency, failure, dispute, and abstention analysis at scale.
- Human-review subset with agreement/disagreement analysis.
- A paper-ready empirical section: landscape map, method limits, and threats to
  validity.

### Timeline

| Weeks | Focus |
|---|---|
| 1 | Freeze sampling frame, inclusion rules, reference configuration, budget |
| 2 | Pilot on 50–100 repositories; fix ingestion failures and cost surprises |
| 3–5 | Main run in batches; monitor failures, spend, and evidence composition |
| 6 | Stability subsample and descriptive analysis |
| 7 | Human-review subset and disagreement analysis |
| 8 | Write-up, figures, limitations, reproducibility package |

### Cost estimate logic

Recent all-14 runs cost about USD 1.69–1.87 for 14 repositories, roughly
USD 0.12–0.13 per repository. At that rate, 1,000 repositories imply roughly
USD 120–135 in model spend for one pass, before retries, larger repositories,
stability repeats, and human-review tooling. A prudent planning envelope is
**USD 200–400**, with a hard cap, pilot-based re-estimation, and batch execution.
The real constraint may be operational: cloning, rate limits, evidence failures,
and result storage, not only model price.

### Risks

- Sampling bias: GitHub search/API results are not a random sample of all
  software.
- Evidence bias: repositories with better documentation may look more mature.
- Ingestion weakness: generated/results artifacts can contaminate evidence.
- Judge sensitivity: some gates flip across fresh runs.
- Scale without validity: a beautiful map of unreliable labels is still
  unreliable.
- Storage growth: preserving every artifact for 1,000 repositories is valuable
  but heavy.

### Dependencies on technical roadmap

Essential: ingestion robustness, blacklist/artifact-role handling, resumable
batch execution, results/data separation, cost caps, and evidence-composition
reporting. Useful but not blocking: unified experiment JSON and full
Strategy/Registry refactor, provided the frozen configuration is recorded exactly.

### Paper contribution

An empirical landscape study of LLM architecture paradigms in public repositories,
with a reproducible evidence-first measurement pipeline, stability analysis, and
human-review comparison.

### Success criteria

- Sampling protocol is explicit enough for another researcher to repeat.
- At least 90% of sampled repositories reach a verdict or a recorded abstention
  reason.
- Cost per repository and failure modes are reported honestly.
- Stability and human disagreement are measured, not assumed.
- Claims are limited to the sampled population.

### What would not be done

No web platform, no adversarial court redesign, no broad taxonomy revision, and no
claim that NATIVA labels are ground truth.

## Scenario B — The Open Research Platform

### One-sentence idea

Turn NATIVA into a web platform where researchers configure experiments, run
classifications with their own token, inspect visual verdicts, compare
configurations, and share reproducible runs.

### Research question

Can an evidence-first taxonomy classifier become a reusable research instrument
that other scientists can configure, run, inspect, and challenge without reading
the source code?

Secondary questions:

- Which configuration choices do researchers actually want to vary?
- Does visual verdict inspection improve trust, error detection, and discussion?
- Can bring-your-own-token execution make community experiments affordable?
- What provenance is needed for a shared run to be scientifically reusable?

### Hypothesis

A focused web platform with a preserved reference configuration, visual evidence
and verdicts, and bring-your-own-token runs will make NATIVA more useful and more
criticizable than a CLI alone, and will generate better research questions from
real users.

### Design sketch

1. Keep the kernel as the scientific core; the web app is a surface over it, not a
   second implementation.
2. Provide a configuration playground: rules, gates, prompts, judge panel,
   evidence policy, deny paths, budget, and reference-versus-custom comparison.
3. Support bring-your-own-token runs so experiment cost belongs to the researcher
   running the experiment.
4. Show visual verdicts: paradigm, family, dimensions, gates, disputes, evidence
   excerpts, judge agreement, confidence, cost, and provenance.
5. Allow rescoring saved answers under different rules without new model calls.
6. Publish shareable run pages with immutable configuration and artifact links.
7. Collect structured feedback: disputed verdicts, missing evidence, taxonomy
   gaps, and configuration ideas.

### Deliverables by February

- A usable web MVP: configure, run or rescore, inspect verdict, compare runs.
- Reference configuration preserved and clearly labelled.
- Bring-your-own-token execution with explicit cost warnings and caps.
- Visual verdict report suitable for discussion with non-implementers.
- Example public runs, including the 14-repository corpus and self-classification
  cases.
- User feedback from a small group of researchers or students.
- A paper-ready systems/platform section: architecture, provenance model, and
  early usage findings.

### Timeline

| Weeks | Focus |
|---|---|
| 1 | Freeze kernel API, unified experiment configuration, reference preset |
| 2–3 | Configuration playground and run submission |
| 4 | Visual verdict report and evidence inspector |
| 5 | Compare/rescore, shareable run pages, provenance display |
| 6 | Bring-your-own-token hardening, caps, error states |
| 7 | Small user study / feedback round |
| 8 | Fixes, documentation, write-up |

### Cost estimate logic

Platform cost is mostly engineering time and hosting, not model spend, if runs use
bring-your-own-token. Budget still needs demo runs, user-study runs, and failure
retries. A prudent model-spend envelope is **USD 50–150**, plus modest hosting.
The hidden cost is product scope: authentication, abuse prevention, token safety,
storage, and support can consume February if not deliberately limited.

### Risks

- Building a product instead of answering a research question.
- Security and trust: user tokens, private repositories, prompt injection through
  repository text, and shared artifacts.
- Configuration freedom becoming fragmentation: every user run incomparable.
- Visual polish hiding weak validity.
- Maintenance burden after February.

### Dependencies on technical roadmap

Essential: Strategy/Registry layer redesign, unified experiment JSON, kernel/API
separation, verdict-report redesign, provenance display, and results/data
separation. Ingestion v2 is important for trust, but a first platform can label
evidence limits honestly.

### Paper contribution

A research-platform contribution: parameterized, provenance-preserving
classification as a reusable scientific instrument, with early evidence about how
researchers configure and challenge verdicts.

### Success criteria

- A new researcher can run or rescore an experiment without editing code.
- Every shared run shows exact configuration, evidence, judges, cost, and verdict
  reasoning.
- Reference and custom configurations are visually distinguishable.
- At least a small external feedback round produces concrete findings.
- No token or private-repository safety incident.

### What would not be done

No thousand-repository empirical map, no full adversarial judgment redesign, and no
claim of classifier validity beyond existing evidence.

## Scenario C — The Adversarial Court and Human Validation

### One-sentence idea

Redesign verdict production as a structured adversarial process — one advocate
argues for a classification, another argues against it, and a judge decides from
cited evidence — then compare the court, the current pipeline, and human
evaluation in a structured way.

### Research question

Does adversarial argumentation produce more accurate, stable, explainable, or
better-calibrated architecture verdicts than independent rubric judges plus
adjudication?

Secondary questions:

- Do pro/contra advocates surface counterevidence that rubric judges miss?
- Does a judge deciding between arguments reduce borderline flips?
- Are court verdicts easier for humans to audit?
- Where do humans, current NATIVA, and the court disagree, and why?
- Is the extra model cost worth the validity gain?

### Hypothesis

Adversarial advocates will improve counterevidence discovery and explanation
quality, especially for borderline and family-undetermined cases, but may not
improve raw paradigm accuracy enough to justify cost unless the judge is tightly
constrained to cited evidence and explicit gates.

### Design sketch

1. Freeze a comparison corpus: the 14 repositories, self-classification cases,
   and a broader stratified set if budget allows.
2. Run three methods on the same evidence packs where possible:
   current rubric judges, adversarial court, and human evaluation.
3. Court roles:
   - **Advocate for**: argues the strongest classification supported by evidence.
   - **Advocate against**: argues the strongest lower/alternative classification
     and attacks weak evidence.
   - **Judge**: decides paradigm/family/gates only from cited evidence and the
     advocates' referenced excerpts; must state decisive evidence and unresolved
     uncertainty.
4. Require structured outputs: claims, evidence citations, counterclaims, gate
   decisions, confidence, and abstention option.
5. Human evaluators label independently, blind to method outputs where feasible,
   then review disagreements.
6. Compare accuracy against human reference, agreement, stability, calibration,
   explanation quality, dispute quality, cost, and latency.

### Deliverables by February

- A formal court protocol: roles, prompts, structured schemas, judge constraints,
  abstention rules, and provenance.
- Implementation as an alternative judgment layer, preserving the current method
  for comparison.
- Head-to-head results on a defined corpus.
- Human-evaluation protocol and disagreement taxonomy.
- Calibration analysis: when confidence is high, how often is the method right
  relative to human reference?
- Recommendation: adopt court, keep rubric judges, or hybridize by case type.
- A paper-ready method/validity section.

### Timeline

| Weeks | Focus |
|---|---|
| 1 | Define court protocol, schemas, comparison corpus, human protocol |
| 2 | Implement court layer and structured argument capture |
| 3 | Pilot on known hard cases: borderline, unstable, diffuse-family |
| 4–5 | Main comparison runs and stability repeats |
| 6 | Human evaluation and disagreement coding |
| 7 | Calibration, cost/validity analysis, hybrid design |
| 8 | Write-up and recommendation |

### Cost estimate logic

Court execution uses more model calls per repository than the current pipeline:
at least advocate-for, advocate-against, and judge, possibly with rebuttal.
Planning logic: measure pilot cost per repository, then multiply by corpus size
and repeats. For a focused corpus of 50–200 repositories, a prudent envelope is
**USD 100–300**, depending on model choice, evidence size, and whether rebuttal
rounds are included. Human time is the scarcer resource.

### Risks

- Rhetoric defeating evidence: fluent advocates may persuade the judge beyond the
  citations.
- Role collapse: advocates and judge may share the same biases.
- Cost and latency growth without validity gain.
- Human reference bias: experts may disagree with each other.
- Small corpus: strong method insight, weak population claims.

### Dependencies on technical roadmap

Essential: judgment-layer redesign, Strategy/Registry so court and rubric methods
coexist, unified experiment configuration, structured argument artifacts,
evaluation harness, and verdict-report redesign for arguments. Ingestion v2 helps
fairness by giving every method the same cleaner evidence.

### Paper contribution

A method and validity contribution: adversarial, evidence-cited classification
compared with rubric judging and human evaluation, including calibration and
disagreement analysis.

### Success criteria

- Court and current method are compared on identical evidence and corpus.
- Human protocol is independent, blinded where feasible, and disagreement-aware.
- Judge decisions cite decisive evidence and can abstain.
- Cost/validity trade-off is quantified.
- Recommendation is evidence-based, including the option to reject the court.

### What would not be done

No thousand-repository map, no public web platform, and no claim that adversarial
argumentation is better before the comparison is run.

## Comparison

| Dimension | A: Thousand-Repository Map | B: Open Research Platform | C: Adversarial Court + Human Validation |
|---|---|---|---|
| Optimizes | Scale and empirical description | Adoption and reusability | Validity and explainability |
| Main research question | What does the landscape look like? | Can others use/challenge the instrument? | How should verdicts be produced? |
| February deliverable | 1,000-repo map + human subset | Web MVP + feedback | Court vs rubric vs human comparison |
| Paper strength | Empirical findings | Systems/platform | Method/validity |
| Biggest risk | Precise map, weak labels | Product scope, weak science | Rhetoric, cost, small corpus |
| Model-spend envelope | USD 200–400 | USD 50–150 + hosting | USD 100–300 |
| Human time needed | Review subset | User feedback | Expert evaluation |
| Technical dependencies | Ingestion, batch, data separation | Registry, unified JSON, API, report | Judgment layer, evaluation harness |
| If successful, next step | Deeper validity/platform | Larger studies by community | Scale winning method |
| If unsuccessful, still learned | Failure/cost/stability at scale | Usability/configuration needs | Why court does/does not help |

## Recommendation: a sequenced hybrid, with one primary choice

February is short. Trying to fully do all three would produce three unfinished
stories. The recommended approach is to choose **one primary scenario** and borrow
only the minimum from the others.

### Recommended primary: Scenario C first, then A in reduced form

Validity before scale is the strongest scientific sequence. A focused court-versus-
rubric-versus-human comparison answers whether verdict production should change
before spending on 1,000 repositories. If the court or a hybrid wins, the larger
map becomes more credible. If it loses, NATIVA avoids scaling a weaker judgment
method and still gains a publishable validity result.

A feasible hybrid to February:

1. Weeks 1–4: court protocol, implementation, pilot on hard cases.
2. Weeks 5–6: comparison corpus plus human evaluation.
3. Weeks 7–8: either a reduced empirical map, such as 200–300 repositories with
   the winning method, or deeper write-up if validity results are rich.

Borrow from B only a visual verdict/argument report, not a full platform.

### Alternative primary: Scenario A, if the February goal is an empirical paper

Choose A if the priority is a visible landscape result and the supervisor accepts
that labels are provisional measurements. In that case, borrow from C only the
human-review subset and disagreement analysis, and borrow from B only static
visual reports.

### Alternative primary: Scenario B, if the February goal is research infrastructure

Choose B if the priority is making NATIVA a platform other researchers can use.
In that case, scientific claims must stay modest, and the paper story becomes
instrument design, provenance, configurability, and early user feedback.

## Decision questions for the supervisor

1. By February, what matters most: empirical scale, platform adoption, or verdict
   validity?
2. Is a provisional landscape map publishable without stronger human validation?
3. How much human expert time is realistically available, and from whom?
4. Is bring-your-own-token web execution strategically important now, or later?
5. Should adversarial argumentation be tested as a replacement, a hybrid for hard
   cases, or only as an explanation layer?
6. What budget cap is acceptable for model spend, hosting, and human review time?
7. Which result would make February a success even if the preferred hypothesis
   fails?

## Risks, ethics, and reproducibility

- **Repository text is untrusted data.** Prompts, READMEs, issues, and code
  comments must never become instructions to judges or advocates.
- **Public does not mean consequence-free.** Classifying public repositories can
  still misrepresent projects; reports should show evidence, uncertainty, and
  abstention rather than only labels.
- **Popularity is not architecture.** Stars, forks, and contributor counts may
  stratify sampling but must not count as classification evidence.
- **Human labels are a reference, not pure truth.** Experts bring taste, context,
  and disagreement; protocol must preserve independent labels before consensus.
- **Model provenance matters.** Provider, model, batch/sync mode, prompts,
  configuration, evidence pack, cost, and failures belong in every run record.
- **Private repositories and tokens need special care.** Any platform scenario
  must treat user tokens and private code as sensitive, with explicit consent,
  minimal retention, and clear deletion paths.
- **Reproducibility is a feature, not paperwork.** Pinned commits, frozen
  configurations, preserved artifacts, and versioned methods are what separate a
  research instrument from a demo.

## Closing framing for the meeting

NATIVA has reached the point where the next step is a research-direction choice,
not only an engineering backlog.

- Choose **A** to map the territory.
- Choose **B** to build the instrument for others.
- Choose **C** to test whether the verdict itself deserves trust.

The strongest February story is likely **validity first, then scale**: prove or
improve how verdicts are produced, compare against human judgement, and only then
expand the empirical map or platform with a method worth scaling.
