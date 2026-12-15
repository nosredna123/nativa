# Exploratory analysis — gesad-lab `extensao3-202*` repositories

**Date:** 2026-12-15  
**Scope:** Public repositories under `gesad-lab` whose names start with `extensao3-202`  
**Method:** Exact-HEAD shallow snapshots; read-only static inventory and signal analysis. Repository code was not executed.  
**Input manifest:** `gesad-extensao3-repos.json` with exact commit SHAs.

## Executive conclusion

The MVP idea is **highly feasible for this corpus**, but the corpus changes several design assumptions.

- GitHub search shows **14 repositories**, not 15.
- All 14 are student-built AI applications, mostly split into frontend + backend, sometimes plus an AI service.
- LLM evidence is concentrated in a small number of backend service/route/schema files, so evidence packs of roughly **25k–40k input tokens per repository** are realistic.
- Most systems appear, preliminarily, to be **LLM-based** rather than LLM-native: deterministic application code calls an LLM for generation, extraction, classification, or chat.
- **SmartFlow-WhatsApp-AI** is the strongest LLM-native candidate because it combines an agent, LLM-selected tools, RAG knowledge retrieval, conversation history, WhatsApp webhook workflow, feedback tool, and multimodal handling.
- Bulicoso, Synapse, and SoFiA are useful borderline cases: intent classification/routing, RAG, external side effects, or deterministic tool dispatch may look agentic without giving the LLM dynamic control.
- There is **no traditional-application negative** in the corpus and probably few clear LLM-augmented cases. That is fine for classifying these targets, but weak for validating the classifier generally. External control repositories should be added for benchmark calibration, kept separate from the target corpus.

## Corpus inventory

| Repository | HEAD | Files | Size | Text tokens est. | Main shape |
|---|---|---:|---:|---:|---|
| team_01 Uecencontra | `56c95468` | 100 | 3.10 MB | 16.9k | React Native + Kotlin/Ktor |
| team_02 EstudaAI | `00ceb83a` | 119 | 3.58 MB | 63.0k | Next + Express + Flask AI service |
| team_03 Career-Path-AI | `65340a69` | 150 | 0.81 MB | 105.8k | React + FastAPI |
| team_04 Bulicoso | `719b0b1e` | 903 | 11.06 MB | 297.0k | React + FastAPI + medication corpus/Chroma |
| team_05 Ecoroteiro | `df44b480` | 53 | 5.98 MB | 28.8k | React + FastAPI |
| team_07 Research-Flow | `13f8ee0c` | 160 | 1.74 MB | 100.7k | Next + Django |
| team_08 ExamForge | `34c7c0ed` | 40 | 4.11 MB | 11.9k | React + FastAPI |
| team_09 SoFiA | `a6eaad8a` | 207 | 1.40 MB | 119.3k | React + FastAPI monorepo |
| team_10 Synapse | `b3f606e4` | 62 | 1.61 MB | 41.1k | React + FastAPI |
| team1 FoodGuard | `afacdd51` | 214 | 4.75 MB | 97.6k | React + Django/DSPy |
| team2 RevisAI | `b42f60eb` | 82 | 6.07 MB | 68.9k | React + Express/Firebase |
| team3 Interview | `9d78b1b3` | 59 | 1.83 MB | 30.6k | React + FastAPI |
| team4 SmartFlow | `2bb4170f` | 76 | 28.44 MB | 47.6k | Python/FastAPI/Flask + interface |
| team5 ENEMBot | `073df639` | 127 | 0.89 MB | 108.1k | Next + FastAPI |

Totals: **2,352 files**, **75.37 MB**, approximately **1.14M text tokens** if all readable text were sent. Median repository: **110 files**, **3.34 MB**, approximately **66k text tokens**. Whole-repository prompting would therefore be wasteful and noisy; selective evidence is essential.

## Structural findings

### 1. The classification subject is the whole system, not a subproject

Twelve repositories have two to four manifest-defined components. Typical boundaries are:

```text
frontend → backend API → LLM service/provider
                     → database/vector store/external API
```

Classifying only the frontend would miss the LLM architecture. Classifying only the backend would miss whether the LLM is central or optional in the user-facing application. The MVP should therefore classify the **repository-level system**, while recording components and tracing cross-component evidence.

Only use `path` subject selection when a repository contains multiple independent applications. That is not the dominant pattern here.

### 2. Stacks are narrow enough for a focused MVP

Observed stacks:

- Python: FastAPI, Flask, Django.
- TypeScript/JavaScript: React, Next.js, Vite, Express, Firebase/Supabase.
- Kotlin/Ktor in Uecencontra.
- Manifests: `package.json`, `requirements.txt`, `pyproject.toml`, Gradle files.
- LLM access: direct Gemini/Groq/OpenAI-style SDKs, LangChain, DSPy in FoodGuard, provider factories in SoFiA/SmartFlow.
- Knowledge: Chroma, pgvector, embeddings, Supabase.
- External tools/side effects: WhatsApp/Evolution API, Jira, Google Maps, Open Food Facts, Firebase/Supabase.

