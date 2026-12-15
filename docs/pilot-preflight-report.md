# NATIVA pilot preflight report

**Date:** 2026-12-15  
**NATIVA base:** `main` at `78478f2ce444f2738a8e563af8e40859a38c9afc`  
**Scope:** no-spend evidence preflight after PR #6 evidence-noise fix  
**Paid calls:** none

## Summary

All three pilot evidence packs are schema-valid, permalinks use the pinned commit SHAs, and no likely secret pattern remained in the generated packs.

| Repository | Commit | Evidence | Files selected | Est. tokens | Runtime code | Counterevidence | Missing areas |
|---|---|---:|---:|---:|---:|---:|---|
| SmartFlow-WhatsApp-AI | `2bb4170` | 63 | 29 | 11,994 | 56 | 3 | observability |
| Bulicoso | `719b0b1` | 116 | 67 | 25,406 | 105 | 15 | none |
| RevisAI | `b42f60e` | 31 | 14 | 6,641 | 21 | 8 | knowledge_rag, governance, observability |

Total estimated evidence tokens: **44,041**.

## Before/after evidence-noise fix

| Repository | Before | After | Main change |
|---|---:|---:|---|
| SmartFlow | 58 excerpts / 11,400 tokens | 63 excerpts / 11,994 tokens | Broader LLM-call signals increased runtime evidence. |
| Bulicoso | 157 excerpts / 38,156 tokens | 116 excerpts / 25,406 tokens | Frontend evidence capped at 12; README/package metadata capped. |
| RevisAI | 72 excerpts / 15,851 tokens | 31 excerpts / 6,641 tokens | `.planning` excluded; tests/docs/frontend capped; LLM-call signal now present. |

## Per-repository findings

### SmartFlow-WhatsApp-AI

- Schema errors: 0.
- Permalink SHA check: pass.
- Secret-pattern hits: 0.
- Tiers: runtime_code 56, runtime_config 3, package_metadata 3, readme 1.
- Signals include llm_call 25, prompt 21, llm_provider 19, memory_context 18, knowledge_rag 10, tool_use 10, workflow_queue 7, orchestration 3, governance 2.
- Missing tracked area: observability.
- Assessment: strong pilot evidence pack; runtime-heavy and suitable for testing dynamic-control gate questions.

### Bulicoso

- Schema errors: 0.
- Permalink SHA check: pass.
- Secret-pattern hits: 0.
- Tiers: runtime_code 105, tests 3, readme 4, package_metadata 4.
- Top paths: Backend 101 excerpts, frontend 12 excerpts, requirements.txt 3 excerpts.
- Signals include knowledge_rag 43, llm_provider 30, multimodality 29, memory_context 24, prompt 21, orchestration 21, governance 12, llm_call 7, observability 3, tool_use 1.
- Missing tracked areas: none.
- Assessment: still the largest pack, but now backend-dominated and within the 40k target evidence budget. Tool-use signal is weak, which is useful borderline evidence rather than a preflight failure.

### RevisAI

- Schema errors: 0.
- Permalink SHA check: pass.
- Secret-pattern hits: 0.
- Tiers: runtime_code 21, tests 3, architecture_doc 3, readme 3, package_metadata 1.
- Top paths: back-end 18 excerpts, front-end 12 excerpts, README.md 1 excerpt.
- Signals include llm_provider 13, counter_mock_fallback 8, multimodality 5, llm_call 3, prompt 3, tool_use 3, adaptivity 3, orchestration 2.
- Missing tracked areas: knowledge_rag, governance, observability.
- Assessment: much cleaner after excluding `.planning`; LLM-call evidence is now present. Small pack is acceptable for a deterministic-workflow control case, but judges may answer several dimensions as absent/unknown.

## Readiness decision

**Ready for paid sync pilot authorization** under the pilot design caps:

- total hard cap: USD 2.00;
- per-repository cap: USD 0.75;
- stop on schema, citation, tier-cap, secret, commit-mismatch, or cost failure;
- no retry after a paid schema/citation failure without Anderson's ruling.

This report does not authorize spending. It records that the no-spend preflight passed after the evidence-noise fix.
