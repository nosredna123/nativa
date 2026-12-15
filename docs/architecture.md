# NATIVA — Native Architecture Taxonomy Identification, Verdict and Assessment

*An evidence-based classifier for LLM-native software architectures.*

**Status:** Simplified MVP design v0.6 — reuse stack, metadata evidence policy, rubric v1, two-judges-plus-adjudicator reasoning, gesad-lab findings, budget, and all-batch OpenRouter trio approved by Anderson on 2026-12-15  
**Decision:** Local, single-process Python CLI monolith. No web UI, API server, database, queue, or Docker requirement in v1.

## 1. Goal

Read a JSON file containing GitHub repositories, classify each repository system under Maia et al.'s LLM-native paradigm, and write one verdict folder per repository plus a batch summary. The first target corpus is the 14 public `gesad-lab/extensao3-202*` repositories pinned in `gesad-extensao3-repos.json`; exploratory findings are in `gesad-extensao3-exploratory-analysis.md`.

The simplification removes product infrastructure, not classification rigor. The core remains:

```text
repository snapshot
  -> whole-system/component detection
  -> deterministic signal extraction
  -> cited evidence pack
  -> structured LLM rubric
  -> deterministic scoring
  -> verdict JSON + Markdown report
```

## 2. User workflow

```bash
nativa validate repos.json
nativa classify repos.json --out verdicts/
nativa classify repos.json --out verdicts/ --dry-run
nativa classify repos.json --out verdicts/ --resume
nativa benchmark verdicts/ --labels labels.json
```

Default behavior:

- Process repositories sequentially.
- Continue the batch when one repository fails.
- Skip already completed identical analyses when `--resume` is used.
- Never execute repository code.
- Stop before exceeding the configured per-repository or batch cost cap.
- Print a compact progress line per repository and a final summary.

## 3. Input format

`repos.json`:

```json
{
  "schema_version": "1.0",
  "repositories": [
    {
      "id": "example-agent",
      "url": "https://github.com/owner/repository",
      "ref": "main",
      "path": ".",
      "expected": {
        "paradigm": "llm_native",
        "families": ["agentic", "tool_heavy"]
      }
    }
  ]
}
```

Fields:

- `id`: optional stable local name; generated from owner/repository when omitted.
- `url`: required public GitHub URL in v1.
- `ref`: optional branch, tag, or commit; defaults to the repository default branch.
- `path`: optional subproject path; defaults to repository root. For the target corpus, frontend/backend/AI-service folders are components of one system, not separate subjects, unless evidence shows independent applications.
- `expected`: optional human label used only by benchmark evaluation, never sent to the classifier LLM.

A minimal entry may contain only `url`.

## 4. Output format

```text
verdicts/
  summary.json
  summary.csv
  example-agent/
    verdict.json
    report.md
    evidence.json
    rubric_answers.json
    run_manifest.json
    error.json              # only when failed
  another-repository/
    ...
```

### `verdict.json`

Machine-readable final result:

```json
{
  "schema_version": "1.0",
  "repository": {
    "id": "example-agent",
    "url": "https://github.com/owner/repository",
    "commit_sha": "...",
    "path": "."
  },
  "subject": {
    "type": "application_system",
    "confidence": 0.91,
    "components": [
      {"role": "frontend", "path": "frontend"},
      {"role": "backend", "path": "backend"},
      {"role": "ai_service", "path": "ai-service"}
    ]
  },
  "paradigm": {
    "label": "llm_native",
    "confidence": 0.84,
    "borderline": false
  },
  "families": [
    {"label": "agentic", "score": 0.88, "role": "primary"},
    {"label": "tool_heavy", "score": 0.76, "role": "secondary"}
  ],
  "dimensions": {
    "orchestration": 3,
    "tool_use": 3,
    "knowledge_integration": 1,
    "context_memory": 2,
    "governance": 1,
    "observability_provenance": 2,
    "adaptivity": 2,
    "multimodality": 0
  },
  "missing_evidence": [],
  "versions": {
    "rubric": "1.0.0",
    "scoring": "1.0.0",
    "prompt": "1.0.0",
    "judge_models": ["provider/model-a", "provider/model-b"],
    "adjudicator_model": "provider/model-c"
  }
}
```

