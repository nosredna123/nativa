# NATIVA pilot design

**Status:** design only; no paid pilot call is authorized by this document  
**Base:** NATIVA `main` at `4db0410` when designed  
**Purpose:** validate evidence quality, structured outputs, citations, Portuguese handling, judge agreement, adjudication, latency, and actual cost before the 14-repository run.

## 1. Pilot repositories

| Repository | Exact commit | Why it is in the pilot | Preliminary expectation, not a label |
|---|---|---|---|
| SmartFlow-WhatsApp-AI | `2bb4170f359b05a180b10fc3285f681c41897e95` | Strongest LLM-native candidate; agent/tools/RAG/memory/workflow signals | LLM-native candidate |
| Bulicoso | `719b0b1e76b9cbab2f312b8b82b80a29caea0bde` | Borderline RAG/health case; large corpus/noise; governance-sensitive domain | LLM-based or borderline |
| RevisAI | `b42f60eb3762e56bdc842b700f2c0837081c9de7` | Clearer deterministic workflow/control case; tests and frontend/backend separation | LLM-based or LLM-augmented |

Input file: `data/pilot-repos.json`. Benchmark labels are not included in classifier input.

## 2. No-spend preflight

Before any paid call:

1. Run the full test suite locally.
2. Validate `data/pilot-repos.json`.
3. Generate evidence packs only:

   ```bash
   nativa evidence data/pilot-repos.json --out pilot-verdicts/
   ```

4. Inspect each `evidence.json` for:
   - exact commit and permalink SHA;
   - runtime evidence for gate questions;
   - counterevidence;
   - secret redaction;
   - missing areas;
   - noise from datasets, planning folders, generated UI, backups, mocks, and unsupported README claims.
5. Record evidence-pack sizes. At design time, read-only local snapshots produced approximately:
   - SmartFlow: 58 excerpts, 24 files, 11.4k estimated evidence tokens, missing observability.
   - Bulicoso: 157 excerpts, 86 files, 38.2k estimated evidence tokens, no tracked missing area.
   - RevisAI: 72 excerpts, 34 files, 15.9k estimated evidence tokens, missing LLM-call/RAG/governance/observability signals.

RevisAI's missing LLM-call signal and Bulicoso's large evidence pack are pilot findings to inspect, not reasons to silently change the rubric.

## 3. Execution mode decision

Recommended pilot mode: **sync**, even though batch is the default for the full run.

Reason: the pilot is for debugging schema/citation/prompt failures quickly. Sync gives immediate feedback and avoids waiting up to a day to discover a deterministic validation bug. The full 14-repository run should return to all-batch for proportional cost saving after the pilot passes.

Models:

- Judge A: `moonshotai/kimi-k3.1-pro` in sync pilot; `moonshotai/kimi-k3.1-pro:batch` in full run.
- Judge B: `anthropic/claude-sonnet-5.5` in sync pilot; `anthropic/claude-sonnet-5.5:batch` in full run.
- Adjudicator: `openai/gpt-6.1-sol` in sync pilot; `openai/gpt-6.1-sol:batch` in full run.

The current CLI strips `:batch` for sync execution, so `examples/pilot.toml` can keep the approved batch model IDs while `--mode sync` is used.

## 4. Cost estimate and caps

Planning estimate from design-time evidence sizes, prompt overhead, two judges per repository, and adjudication on roughly half the repositories:

- Batch pilot estimate: about **USD 0.65** with contingency.
- Sync pilot estimate: about **USD 1.11** with contingency.
- Pilot hard cap: **USD 2.00 total**.
- Per-repository cap: **USD 0.75**.
- No retry after a paid schema/citation failure without Anderson's ruling, except a transport failure with no generation/cost.
- Recheck current OpenRouter prices and endpoint structured-output support immediately before launch; estimates are not quotes.

If projected cost exceeds USD 2.00 before launch, stop and revisit evidence budget or model choice.

## 5. Launch command, after explicit authorization

```bash
export OPENROUTER_API_KEY="..."
nativa classify data/pilot-repos.json \
  --config examples/pilot.toml \
  --mode sync \
  --out pilot-verdicts/ \
  --resume
```

Do not put the API key in the repository, config file, shell history shared with others, or chat.

## 6. Success criteria

The pilot passes only if all are true:

1. All three repositories complete without manual JSON repair.
2. Every judge returns exactly 38 answers.
3. 100% of cited evidence IDs exist.
4. No gate/family strength >= 2 rests only on weak evidence tiers.
5. Actual total cost <= USD 2.00 and each repository <= USD 0.75.
6. Judge agreement and disputes are recorded; adjudication runs only for disputed questions.
7. Portuguese evidence is interpreted without obvious language-driven errors in manual review.
8. SmartFlow is not classified below Bulicoso/RevisAI on dynamic-control gate questions without a documented evidence reason.
9. RevisAI is not promoted to LLM-native merely from workflow/agent naming.
10. Bulicoso's health-domain governance is not confused with implemented LLM governance.
11. Manifests record model IDs, mode, calls, usage/cost when provider returns them, disputes, cache key, rubric version, and prompt version.
12. A human review of key citations finds no fabricated or materially misleading citation.

## 7. Stop rules

Stop and report before further paid calls if any occurs:

- schema-invalid judge/adjudicator output;
- unknown or fabricated evidence citation;
- weak-tier cap violation;
- provider/model substitution or missing structured-output support;
- cost cap reached or provider cost unavailable in a way that prevents cap verification;
- evidence pack contains a likely unredacted secret;
- repository acquisition resolves to a different commit than pinned;
- judge disagreement is so broad that adjudication would effectively become a third full judge;
- verdict contradicts obvious runtime evidence in manual review.

## 8. Decision after pilot

| Outcome | Decision |
|---|---|
| Pass | Freeze prompt/rubric/config for the 14-repository all-batch run; estimate again from actual pilot tokens/cost. |
| Minor prompt/evidence issue | Fix deterministically, rerun only affected pilot repository with new authorization and cap. |
| Model/schema/citation failure | Do not scale; compare model/endpoint options and repeat pilot design. |
| Evidence-quality failure | Improve inventory/signals/excerpt selection before more judge spend. |
| Cost surprise | Recalculate proportional saving and model choice before full run. |

## 9. Artifacts to review

For each pilot repository:

- `evidence.json`
- `judge_a.json`
- `judge_b.json`
- `adjudicator.json`, if disputes occurred
- `verdict.json`
- `run_manifest.json`
- `metrics.json`
- `calls/<role>/request.json`, `prompt.md`, `response.json`, and `raw_response.json` for every judge/adjudicator call

Pilot artifacts are research evidence. Do not commit API keys, raw provider credentials, or unredacted secrets. Decide separately whether pilot verdict artifacts belong in Git or only in local/research storage.
