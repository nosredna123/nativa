# NATIVA Technical Roadmap: Refactors

> Purpose: consolidate every engineering refactor currently on the table into one
> dependency-ordered sequence, so each change lands on a stable foundation
> instead of forcing the next one to be redone. This is the engineering
> counterpart of the [research roadmap](research-roadmap.md): that document
> keeps the research questions, this one keeps the implementation sequence.
> A roadmap, not a commitment to do everything at once.

## How to read this document

Each refactor below answers the same eight questions, in the same order:

1. **Problem / evidence** — what hurts today, and what proved it.
2. **Design options** — the realistic alternatives, including doing nothing.
3. **Decision status / open questions** — what is already decided, what is not.
4. **Dependencies** — what must exist before this refactor starts.
5. **Implementation slices** — small, reviewable steps, in order.
6. **Risks** — how this refactor can go wrong.
7. **Acceptance criteria** — how we will know it is done and correct.
8. **Migration / compatibility** — what happens to existing configs, runs, and
   verdicts.
9. **Research / paper relevance** — why this matters beyond engineering hygiene.

Two rules apply to every refactor in this document:

- **The reference implementation is preserved.** `nativa-reference-v1` and the
  current reference configuration must keep reproducing their verdicts on saved
  answers. New behaviour arrives as a new versioned implementation or
  configuration, never as a silent change to the reference.
- **Flexibility must not become fragmentation.** Every pluggable choice is
  named, versioned, hashed, and recorded in verdict provenance. Two verdicts
  produced by different layer implementations are different experimental
  configurations, and the artifacts must say so.

## Where we are

NATIVA is a working research framework and reference implementation: a local
Python CLI that classifies repositories under an LLM-native architecture
taxonomy. The method is deterministic evidence extraction → two independent
LLM judges answer a 38-question rubric from cited evidence → deterministic
comparison → adjudicator only for material disputes → deterministic
aggregation and rule scoring. Repository code is never executed; repository
text is untrusted data; benchmark labels are never sent to prompts.

What already exists and works:

- Parameterized **configuration** for the main layers: rule sets
  (strict/balanced/lenient, balanced v1.1 default), gate sets, prompt
  templates, judge panels, evidence-extractor parameters, adjudication and
  aggregation policies, and subject policies with include/exclude path
  prefixes (blacklist enforced during inventory, so the evidence budget
  refills with eligible files).
- Batch execution with resumable state, extensive per-call artifacts (prompt,
  request, response with rationale, raw envelope, tokens, cost, latency),
  and immutable timestamped result runs registered in `results/index.json`.
- Three fresh classifications of the initial 14-repository corpus, plus
  single-repository runs, all preserved with full provenance.
- Didactic documentation: user guide, architecture, rubric, reference
  configuration, results-runs guide, analyses, and the research roadmap.

What the recent experiments exposed:

- **Ingestion scores signal density, not artifact provenance.** When NATIVA
  classified its own repository, signal-dense JSON artifacts under `results/`
  (prior judge prompts about other repositories) were selected as evidence
  and crowded out the runtime source; the verdict was correctly
  `insufficient_evidence` because the judges mostly saw old prompts. Excluding
  `results/` produced a clean evidence pack and an `llm_based` verdict. The
  blacklist works, but it is a manual patch on a structural weakness.
- **Configuration is parameterized; implementations are not.** There is one
  ingestion implementation, one judge-execution path, one report format.
  Tuning parameters is easy; substituting an algorithm is not.
- **Experiment configuration is scattered.** Layer choices live in CLI flags
  and separate spec files. There is no single artifact that says "this is the
  complete experiment definition."
- **Results live inside the code repository.** That caused the
  self-classification failure and will grow without bound.
- **One repository holds kernel, CLI, docs, data, and results.** A published
  Python package, a CLI, and a future web app have different release rhythms
  and audiences.

## The sequence at a glance

The order below follows implementation dependency logic: each refactor makes
the next one cheaper and safer.

| # | Refactor | Depends on | Unlocks |
|---|----------|-----------|---------|
| 1 | Strategy + Registry/Factory for all layers | — | everything below |
| 2 | Unified experiment JSON (single input) | 1 | reproducible experiment definitions |
| 3 | Ingestion v2 (artifact-role evidence) | 1, 2 | trustworthy evidence for any repo |
| 4 | Results/data separation | 2 (run identity), 3 (role map) | kernel repo stops eating itself |
| 5 | Repository organization (kernel / CLI / web) | 1, 2, 4 | publishable package, independent surfaces |
| 6 | Judge / judgment layer redesign | 1, 2, 3 | better, cheaper, more stable judgment |
| 7 | Verdict report presentation | 1, 2, 6 | readable, comparable, shareable verdicts |
| 8 | Public API, versioning, plugin packaging | 1, 5 | third-party implementations safely |
| 9 | Evaluation harness (labels, calibration, ablations) | 2, 3, 6 | scientific validity claims |