The signal dictionary must be bilingual Portuguese/English. Prompts, identifiers, README files, and domain terms are frequently Portuguese.

### 3. Noise is predictable and excludable

Large or misleading content includes:

- PDFs, slides, reports, images, and team photos.
- Bulicoso's 720 medication text files and committed Chroma binary data.
- SmartFlow's approximately 24 MB of slides/reports.
- Generated shadcn/Radix UI components.
- Database migrations.
- Lockfiles.
- Backup/teste/planning folders, especially ENEMBot's repeated LLM-service backups.
- A nested integration copy inside Bulicoso's frontend.
- Mock/fallback/dummy implementations in every repository by broad signal search.

These should be inventoried, not sent wholesale. Documentation PDFs may be sampled as supporting intent evidence, but runtime code remains primary.

### 4. Engineering maturity signals are weak

- README present in 13/14 repositories.
- No GitHub Actions workflows found.
- Test files concentrated in only two repositories: FoodGuard and RevisAI.
- Docker files in several repositories, but deployment evidence is inconsistent.
- No committed `.env` file was found by filename inventory.
- Runtime observability signals for LLM tracing are essentially absent.
- Governance signals are mostly authentication/authorization, not LLM guardrails, approval, audit, or policy enforcement.

This supports keeping governance/observability as maturity/confidence dimensions rather than automatic LLM-native gate failures.

## Architecture-signal findings

Broad runtime-signal presence across 14 repositories:

| Signal | Repositories with runtime hits | Interpretation |
|---|---:|---|
| Provider SDK/model names | 14 | Every target uses or references an LLM provider. |
| LLM call patterns | 13 | Runtime integration is usually explicit. |
| Prompt patterns | 11 | Prompts are often embedded in services. |
| RAG/knowledge | 6 | Strongest family signal in the corpus. |
| Agent/orchestration words | 6 | Often naming, not dynamic control. |
| Tool-use patterns | 3 | Genuine LLM tool selection is rare. |
| Memory/context | 7 | Usually chat history, not persistent semantic memory. |
| Governance words | 11 | Mostly auth; weak LLM-specific governance. |
| Observability | 0 runtime | No meaningful LLM tracing evidence. |
| Adaptivity words | 10 | Mostly personalization/feedback UI, not self-adaptation. |
| Multimodal | 7 | Voice/Whisper, vision, barcode, audio. |
| Workflow/queue | 3 | Webhooks and deterministic pipelines. |
| Mock/fallback | 14 | Important counterevidence and completeness signal. |

Critical semantic distinctions for the rubric:

1. **Dependency is not use.** EstudaAI and Synapse depend on LangGraph, but no `StateGraph` usage was found.
2. **Agent naming is not agency.** Interview has `agent.py` and functions named `tool_*`, but the pipeline appears deterministic.
3. **Deterministic dispatch is not LLM tool choice.** SoFiA classifies intent with an LLM, then application code selects/executes tools.
4. **External side effect is not necessarily tool-heavy agency.** Synapse creates Jira issues through deterministic code after RAG/generation.
5. **Auth is not LLM governance.** Governance evidence should require policy, guardrails, approval, audit, moderation, or constrained execution around LLM behavior.
6. **Feedback/personalization is not self-adaptation** unless it changes future model behavior, prompts, retrieval, routing, or policy through a closed loop.
7. **Mock/fallback paths matter.** They can show optionality, incomplete integration, or graceful degradation; judges must distinguish these.

## Preliminary per-repository reading

These are exploratory hypotheses, not final verdicts.

| Repository | Preliminary paradigm | Dominant traits | Evidence note |
|---|---|---|---|
| Uecencontra | LLM-augmented / LLM-based | Chat, maps workflow | Groq chatbot plus deterministic local/map logic. |
| EstudaAI | LLM-based | RAG-centric, multimodal | LangChain chains, Chroma/embeddings, Whisper; LangGraph appears unused. |
| Career-Path-AI | LLM-based | Workflow-centric | Deterministic resume/trail/interview services calling Gemini/OpenAI. |
| Bulicoso | LLM-based / borderline native | RAG-centric, governance-critical domain | Intent routing, medication RAG, scheduling; health domain raises governance importance. |
| Ecoroteiro | LLM-based | RAG trait, personalization | Groq generation over route knowledge/profile. |
| Research-Flow | LLM-based | Workflow-centric | Explorer/analyzer/writer deterministic modules. |
| ExamForge | LLM-based | RAG-centric | LangChain/Chroma question generation. |
| SoFiA | LLM-based / borderline native | Tool-heavy, workflow, memory | LLM intent extraction + deterministic finance tools + history. |
| Synapse | LLM-based / borderline native | RAG, tool-heavy, workflow, multimodal | RetrievalQA, Whisper, deterministic Jira creation. |
| FoodGuard | LLM-based | Governance-critical trait, multimodal | DSPy signatures, health profile/context, barcode/Open Food Facts, safety assessment. |
| RevisAI | LLM-based / augmented | Workflow | AI provider generates flashcards inside deterministic study workflow. |
| Interview | LLM-based | Workflow, multimodal trait | Groq pipeline with functions named tools/agent. |
| SmartFlow | LLM-native candidate | Agentic, tool-heavy, RAG, workflow, memory | `create_agent`, LLM-selected knowledge/feedback tools, history, WhatsApp webhook. |
| ENEMBot | LLM-based | Memory/adaptivity traits, multimodal | LangChain chat, question bank, voice; backups/mock client complicate evidence. |