Scores in examples are illustrative until calibrated.

### Other outputs

- `report.md`: human-readable verdict with evidence permalinks pinned to the commit.
- `evidence.json`: selected evidence items with IDs, paths, line ranges, component roles, signals, excerpts, and evidence-graph edges.
- `rubric_answers.json`: both judges' structured answers, disagreement/adjudication records, evidence/counterevidence IDs, confidence, and rationale.
- `run_manifest.json`: input hash, commit SHA, timestamps, model/provider, versions, token use, estimated cost, stage outcomes, and warnings.
- `summary.json` / `summary.csv`: one row per repository for comparison and benchmark analysis.

## 5. Internal architecture

One Python package with clear modules, so a future web/API layer can reuse the core without rewriting it.

```text
src/llm_native_classifier/
  cli.py
  config.py
  models.py
  acquisition.py       # GitHub URL parsing, ref resolution, partial/shallow clone/cache
  subjects.py          # whole-system/component and application/library/framework detection
  analyzers.py         # manifests, imports, Python AST, bilingual stack/signal patterns
  evidence.py          # evidence graph, ranking, redaction, excerpt-pack construction
  rubric.py            # rubric loading and prompt construction
  llm_client.py        # provider call + structured-output validation
  scoring.py           # deterministic paradigm/family scoring
  reports.py           # verdict JSON, Markdown, summaries
  benchmark.py         # compare verdicts with human labels
  pipeline.py          # orchestrate one repository and the batch
```

Suggested implementation choices, after reusable-component research on 2026-12-15:

- Python 3.12.
- System `git` CLI via `subprocess` for exact-SHA acquisition/snapshots; no GitPython/Dulwich in v1.
- `pathspec` for gitignore semantics; own file/subject inventory.
- Python standard library (`ast`, `tomllib`, `json`, `re`, `hashlib`) plus optional `ripgrep --json` acceleration with a Python fallback.
- Own manifest parsers, architectural signal dictionary, import graph, evidence-pack builder, and deterministic scoring. These are the research contribution and must preserve path/line/commit provenance.
- Pydantic schemas plus Instructor over one provider SDK for structured rubric answers.
- Typer + Rich for CLI/progress, Jinja2 for Markdown reports, tenacity for bounded retries, and `httpx` only for optional GitHub metadata.
- No database. Content-addressed filesystem outputs/manifests are the state; SQLite is optional if cache queries become painful.
- Gitingest and Repomix are optional whole-digest baselines run only on the pinned local snapshot, not core evidence sources.
- GitDiagram is an optional external human-visualization link/baseline, never rubric evidence.
- Optional later adapters: tree-sitter or ast-grep for multi-language parsing, Syft for SBOM/transitive dependencies, gitleaks for secret scanning, dependency-cruiser for JS/TS graphs, and scikit-learn in an evaluation extra.
- Avoid/defer in MVP: LangChain, LlamaIndex, DSPy, CodeQL, ORT, TruffleHog, Semgrep registry rules, and heavyweight evaluation frameworks.

## 6. Pipeline per repository

1. **Validate input** and normalize the GitHub URL.
2. **Resolve ref to commit SHA.** All evidence links use this SHA.
3. **Clone/cache snapshot** under `.cache/repos/<owner>/<repo>/<sha>/`, preferably blobless/partial or shallow without LFS/submodules, so slides/datasets/images do not dominate acquisition.
4. **Detect whole system and components.** Frontend/backend/AI-service folders are components by default. Return `needs_subject_selection` only for multiple independent applications.
5. **Inventory files** and classify runtime code, config, prompts, tests, examples, docs, generated/vendor, backups/planning, datasets, binaries, and lockfiles. Inventory excluded material; do not send it wholesale.
6. **Extract bilingual signals and counterevidence** for orchestration, tools, RAG, memory, governance, observability/provenance, adaptivity, multimodality, mocks/dummies/fallbacks, unused dependencies, and deterministic dispatch. Dependency or agent/tool naming alone is not positive evidence.
7. **Build component/evidence graph and pack** tracing frontend → API route → service → LLM/provider → retrieval/database/external side effect. Use function/class excerpts within a token budget, with coverage quotas and counterevidence searches.
8. **Evaluate rubric** with two independent judge LLMs returning strict JSON; compare answers and use a third adjudicator only for disputed questions after targeted evidence expansion.
9. **Score deterministically** into paradigm, dimensions, families, traits, confidence, and missing evidence.
10. **Write outputs atomically** to the repository verdict folder.
11. **Update batch summary** even if some repositories fail.