Refactors 8 and 9 are cross-cutting: their first slices can start early, but
they only complete after the layers they govern exist.

---

## 1. Strategy + Registry/Factory for all layers

### Problem / evidence

Today each NATIVA layer has exactly one implementation, tuned by a
configuration spec. The evidence extractor is the clearest case: one
`build_evidence_pack` function controlled by an `EvidenceExtractor` spec
(token budgets, excerpt radius, caps, bonuses/penalties). Researchers can
tune it, but cannot substitute a different ingestion algorithm without forking
the code — and a fork silently breaks comparability with published runs. The
same is true, to different degrees, for subject policy, rubric/gate set,
prompt template, judge panel execution, adjudication, aggregation, rule
scoring, confidence/metadata/abstention/cost policies, and reporting.

The framework promise — "everything pluggable, reference preserved" — is
currently kept at the configuration level only. Ingestion v2 (refactor 3)
cannot land cleanly until implementations themselves are pluggable.

### Design options

- **A. Keep single implementations, grow configuration.** Cheapest now, but
  every new algorithm becomes a conditional branch inside the reference code,
  and the reference stops being a stable baseline.
- **B. Strategy pattern per layer + Registry/Factory selection (recommended).**
  Each layer gets a small interface (protocol), a reference implementation,
  and a registry mapping `name@version` → implementation class. Configuration
  selects the implementation; the factory validates compatibility and records
  provenance.
- **C. Plugin-first architecture immediately.** Maximum flexibility, but
  premature: third-party plugin packaging, trust, and versioning (refactor 8)
  should follow stable internal interfaces, not precede them.

### Decision status / open questions

**Decided:** option B, applied to all layers, reference implementations
preserved and selectable forever. Open: exact interface granularity per layer
(one protocol per layer vs. shared pipeline-stage protocol); whether the
registry is code-only at first or also discovers entry-point plugins (defer
discovery to refactor 8); naming convention for implementations
(`reference-v1`, `artifact-role-v2`, …).

### Dependencies

None. This is the foundation refactor; everything else builds on it.

### Implementation slices

1. Define the layer inventory and one small protocol per layer, with typed
   inputs/outputs mirroring today's data structures (evidence pack, judge
   answers, disputes, verdict).
2. Wrap current behaviour as `reference-v1` implementations behind those
   protocols, with zero behaviour change; prove equivalence on saved answers
   and saved evidence packs.
3. Add the registry/factory: name+version lookup, unknown/incompatible
   version rejection with a clear error, provenance record
   (implementation name, version, config hash) in every verdict and manifest.
4. Route CLI/config selection through the registry for every layer.
5. Contract tests per layer: any registered implementation must satisfy the
   protocol's invariants (determinism where required, citation validity,
   provenance completeness).

### Risks

- Interfaces designed around today's implementation details, strangling v2
  designs. Mitigation: design protocols from the data contracts (what the
  next layer needs), not from current function signatures.
- Flexibility fragmentation: many near-duplicate implementations with unclear
  status. Mitigation: registry entries carry status (`reference`, `default`,
  `experimental`, `deprecated`) and every run records exact selections.
- Refactor churn destabilizing the reference. Mitigation: equivalence tests
  on saved artifacts gate every slice.

### Acceptance criteria

- Reference configuration reproduces prior verdicts exactly on saved answers.
- Selecting a layer implementation by name+version works from configuration
  for every layer; unknown selections fail fast with a helpful message.
- Every verdict/manifest records implementation name, version, and config
  hash for every layer.
- A dummy alternative implementation of one layer can be registered in tests
  without touching pipeline code.

### Migration / compatibility

Existing spec files keep working: a spec without an implementation field
means the reference implementation with those parameters. Saved runs are
untouched; their provenance already names the layers used.

### Research / paper relevance

This is the framework's core claim made real: NATIVA as a research platform
where methods are swapped under controlled provenance. Ablation studies
(refactor 9) are only credible if swapping one layer provably changes only
that layer.

---

## 2. Unified experiment JSON: one file, one experiment

### Problem / evidence

An experiment today is defined by a pile of inputs: repository list JSON, CLI
flags, and separate TOML/JSON spec files per layer (rules, gates, prompts,
judge panel, extractor, policies, subject blacklist). Reproducing someone
else's experiment means reconstructing that pile exactly; citing an experiment
means describing it in prose. Deny paths, implementation choices, and layer
rules do not live together, so two runs can differ in a flag nobody recorded
in one place.

### Design options

- **A. Keep scattered specs, add a manifest that lists them.** Less change,
  but the manifest becomes one more file to keep in sync.