Expected distribution is therefore skewed: approximately one strong LLM-native candidate, three borderline cases, and the rest mostly LLM-based. This is scientifically interesting, but threshold calibration on this corpus alone would overfit.

## Feasibility assessment

### Feasible now

- Public GitHub acquisition and exact-SHA snapshots.
- Static inventory for Python/TypeScript/JavaScript/Kotlin.
- Manifest and dependency extraction.
- Bilingual signal detection.
- Evidence excerpt selection from backend services/routes/schemas/config plus frontend API/chat surfaces.
- Two-judge rubric answering with adjudication.
- Deterministic scoring and report generation.

### Cost feasibility

Whole-corpus text is about 1.14M tokens, but a disciplined evidence pack should be about 25k–40k input tokens per repository. For 14 repositories:

- One judge: roughly 350k–560k input tokens.
- Two judges: roughly 700k–1.12M input tokens.
- Adjudication only on disputed questions.
- Output: structured answers for 38 questions per judge.

That remains low-cost with reasonably priced models, especially compared with Neuron-scale experimentation.

### Main risks

1. **Corpus bias:** all targets are AI student projects; no traditional negative.
2. **Label validity:** human ground truth does not yet exist; preliminary readings must not become hidden labels.
3. **False agency:** names, dependencies, and README claims can inflate agentic/tool scores.
4. **Incomplete implementations:** mocks, backups, dummy clients, and unused dependencies are common.
5. **Cross-service tracing:** evidence must connect UI/API/service/provider/database/external effects.
6. **Portuguese evidence:** judges and signal extraction must handle Portuguese well.
7. **Data sensitivity:** health/finance prompts and user-context schemas require redaction and no code execution.
8. **Acquisition cost:** shallow cloning all repositories took about four minutes, mostly because of binary/report assets. Partial/blobless clone plus selected-blob fetching should be considered.

## Recommended MVP design adjustments

1. **Change corpus size from 15 to 14** and pin exact SHAs in the input manifest.
2. **Classify the whole repository system by default**, recording frontend/backend/AI-service components.
3. **Add a component/evidence graph:** frontend call → API route → service → LLM/provider → retrieval/database/external side effect.
4. **Use function/class excerpts, not whole files**, for large service files such as Synapse `main.py` and ENEMBot backups.
5. **Exclude by default:** PDFs/slides/images/datasets/vector binaries/lockfiles/generated UI/migrations/backups/planning/nested copies. Inventory them and sample only when needed.
6. **Add bilingual signal rules** and stack-specific detectors for FastAPI/Flask/Django/Express/Ktor/React/Next.
7. **Add counterevidence detectors:** mock, dummy, fallback, unused dependency, backup implementation, TODO/not implemented, deterministic dispatch.
8. **Clarify rubric gate questions** around:
   - Who chooses the next step?
   - Who chooses the tool?
   - Can the LLM change the plan based on intermediate results?
   - Are side effects LLM-selected or deterministic?
   - What happens if the LLM is unavailable?
   - Is memory merely chat history or persistent, retrievable state?
   - Does feedback close an adaptation loop?
9. **Keep governance/observability as maturity/confidence**, while flagging governance-critical domains such as health and finance.
10. **Add external benchmark controls** separate from targets: traditional, LLM-augmented, clear LLM-based, and clear LLM-native repositories.
11. **Create human labels independently** before tuning thresholds; use disagreement/adjudication records as research data.
12. **Optimize acquisition** with blobless/partial clone or archive filtering so slides/datasets do not dominate clone time.
13. **Report evidence coverage and unknowns prominently**, especially where README claims exceed runtime code.

## Bottom line

Proceed with the MVP. The corpus is small, public, structurally repetitive, and evidence-concentrated, which makes the local CLI design feasible. The main adjustment is conceptual: this is not a balanced benchmark of all paradigms; it is a **target corpus of student AI systems**, mostly LLM-based, with a few valuable borderline/native cases. The classifier should be designed to resist inflated agent/RAG/governance claims and to explain, with cited runtime evidence, why most of these systems may not yet be LLM-native.