### 6.1 Commit messages and repository metadata

Commit messages and repository metadata are useful **auxiliary evidence**, not primary architectural evidence.

Use them to:

- help detect the subject, domain, intended use, and active subsystem;
- disambiguate code signals and guide targeted evidence retrieval;
- show architectural evolution, such as when RAG, planning, memory, tools, or guardrails were introduced;
- provide weak maturity/activity context.

Rules:

- Prefer in-repository metadata at the analyzed commit: README, package metadata, architecture docs/ADRs, `.github/` files, release notes in the tree.
- GitHub API metadata such as description/topics is mutable and may postdate the analyzed commit; snapshot it with retrieval time and content hash, and label it as current metadata rather than commit-time evidence.
- Use only commit ancestors of the analyzed SHA, bounded by count/time and filtered to the selected subject path where possible. Record commit SHAs; exclude author emails and other unnecessary personal data.
- Commit messages, topics, and descriptions cannot by themselves pass the LLM-native gate or establish a family. Positive architectural claims require corroborating runtime code/config evidence.
- Stars, forks, watchers, and popularity have zero classification weight; they may appear only as report context.
- Store this material separately as metadata evidence with source tier and capped influence. Benchmark ablations should compare code-only, code+in-repo docs, and code+docs+commit/GitHub metadata to measure benefit and bias.

Indicative evidence hierarchy, to be calibrated rather than treated as fixed truth:

| Source | Role |
|---|---|
| Runtime code/config | Primary evidence |
| Tests, deployment/IaC | Strong supporting evidence |
| Architecture docs/ADRs | Supporting evidence |
| README/package metadata | Intent/context |
| Commit messages/releases | Historical intent/evolution |
| GitHub description/topics | Weak self-declared context |
| Stars/forks/watchers | No classification weight |

## 7. Configuration

`classifier.toml` or CLI flags:

```toml
[llm]
provider = "openrouter"
judge_models = ["moonshotai/kimi-k3.1-pro:batch", "anthropic/claude-sonnet-5.5:batch"]
adjudicator_model = "openai/gpt-6.1-sol:batch"
execution_mode = "batch"
temperature = 0.0
max_cost_per_repository_usd = 1.00
planned_batch_budget_usd = 10.00
max_batch_cost_usd = 15.00

[analysis]
max_repository_mb = 500
max_files = 20000
max_evidence_tokens = 60000
target_evidence_tokens = 40000
clone_mode = "blobless" # blobless | shallow
clone_timeout_seconds = 180
analysis_timeout_seconds = 900

[output]
keep_evidence_excerpts = true
write_markdown = true
write_csv_summary = true
```

API keys come from environment variables, never from `repos.json` or committed config.

### 7.1 Token-cost expectation

The approved pipeline uses two independent judge models per repository, plus a third adjudicator only for disputed questions. Cost should still be low relative to whole-repository prompting for the first corpus of 14 small/medium target repositories. Cost is driven mainly by evidence-pack size, rubric/instruction size, output length, model price, retries, and adjudication frequency—not by call count alone.

Use adaptive evidence budgets:

- small/clear repository: about 15k–25k total input tokens;
- standard repository: about 30k–45k total input tokens;
- complex repository: up to the configured maximum, initially 60k evidence tokens plus rubric/instructions;
- expand evidence or call an adjudicator only when key answers are unknown, borderline, or inconsistent.