- **B. One unified experiment JSON as the single package input
  (recommended).** One file contains: corpus (repositories pinned by SHA),
  every layer's chosen implementation (`name@version`) and its full
  configuration, subject include/exclude (deny) paths, execution mode and
  budget caps, output location, and metadata (title, description, parent
  experiment). The CLI becomes `nativa run experiment.json` plus utility
  commands. The file is hashed; the hash is the experiment identity.
- **C. Unified TOML/YAML.** Friendlier to hand-edit, but JSON is unambiguous,
  schema-validatable, and already the format of repository lists, verdicts,
  and registries. A JSON experiment file can still be generated from
  templates/presets for convenience.

### Decision status / open questions

**Decided:** option B — one unified JSON per experiment as the single input.
Open: schema versioning policy for the experiment file itself; how presets
(reference, balanced, strict…) expand into a full file (explicit expansion
recorded in the file vs. named preset reference — explicit is more
reproducible); whether secrets/budget credentials stay outside the file
(they must: the file is committable, keys never enter it); naming/identity
convention linking experiment file → run folder → registry entry.

### Dependencies

Refactor 1 (registry selections are what the file names). The file format
should be designed once layer selection exists, not before.

### Implementation slices

1. Experiment JSON schema (versioned) covering corpus, layers, subject
   policy, execution, budget, output, metadata; validator with didactic
   error messages.
2. `nativa run experiment.json` executing exactly what the file says;
   `--dry-run` printing the resolved configuration and cost estimate.
3. Preset expansion: `nativa experiment new --preset reference` writes a
   complete explicit file that can be edited and committed.
4. Run folders embed a copy of the experiment file plus its hash; the results
   registry indexes runs by experiment hash.
5. Migration tool: convert today's flag/spec combinations into an experiment
   file; deprecate flag-assembled runs gradually.

### Risks

- A giant file nobody wants to write by hand. Mitigation: presets and
  generation commands; the file is primarily a reproducibility artifact.
- Schema churn breaking old experiment files. Mitigation: schema version in
  the file, migrators per version, old versions readable forever.
- Secrets leaking into a committable file. Mitigation: schema has no secret
  fields; validator rejects key-like values; credentials come from the
  environment/secure store only.

### Acceptance criteria

- A complete experiment (corpus + all layers + deny paths + budget) runs from
  one JSON file with no other configuration inputs.
- Re-running the same file against the same pinned corpus and saved judge
  answers reproduces the same verdicts; the experiment hash matches.
- Invalid files fail validation before any paid call, with errors a new user
  can act on.
- Every run folder contains its experiment file and hash.

### Migration / compatibility

Repository-list JSON and per-layer spec files remain readable as inputs to the
migration tool and as embedded fragments during transition. Reference
experiment files reproducing past runs are committed as examples.

### Research / paper relevance

A citable, hashable experiment definition is what turns "we ran NATIVA" into
a reproducible method section. Reviewers and future researchers can diff two
experiments field by field instead of trusting prose.

---

## 3. Ingestion v2: artifact-role evidence selection

### Problem / evidence

Ingestion v1 is deterministic keyword/regex machinery: inventory filters,
path/extension tiers, bilingual architectural signal patterns, excerpt
scoring, caps, token budget. No LLM is involved before the judges — that part
is right. The weakness is that it scores **signal density**, not **artifact
provenance**. Proven by the self-classification runs: prior judge prompts
stored under `results/` contain agent/tool/prompt/governance vocabulary, so
they outranked runtime source (4 of 6 evidence items from `results/`, verdict
`insufficient_evidence`); excluding `results/` via subject blacklist gave 43
items from 29 files with zero `results/` items and a clean `llm_based`
verdict. A manual blacklist per repository does not scale to unknown corpora,
where generated outputs, vendored code, fixtures, and meta-artifacts wear
many disguises.

### Design options

- **A. Better blacklists and path heuristics in v1.** Cheap, but every new
  corpus invents new output folders; path names are gameable and brittle.
- **B. Adopt a repository packer (Gitingest/Repomix) as ingestion.** They
  solve digest/packing and token counting, not artifact-role identification;
  a merged digest loses structured provenance, and their default ignores
  become an unversioned evidence policy. Research conclusion: mine their
  ideas, allow them only as optional alternative extractor plugins for
  comparative experiments, never as reference core.