Keep rubric rationales concise, record actual input/output tokens and cost in `run_manifest.json`, enforce per-repository and batch caps before calls, and use cache/resume to avoid paying again for identical analyses. Provider prices must be verified at implementation/configuration time; illustrative calculations in discussion are not price commitments.

### 7.2 Approved multi-model reasoning

Anderson's first target corpus contains 14 small/medium target repositories, so a multi-model reasoning layer is affordable in v1 if model prices remain reasonable.

Approved design: **two independent judges plus targeted adjudication**.

1. Two diverse models independently answer the same rubric from the same evidence pack.
2. Deterministic code compares answers question by question and aggregates strengths, preserving each model's answers, citations, confidence, tokens, and cost.
3. If gate answers conflict, strengths differ by more than one level, confidence is low, or key evidence is unknown, deterministic retrieval may expand the evidence pack for disputed questions.
4. A third adjudicator model answers only disputed questions with the expanded evidence.
5. Deterministic scoring computes the final verdict from aggregated answers; models do not vote directly on the final label.

Alternatives:

- **Three independent judges:** simpler consensus/median and better agreement statistics, but always pays three full calls.
- **Role-specialized judges:** architecture judge, skeptic/counterevidence judge, and family profiler; potentially richer, but harder to aggregate consistently.
- **Same-model repetition:** measures stochastic stability, but provides less model diversity.
- **Cheap screen + strong adjudicator:** lowest cost, but weak first-pass answers may miss architectural nuance.

For research value, benchmark at least: one model; two judges + adjudication; and three independent judges. Report accuracy, agreement, abstention, latency, and cost per repository. Pin exact model/provider versions where possible; do not let opaque provider routing silently change the judge identity.

### 7.3 Expected total budget for the 14 target repositories

Planning assumptions for one complete run as designed:

- 14 repositories × 2 judges = 28 full rubric calls.
- Average judge input: 40k tokens per call (about 35k evidence + 5k rubric/instructions).
- Average judge output: 6k tokens per call.
- Adjudicator on about 50% of repositories: 7 targeted calls.
- Average adjudicator input/output: 18k / 2.5k tokens.
- Expected total volume: about **1.246M input tokens** and **186k output tokens**.
- Add 20% contingency for schema/transport retries and evidence expansion.

Illustrative price scenarios, not current provider quotes:

| Price scenario | Input / output per 1M | Expected run | With 20% contingency |
|---|---:|---:|---:|
| Low | $0.50 / $2 | $0.99 | $1.19 |
| Mid | $3 / $15 | $6.52 | $7.82 |
| Premium | $10 / $30 | $18.02 | $21.63 |

**MVP planning budget: USD 10 total for the 14-repository run**, assuming reasonably priced good models. **Hard batch cap: USD 15**, enforced before additional calls. Expected cost is about **USD 0.47 per repository** in the mid scenario before contingency, or about **USD 0.71 per repository** under the USD 10 planning budget.

This budget covers one production-design run only. It excludes optional benchmark ablations (one-model, three-judge, metadata, whole-digest baselines), external control repositories, and repeated runs after rubric/model changes. Actual model/provider prices must be verified when models are selected; if selected models price the run above USD 15, model choice or evidence budget must be revisited before launch.

### 7.4 Approved OpenRouter model selection

Checked against OpenRouter's public catalog/API on 2026-12-15. Prices are USD per 1M tokens and can move by provider route; budget uses API/base prices, not cheapest-provider headline prices.

Approved quality-optimized trio, subject to a small pilot before the full run:

| Role | Model | Price in/out | Justification |
|---|---|---:|---|
| Judge A | `moonshotai/kimi-k3.1-pro` | $0.21 / $8.10 | Moonshot family; strong programming/long-context positioning; cheap input for 40k evidence packs; structured outputs listed. |
| Judge B | `z-ai/glm-5.4` | $1.40 / $4.40 | Z.ai/GLM family, independent from Moonshot; flagship reasoning; structured outputs and strict tool schemas listed. |
| Adjudicator | `openai/gpt-6.1-sol` | $2.00 / $10.00 | OpenAI family, independent from both judges; stronger model reserved only for disputed questions, where extra reasoning has highest value. |

Estimated cost for 14 repositories under section 7.3 assumptions: **USD 2.38**, or **USD 2.85 with 20% contingency**. This is well below the USD 10 planning budget and USD 15 hard cap, so there is no need to use the cheapest flash models for the main run.

Alternatives considered:

- Balanced cheaper trio: `deepseek/deepseek-v4-pro-0813` + `openai/gpt-6.1-terra` + `anthropic/claude-sonnet-5.5`, about USD 2.26 with contingency.
- Optimized trio: `deepseek/deepseek-v4-pro-0813` + `google/gemini-3.8-flash` + `openai/gpt-6.1-sol`, about USD 2.05 with contingency.
- Budget trio: `z-ai/glm-5.3-flash` + `qwen/qwen3.8-flash` + `moonshotai/kimi-k3.1-pro`, about USD 0.40 with contingency, but not recommended for the main verdicts until validated; savings are small in absolute terms and schema/citation/Portuguese/architecture judgment quality matters more.
- Premium adjudicator `anthropic/claude-opus-5.5` ($4/$20) is possible, but not justified before pilot evidence shows adjudication is the bottleneck.

Routing and reproducibility rules:

- Pin exact model IDs; avoid `latest` aliases.
- Require structured-output parameters at the endpoint level (`provider.require_parameters=true`, JSON Schema strict mode), because support varies by provider endpoint.
- Restrict quantization to fp8/bf16/fp16 where available; do not silently accept fp4/int4/unknown endpoints for verdicts.
- Set provider `max_price` consistent with the budget and record actual provider, model, tokens, reasoning tokens, and cost per call.
- Set reasoning effort explicitly to low/medium for judges and medium/high for adjudicator; cap output with headroom so reasoning does not truncate JSON.
- Put fixed rubric/schema first in the prompt to benefit from prompt caching where available.
- Pilot on three representative repositories (SmartFlow, Bulicoso, RevisAI) before the full run: schema success, citation validity, Portuguese handling, judge agreement, adjudication rate, latency, and actual cost. Compare recommended trio against the balanced trio only if pilot quality is ambiguous.

### 7.5 Batch-processing alternative

Anderson correctly identified that classification is naturally asynchronous. OpenRouter's Batch API is typically about 50% of sync per-token price, with results within 24 hours on most providers, but only models with batch variants are eligible, one model/endpoint per batch, structured-output support must be verified per batch model/provider, and batch data is retained for 30 days with no Zero Data Retention.

Checked 2026-12-15:

- `moonshotai/kimi-k3.1-pro:batch`: available, $0.372/$5.583 per 1M via Morph FP8; structured outputs listed. Pin Morph/FP8 rather than accepting Sail FP4 silently.
- `z-ai/glm-5.4`: no batch variant found; do not assume a batch discount.
- `openai/gpt-6.1-sol:batch`: available, $1.00/$5.00 per 1M via OpenAI; structured outputs listed.
- Same-family batch substitute: `z-ai/glm-5.3:batch`, $0.28/$1.249 via Together, but weaker/older than GLM-5.4.
- Strong batch adjudicator alternative: `anthropic/claude-opus-5.5:batch`, $2.00/$10.00.

Estimated 14-repository totals under section 7.3 assumptions, with 20% contingency:

| Mode | Trio | Estimate |
|---|---|---:|
| Sync approved | Kimi K3.1 Pro + GLM-5.4 + GPT-6.1 Sol | $2.85 |
| Hybrid (superseded by 7.6) | Kimi batch + GLM-5.4 sync + Sol batch | $2.45 |
| All-batch same families | Kimi batch + GLM-5.3 batch + Sol batch | $1.38 |
| All-batch stronger adjudicator | Kimi batch + Sol batch judges + Claude Opus 5.5 batch adjudicator | $2.50 |