- **C. NATIVA-owned deterministic ingestion v2 (recommended).** Identify
  **what kind of artifact each file is** before asking how relevant it is:
  1. **Artifact-role map first** — every file gets multi-label roles
     (runtime source, entrypoint, runtime config, tests, docs, examples,
     fixtures, generated, results, meta, vendor) with confidence and
     evidence codes, before any excerpt is selected.
  2. **Provenance tiers and quotas** — runtime source/config/entrypoints fill
     the evidence budget first; tests/docs/examples are capped supporting
     evidence; generated/results/meta/vendor are excluded by default and
     reported, not silently dropped.
  3. **Entrypoint reachability** — Tree-sitter parsing plus a NATIVA-owned
     import resolver builds a reachability graph from package entrypoints,
     CLI commands, server mains, Docker/CI references. Files are labelled
     `reachable / unreachable / unknown`, never "dead code" — dynamic
     imports, dependency injection, and framework routing are common.
  4. **Generated/meta detection** — Linguist data (vendored, pinned, hashed —
     not the Ruby runtime), `.gitattributes` treated as a claim to
     cross-check, generated-header/lockfile/source-map heuristics requiring
     at least two independent signals for exclusion.
  5. **Ignore handling** — git as oracle when available (`ls-files`,
     `check-ignore`, `check-attr`), `pathspec` fallback.
  6. **Directory diversity caps** — no single directory dominates the pack
     unless it is the main source package.
  7. **Self-reference guard** — classifier prompts, rubrics, verdicts, and
     prior evidence packs inside a target repository are meta-artifacts:
     they may explain design intent, never count as runtime evidence.
  8. **Evidence composition report** — every pack reports token share by
     role/tier, top directories, excluded categories, and warnings when
     generated/meta share would have exceeded threshold.
  9. **Pluggable token counter** — default pinned `tiktoken o200k_base` as an
     explicit proxy with safety factor; exact counters where available.

  Component research also rejected, with reasons recorded: CodeQL as core
  (CLI license incompatible with arbitrary/private repositories), LSIF
  (archived), language servers as batch core (stateful, build-execution
  risk), Semgrep registry rules (license forbids bundling; own-rules plugins
  via ast-grep/Opengrep remain optional enrichers), SCIP as core (valuable
  precision tier, too heavy and fragile for messy repositories as the
  default path).

### Decision status / open questions

**Decided:** v2 becomes the new default after evaluation; v1 preserved as a
selectable reference implementation; generated/results/meta/vendor excluded
by default. **Open (Q3, language support):** the working recommendation is a
language-agnostic artifact-role layer, a language-aware middle (Tree-sitter
grammars, symbols, imports), and precise language-specific analysis starting
with Python, then JavaScript/TypeScript — reporting support level per
component and abstaining only when supported runtime evidence is too weak,
rather than rejecting a repository because its majority language (per GitHub
languages API / local Linguist-style inventory) is unsupported. Also open:
Tree-sitter as a core dependency vs. optional enricher; whether a
repository-declared scope file (e.g. `nativa.toml`) is trusted, treated as a
claim, or ignored for benchmark fairness; success criteria weighting
(offline composition quality, verdict changes, stability, hand-labelled
artifact accuracy).

### Dependencies

Refactor 1 (v2 lands as a registered alternative implementation beside v1)
and refactor 2 (experiment file selects extractor and deny paths in one
place). Evaluation depends on refactor 9's hand-labelled file corpus.

### Implementation slices

1. Artifact-role map + evidence composition report, computed alongside v1
   selection without changing it (observe first, enforce later).
2. Generalize blacklist refill into role-based exclusion with quotas.
3. Vendor pinned Linguist subsets; git-oracle ignore handling + `pathspec`
   fallback; pluggable token counter.
4. Entrypoint discovery heuristics; Tree-sitter parsing for Python and
   JS/TS; import resolver and reachability labels.
5. Meta-artifact fingerprints (prompts/verdicts/evidence packs).
6. Offline evaluation gate (below), then flip the default to v2 in a new
   reference configuration version; v1 remains selectable.

### Risks

- Role misclassification excluding real runtime evidence (false generated
  detection). Mitigation: two-signal rule, bucket-and-report instead of
  delete, composition warnings, hand-labelled evaluation before enforcement.
- Dependency weight (Tree-sitter grammars) hurting installability.
  Mitigation: pinned wheels, optional-enricher fallback path, pure-Python
  role layer still useful alone.
- Reachability overclaiming. Mitigation: `unknown` is a first-class label;
  unreachable lowers priority, never excludes by itself.
- Benchmark gaming via declared scope or renamed folders. Mitigation:
  content and graph signals outweigh path names; declared scope is a claim,
  cross-checked.

### Acceptance criteria

- On the self-classification case, v2 evidence contains zero
  generated/results/meta items **without** any manual blacklist, and runtime
  source dominates the pack.
- Hand-labelled file corpus (500–1,000 files across the initial corpus plus
  NATIVA and NEURON repositories): role precision/recall measured and
  reported before exclusion enforcement; generated/results/meta exclusion
  precision high enough that runtime evidence loss is negligible.
- Offline v1-vs-v2 pack comparison on all known corpora published as an
  analysis document before any paid ablation.
- Evidence composition report present in every pack and verdict.

### Migration / compatibility

v1 extractor remains registered as `reference-v1`; past runs keep their
evidence packs and provenance. Default flip happens only through a new
reference configuration version, announced in the changelog and roadmap.

### Research / paper relevance

Evidence validity is the instrument's foundation: if ingestion selects
outputs about a system instead of the system, every downstream claim is
suspect. The self-classification failure and its fix are a concrete,
publishable lesson in evidence-bound LLM judgment — and role-aware ingestion
is a contribution other repository-classification work can reuse.

---

## 4. Results and data separation

### Problem / evidence

Result runs — prompts, requests, responses, raw envelopes, verdicts,
analyses — are committed inside the code repository under `results/runs/`.
That caused the self-classification failure, inflates clones, mixes release
history with experiment history, and will grow linearly with every corpus and
ablation. At the same time, runs must stay immutable, citable by run ID, and
bound to exact experiment definitions and code versions.

### Design options

- **A. Keep results in-repo, rely on ingestion exclusion.** Works until the
  repository is unwieldy; still mixes concerns and audiences.
- **B. Separate results/data repository (recommended direction).** Kernel
  repo keeps code, schemas, reference configuration, documentation, and
  small fixtures. Runs, corpora manifests, labels, and analyses live in a
  data repository (or versioned storage) with the same registry discipline:
  immutable timestamped run folders, `index.json`, experiment hash, code
  version recorded per run.
- **C. Object storage with a registry index in-repo.** Scales furthest, but
  adds infrastructure and access-control questions a research project may
  not need yet.

### Decision status / open questions

**Direction agreed in principle; design not yet discussed.** Open: separate
Git repository vs. storage; what stays in the kernel repo (example runs?
fixtures?); how paper citations reference runs across repositories; privacy
for future private-corpus runs; retention policy for raw provider envelopes.

### Dependencies

Refactor 2 (experiment hash as run identity makes cross-repository linking
robust) and refactor 3 (role map makes the kernel repo classifiable even
before separation completes).

### Implementation slices

1. Define run identity and registry schema independent of location.
2. Tooling to publish a local run folder to the data location and register
   it; verify byte-identical transfer.
3. Migrate existing runs with a mapping document; keep redirects/notes in
   the kernel repo so old citations resolve.
4. CI/ingestion guard: kernel repo rejects new bulk result artifacts.

### Risks

- Broken citations to moved runs. Mitigation: run IDs never change; mapping
  document and registry preserve old paths.
- Two-repo workflow friction discouraging artifact preservation — the exact
  discipline that made past runs auditable. Mitigation: one-command publish,
  automatic registration.

### Acceptance criteria

- Kernel repository contains no bulk run artifacts; fresh clone is small.
- Every historical run is reachable by its original run ID from the
  registry, with experiment hash and code version intact.
- Publishing a new run is one command and produces a registered, immutable
  entry.

### Migration / compatibility

Migration is additive first (copy + verify + register), removal from the
kernel repo only after verification, in a dedicated change with the mapping
document.

### Research / paper relevance

Dataset/benchmark release (research roadmap) needs a home with its own
versioning, licensing, and label governance. Separating data from code is
the prerequisite.

---

## 5. Repository organization: kernel, CLI, web

### Problem / evidence

One repository currently holds the kernel (classification engine), the CLI,
documentation, corpus data, and results. The kernel is meant to become a
published Python package other researchers import; the CLI is one surface
over it; a future web app (configuration playground, visual verdicts,
bring-your-own-token runs) is another. These have different audiences,
release cadences, and dependency footprints. Mixing them makes the package
boundary fuzzy — CLI concerns leak into the kernel, and kernel changes force
surface releases.

### Design options

- **A. Monorepo with strict package boundaries.** One repo, multiple
  packages (`nativa-kernel`, `nativa-cli`, later web), shared CI and atomic
  cross-cutting changes. Simpler coordination; clone still carries
  everything; publishing discipline must be enforced by tooling.
- **B. Separate repositories (direction to discuss).** Exclusive kernel
  repository publishing the Python package; CLI in its own repository/package
  consuming the kernel; web app in its own repository. Clean boundaries and
  independent releases; cross-repo changes need versioned kernel releases and
  compatibility testing.
- **C. Hybrid.** Kernel + CLI together until the public API stabilizes
  (refactor 8), split surfaces when the web app starts.

### Decision status / open questions

**Open — discussion required before any move.** Preference recorded against
mixing concerns in one repository, but the cost/benefit against monorepo
coordination has not been weighed. Open: package names and PyPI publication
timing; whether docs live with kernel or in a docs site repo; how issues/PRs
coordinate across repos; what happens to git history and existing citations.

### Dependencies

Refactor 1 (layer interfaces define the kernel boundary), refactor 2
(experiment file is the contract surfaces share), refactor 4 (data out of
the kernel repo first, whichever option wins).

### Implementation slices