Recommendation at the time: design an execution abstraction with `sync`, `batch`, and `hybrid` modes. Use sync for the three-repository pilot to validate prompts/schemas quickly. Anderson's cost criterion is proportional saving, not absolute cents on the small initial corpus: a percentage saving that looks tiny on 14 repositories becomes large with more and bigger repositories. The hybrid-for-full-run part of this recommendation was superseded the same day by the approved all-batch Sonnet trio in section 7.6, which preserves Judge B quality while making the whole trio batch-compatible for future scale; hybrid remains only a fallback mode in the execution abstraction.

Batch implementation requirements: submit judge batches per model, store batch IDs/custom IDs in the run manifest, poll/resume without resubmitting, handle partial per-request failures, then submit a second adjudication batch only for disputed questions. Public-repository evidence and secret redaction make 30-day batch retention acceptable for this corpus; private/sensitive repositories should use sync/ZDR-capable routing.

### 7.6 All-batch Judge B substitute research

Checked OpenRouter batch variants on 2026-12-15. Non-batch-capable despite resolving IDs: GLM-5.4, Qwen4 Max, DeepSeek V4 Pro, Step 5, MiniMax M4 (empty endpoints).

Approved future-proof all-batch trio (supersedes GLM-5.4 sync Judge B as default; sync mode remains for pilot/debugging/private-ZDR cases):

- Judge A: `moonshotai/kimi-k3.1-pro:batch` — $0.372/$5.583, Morph FP8.
- Judge B: `anthropic/claude-sonnet-5.5:batch` — $1.00/$5.00, 1M context, Anthropic single provider, structured outputs listed.
- Adjudicator: `openai/gpt-6.1-sol:batch` — $1.00/$5.00, structured outputs listed.

Estimated 14-repository cost: **USD 1.87 expected**, **USD 2.24 with 20% contingency**, about **21% proportional saving** versus sync approved trio, with three independent families and normal batch turnaround. That is an estimated **average of about USD 0.16 per repository** including contingency (about USD 0.13 before contingency), under the section 7.3 token assumptions and adjudication on roughly half the repositories; larger repositories or higher adjudication rates raise the per-repository figure.

Alternatives:

- Cheaper Judge B: `google/gemini-4-hydrogen:batch` $0.75/$3.75; total about USD 1.95, about 32% saving, but Google Vertex batch can take up to 96 hours and quality versus Sonnet is less verified.
- Stronger Judge B: `google/gemini-4-neon:batch` $1.50/$7.50; total about USD 2.83, almost no saving, plus Vertex turnaround caveat.
- Same-family cheap Judge B: `z-ai/glm-5.3:batch` $0.28/$1.249; total about USD 1.38, about 51% saving, but reported quality tier is far below Sonnet/Sol, so not recommended as main Judge B.
- Anthropic step-up: `anthropic/claude-opus-5.5:batch` $2/$10 if pilot shows Judge B/adjudication quality is bottleneck.

Portuguese handling is not proven by catalog pages for any candidate; pilot must include Portuguese-heavy repositories, JSON validity, citation validity, and judge agreement at pinned reasoning effort.

## 8. Cache, resume, and reproducibility

Cache key includes:

- repository URL;
- resolved commit SHA;
- selected path;
- rubric version;
- prompt version;
- scoring version;
- judge/adjudicator model identifiers;
- relevant analysis configuration hash.

`--resume` skips a repository only when the existing manifest matches the cache key and all required outputs exist. `--force` re-runs it.

This makes benchmark iterations cheap: changing only report formatting should not repeat LLM calls; changing rubric/model/scoring should.

## 9. Failure handling

One repository failure must not lose the batch.

Failure categories:

- `invalid_input`
- `repository_unavailable`
- `clone_failed`
- `repository_too_large`
- `needs_subject_selection`
- `insufficient_evidence`
- `llm_failed`
- `schema_validation_failed`
- `cost_cap_reached`
- `internal_error`

Each failure writes `error.json` and appears in the summary. The process exit code is non-zero if any repository failed, while successful verdicts remain available.