1. Draw the kernel boundary inside the current repo: public API surface,
   no CLI imports in kernel code, dependency audit.
2. Split packages in-repo (option A mechanics) and publish a test release.
3. Decide A vs. B with the boundary proven; if B, extract repositories with
   history preservation and compatibility CI (CLI/web tested against kernel
   release candidates).

### Risks

- Premature split freezing a bad API. Mitigation: boundary first, split
  second; semantic versioning with deprecation policy (refactor 8).
- Coordination overhead slowing research iteration. Mitigation: keep
  research-speed work in the kernel; surfaces consume released versions.

### Acceptance criteria

- Kernel package installs alone (`pip install`) and runs a classification
  from an experiment file via its Python API, with no CLI present.
- CLI and (future) web depend only on the kernel's public API; compatibility
  tests run against the oldest supported kernel version.
- A kernel-only change does not require surface changes unless the public
  API changes, and vice versa.

### Migration / compatibility

Import paths get a compatibility shim for one major version. Repository
moves preserve run IDs, document URLs via redirects/notes, and citation
targets.

### Research / paper relevance

A publishable kernel package is how other researchers actually reuse the
framework; surfaces (CLI/web) are adoption vehicles. The split is what turns
"research code" into "research infrastructure."

---

## 6. Judge / judgment layer redesign

### Problem / evidence

Judgment today: two independent judges answer 38 rubric questions from cited
evidence; deterministic comparison finds material disputes; an adjudicator
resolves only those; deterministic aggregation scores the verdict. It works —
three fresh all-14 runs showed 11/14 paradigm stability — but the unstable
repositories (borderline RAG-centric natives, insufficient-evidence flips)
show judge sensitivity at exactly the gates that matter. Open design
questions were deferred while ingestion and plumbing took priority: dispute
materiality thresholds, adjudication policy variants, judge panel composition
and diversity, prompt structure per dimension, confidence calibration, cost
allocation between judges and adjudicator, and whether some questions should
be answered deterministically from the artifact-role map instead of by LLM.

### Design options

- **A. Tune current policy parameters only.** Materiality thresholds,
  aggregation weights, panel swaps — all already configurable; limited
  ceiling.
- **B. Judgment layer redesign as registered alternatives (recommended
  process).** Use refactor 1 to implement candidate judgment strategies
  beside the reference: e.g. per-dimension judge specialization, three-judge
  panels with dispute-only adjudication kept, deterministic pre-answers for
  mechanically decidable questions, calibrated confidence from agreement
  patterns, sequential adjudication with budget-aware stopping. Each is an
  experiment-file selection, ablated offline on saved answers first.
- **C. Replace judges with a single strong model.** Simpler and cheaper per
  run, but loses disagreement signal — the framework's main uncertainty
  instrument. Rejected as default; admissible as an ablation arm.

### Decision status / open questions

**Not yet discussed in depth — scheduled after ingestion design.** Open:
which instability is judge noise vs. genuine taxonomy borderline; panel
diversity vs. cost; adjudicator authority limits; confidence semantics
(what should 0.9 mean, empirically?); batch vs. sync execution per role.

### Dependencies

Refactors 1–3: pluggable judgment strategies, experiment-file selection, and
trustworthy evidence (judge redesign on contaminated evidence would optimize
the wrong thing).

### Implementation slices

1. Offline analysis of saved judge answers: dispute anatomy, gate-level
   sensitivity, confidence calibration curves.
2. Candidate strategies implemented as registered alternatives with contract
   tests.
3. Offline ablation on saved answers/evidence; paid confirmation runs only
   for finalists, under explicit caps.
4. Default change only via new reference configuration version with
   published comparison.

### Risks

- Overfitting judgment to the initial 14-repository corpus. Mitigation:
  external controls and human labels (refactor 9) gate default changes.
- Cost creep from larger panels. Mitigation: budget-aware policies, batch
  execution, cost reported per verdict.
- Adjudicator becoming a shadow third judge. Mitigation: materiality policy
  stays explicit, versioned, and ablated.

### Acceptance criteria

- Stability and calibration measured across repeated runs, not asserted.
- Any new default judgment strategy beats or matches reference on stability,
  calibration, and cost on held-out controls, with the comparison published.
- Disagreement remains visible in artifacts; no strategy hides uncertainty.

### Migration / compatibility

Reference judgment strategy preserved; saved answers remain re-scorable under
new aggregation/adjudication policies without new paid calls.

### Research / paper relevance

Judge-panel design under evidence constraints is a central methodological
contribution: how much judgment machinery is enough, where disagreement
concentrates, and what stability costs.

---

## 7. Verdict report presentation

### Problem / evidence

Verdicts are rich — paradigm, family, dimension scores, gates, disputes,
confidence, provenance, evidence citations — but presentation is mostly raw
JSON/Markdown artifacts and ad-hoc panels. A reader (researcher, supervisor,
future web user) needs to answer quickly: what was decided, how sure are we,
what evidence decided it, where did judges disagree, and how does this run
compare with previous ones? Today that requires assembling several files by
hand.

### Design options

- **A. Improve Markdown report template only.** Cheap; still static and
  single-run.
- **B. Layered report system (recommended).** A report layer (registered
  implementations per refactor 1) rendering the same verdict data as:
  one-page summary panel, full evidence-linked report, machine-readable
  JSON (already the source of truth), and multi-run comparison views
  (stability, flips, family movement). Web app later consumes the same
  report model.
- **C. Dashboard-first.** Attractive, but presentation must not outrun the
  data model; report model first, surfaces second.

### Decision status / open questions

**Scheduled after judge-layer discussion.** Open: primary audience ordering
(researcher vs. supervisor vs. public); how much uncertainty to foreground;
comparison defaults (vs. previous run, vs. reference, vs. majority);
export formats (Markdown, HTML, PDF, image panels).

### Dependencies

Refactors 1–2 (report as pluggable layer selected in experiment file) and
6 (judgment outputs the report must explain). Evidence composition from
refactor 3 belongs in every report.

### Implementation slices

1. Report data model: verdict + provenance + composition + disputes +
   comparisons, versioned schema.
2. Summary panel and full Markdown/HTML renderers; evidence citations link
   to pinned-commit permalinks.
3. Multi-run comparison renderer (stability table, flip analysis).
4. Export polish (PDF/image) once content stabilizes.

### Risks

- Pretty reports overstating certainty. Mitigation: confidence, agreement,
  disputes, and composition are mandatory report elements, not options.
- Renderer drift from verdict schema. Mitigation: contract tests rendering
  saved verdicts from every historical run format.

### Acceptance criteria

- A new reader can state paradigm, family, confidence, decisive evidence,
  and main disagreement from the summary panel alone.
- Every claim in the report traces to a verdict field or cited evidence item.
- Historical saved verdicts render without modification.

### Migration / compatibility

JSON verdict remains source of truth; reports are derived artifacts,
regenerable at any time, never edited by hand.

### Research / paper relevance

Panels and comparison views are already the fastest way results get
communicated and reviewed; a principled report layer makes paper figures
reproducible outputs instead of manual constructions.

---

## 8. Public API, versioning, and plugin packaging

### Problem / evidence

Pluggable layers (refactor 1) invite third-party implementations, and a
published kernel (refactor 5) creates consumers. Without a public API
contract, semantic versioning, and plugin trust rules, every internal change
is a breaking change and every plugin is un-auditable code running inside an
experiment. Provenance must extend to third-party implementations: who wrote
it, what version, what hash, what it was allowed to touch.

### Design options

- **A. Internal registry only, no plugins.** Safe, but caps the framework's
  research-platform ambition.
- **B. Entry-point plugins with provenance and trust tiers (recommended).**
  Plugins register layer implementations via Python entry points; the
  registry records package name, version, and code hash in verdict
  provenance; experiment files may pin or forbid plugin implementations;
  reference runs accept only built-in implementations.
- **C. Remote/hosted plugins.** Out of scope until trust and sandboxing are
  proven locally.

### Decision status / open questions

**Deferred until internal interfaces stabilize.** Open: API stability
promise and deprecation window; plugin sandboxing expectations (plugins are
code — document that plainly); signing/allowlist policy for shared
experiments; compatibility test kit for plugin authors.

### Dependencies

Refactors 1 and 5. Plugin discovery must not precede stable layer protocols.

### Implementation slices

1. Public API surface definition + semantic versioning + changelog discipline.
2. Entry-point discovery in the registry, disabled by default in reference
   configuration.
3. Plugin provenance recording and experiment-file pinning/forbidding.
4. Contract test kit published for plugin authors.

### Risks

- Malicious or sloppy plugins contaminating experiments. Mitigation: opt-in,
  pinned hashes, reference runs built-ins only, provenance always visible.
- API freeze too early. Mitigation: 0.x versioning with explicit instability
  until ingestion v2 and judgment redesign settle.

### Acceptance criteria

- A third-party layer implementation can be installed, selected in an
  experiment file, and appears fully identified in verdict provenance.
- Reference experiment files refuse plugin implementations unless explicitly
  allowed.
- Breaking API changes follow the documented versioning policy.

### Migration / compatibility

Built-in implementations are the compatibility baseline; plugin API changes
are versioned separately from layer protocol versions.

### Research / paper relevance

Reusability by other scientists is a stated goal of the framework. Plugins
with provenance are how alternative taxonomies, judges, and extractors enter
the literature as comparable experiments instead of forks.

---

## 9. Evaluation harness: labels, calibration, ablations

### Problem / evidence