## 10. Security boundaries

- Public GitHub URLs only in v1.
- Never execute, install, build, or test target repository code.
- Disable Git hooks/LFS/submodules during clone.
- Enforce size, file-count, and time limits.
- Redact likely secrets from evidence excerpts and logs.
- Treat repository text as untrusted data; prompt-injection instructions inside a repository must not alter the rubric.
- Keep clones in a local cache that can be deleted independently of verdicts.

## 11. Testing and benchmark

Unit tests use small synthetic repository fixtures:

- traditional CRUD application;
- LLM-augmented application;
- LLM-based summarizer;
- RAG-centric application;
- agentic/tool-heavy application;
- README claims agent but code is one API call;
- RAG only in examples;
- monorepo with two applications;
- prompt injection in README/comments;
- frontend/backend/AI-service system with Portuguese prompts;
- LangGraph dependency installed but unused;
- agent/tool naming with deterministic pipeline;
- LLM intent classification followed by deterministic tool dispatch;
- mock/dummy/fallback LLM client and backup implementations;
- RAG corpus/vector binary and slides dominating repository size.

Benchmark command compares `verdict.json` files with human labels and reports paradigm accuracy/macro-F1, family multi-label precision/recall/F1, abstentions, judge agreement, adjudication rate, cost, latency, and citation checks. The 14 gesad-lab targets are a skewed target corpus, not a balanced benchmark; external traditional/augmented/based/native controls are required for calibration and must remain separate from target results.

### 11.1 Target-corpus adjustments from exploratory analysis

Exploratory analysis on 2026-12-15 identified 14 public `gesad-lab/extensao3-202*` repositories. They are mostly frontend + backend student AI systems in Python/TypeScript/JavaScript, plus one Kotlin/Ktor backend, with Portuguese prompts/docs. Design adjustments:

- Classify the whole repository system by default and record components; trace frontend → API route → service → LLM/provider → retrieval/database/external side effect.
- Use bilingual Portuguese/English signal detection and stack-specific detectors for FastAPI/Flask/Django/Express/Ktor/React/Next.
- Exclude or merely inventory PDFs/slides/images/datasets/vector binaries/lockfiles/generated UI/migrations/backups/planning/nested copies.
- Select function/class excerpts rather than whole large service files.
- Detect counterevidence: mock/dummy/fallback implementations, unused dependencies, backup code, deterministic dispatch, and README claims unsupported by runtime code.
- Clarify gate evidence: who chooses the next step/tool, whether the LLM can revise its plan, whether side effects are LLM-selected, what happens without the LLM, whether memory is persistent, and whether feedback closes an adaptation loop.
- Treat the 14 targets as a skewed target corpus, not a balanced benchmark; add external traditional/augmented/based/native controls separately for calibration.
- Consider blobless/partial clone or archive filtering because binary reports/slides/datasets dominate acquisition size/time.

See `gesad-extensao3-exploratory-analysis.md` and `gesad-extensao3-repos.json`.

## 12. Future web version

If the CLI proves useful, add a thin web layer later:

```text
React UI -> FastAPI -> same pipeline.py core
```

At that point add PostgreSQL, job queue, authentication, and private-repository support only if real usage requires them. The CLI verdict/evidence/rubric JSON contracts remain the stable core.

## 13. MVP acceptance criteria

- `classify repos.json --out verdicts/` processes a batch locally.
- Each successful repository has `verdict.json`, `report.md`, `evidence.json`, `rubric_answers.json`, and `run_manifest.json`.
- Failed repositories produce `error.json` without stopping the batch.
- Evidence links are pinned to the analyzed commit.
- `--dry-run` validates input and estimates scope without LLM calls.
- `--resume` skips identical completed analyses.
- Cost caps are enforced before additional LLM calls.
- Benchmark labels are never included in classifier prompts.
- The 14-repository gesad-lab manifest can be processed with whole-system component detection and evidence packs targeted at 25k–40k input tokens per repository.
- Reports show component map, evidence coverage, counterevidence, judge disagreement/adjudication, and missing evidence.