NATIVA can measure stability (repeated runs agree 11/14 on paradigm) but not
yet validity: there is no human-labelled benchmark, no external control set
of known traditional/LLM-native systems, and no calibrated meaning for
confidence scores. Family semantics already needed one correction cycle
(secondary family without primary; balanced v1.1 rank rule), and diffuse
families (LLM-native with undetermined family in every run) may indicate a
taxonomy gap. Without an evaluation harness, every refactor above can only
claim "different", never "better".

### Design options

- **A. Ad-hoc analyses per change.** What happens today; does not accumulate
  into evidence.
- **B. First-class evaluation harness (recommended).** Versioned label sets
  (human labels treated as biased/subjective/stochastic reference, not
  ground truth), external controls, hand-labelled artifact-role corpus for
  ingestion, offline ablation runner over saved answers/evidence, calibration
  and stability metrics, all selectable and recorded like any experiment.
- **C. Outsource evaluation to generic LLM-eval frameworks.** Useful
  components, but the domain metrics (gate sensitivity, family diffusion,
  evidence composition) are NATIVA-specific and must be owned.

### Decision status / open questions

**Research roadmap owns the questions; this refactor builds the machinery.**
Open: labeller pool and guide design; control corpus selection; label
governance and release licensing; which metrics gate a default change.

### Dependencies

Refactor 2 (experiments as citable units), refactor 3 (artifact-role labels),
refactor 6 (judgment variants to ablate). Offline ablation over saved
artifacts can start immediately and should precede paid runs.

### Implementation slices

1. Offline ablation runner: re-score saved answers under alternative
   rules/policies; compare packs under alternative extractors. Zero paid
   calls.
2. Label-set schema and storage (with refactor 4 data separation), including
   labeller provenance and disagreement preservation.
3. External control corpus manifest, pinned by SHA.
4. Calibration/stability metric reports integrated with verdict reporting
   (refactor 7).

### Risks

- Human labels canonized as truth. Mitigation: record disagreement, report
  inter-rater agreement, treat labels as reference distribution.
- Evaluation overfitting to a small corpus. Mitigation: held-out controls,
  scale phases in the research roadmap, pre-registered acceptance gates.

### Acceptance criteria

- Every default-changing refactor ships with an offline ablation report and,
  where paid confirmation is needed, a capped run with published comparison.
- Confidence calibration is measured and reported, not assumed.
- Label sets and controls are versioned, citable, and never sent to judge
  prompts.

### Migration / compatibility

Historical runs become evaluation inputs as-is; saved answers/evidence are
the harness's first dataset.

### Research / paper relevance

This is the difference between a tool demo and a measurement instrument.
Validity, calibration, and ablation evidence are the paper's empirical spine.

---

## Consolidated decision log

Decisions already made, which this roadmap implements rather than reopens:

1. Reference implementation/configuration preserved; new behaviour arrives as
   new versioned implementations/configurations with full provenance.
2. Strategy + Registry/Factory patterns extend to all layers; implementations
   are pluggable and customizable by configuration.
3. One unified experiment JSON per experiment as the single package input —
   all layers, chosen implementations, layer rules, deny paths, budget.
4. Ingestion v2 becomes the new default after evaluation; v1 remains
   available for reference and other runs.
5. Generated/results/meta/vendor artifacts are excluded from evidence by
   default, and reported in the composition.
6. Priority follows implementation dependency logic: pluggable layers →
   unified experiment JSON → ingestion v2 → results/data separation →
   repository organization → judge layer → verdict report, with public
   API/plugins and evaluation harness as cross-cutting tracks.
7. Discussion proceeds one clarifying question at a time; design before
   implementation; paid runs only under explicit caps.

Open decisions, in the order they block work:

1. **Q3 language support** for ingestion v2 (recommendation: language-agnostic
   role layer, Python precision first, then JS/TS; abstain on weak supported
   evidence instead of rejecting by majority language).
2. Tree-sitter as core dependency vs. optional enricher; repository-declared
   scope trust level.
3. Results/data separation target (separate repository vs. storage) and what
   remains in the kernel repository.
4. Repository organization: monorepo with strict boundaries vs. separate
   kernel/CLI/web repositories.
5. Judge-layer redesign scope and success criteria.
6. Verdict report audience ordering and export formats.
7. Human labelling design, control corpus, and metric gates for default
   changes.

## What "done" looks like

The refactors are complete when a researcher who has never seen this
repository can: install the kernel package, write or generate one experiment
JSON, run it against a pinned corpus with trustworthy evidence selection,
read a verdict report that shows decision, uncertainty, decisive evidence,
and disagreement, cite the experiment hash and run ID, and swap any layer
implementation — including their own plugin — knowing the reference
configuration still reproduces the published baseline. Until then, this
document is the sequence; the research roadmap is the reason.
