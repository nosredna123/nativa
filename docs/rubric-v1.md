# LLM-Native Classifier — Rubric v1

**Status:** Approved by Anderson on 2026-12-15; weights/thresholds remain initial hypotheses for benchmark calibration  
**Purpose:** Define the objective questions the LLM answers from the evidence pack, and how deterministic code computes the verdict from those answers.

## 1. Core principle

The LLM does **not** receive the whole repository and does **not** directly choose the final verdict.

Pipeline:

```text
repository snapshot
  -> deterministic inventory and signal extraction
  -> selected cited evidence pack
  -> LLM answers fixed rubric questions with evidence IDs
  -> validator checks citations, evidence tiers, and schema
  -> deterministic scoring computes paradigm, dimensions, families, confidence
  -> report renderer explains the computed verdict
```

The LLM's job is semantic judgment about architectural role: for example, whether code merely calls an LLM for text generation or whether LLM output dynamically controls the next action.

Deterministic code owns:

- evidence selection;
- citation validation;
- evidence-tier caps;
- score aggregation;
- paradigm gate logic;
- family thresholds;
- confidence/coverage calculation;
- final verdict construction.

## 2. Answer scale

Each question is answered with:

```json
{
  "question_id": "ORCH-01",
  "status": "present",
  "strength": 3,
  "evidence_ids": ["E014", "E021"],
  "counterevidence_ids": [],
  "confidence": 0.88,
  "rationale": "The runtime loop decomposes the task and selects the next action from model output."
}
```

Strength:

| Value | Meaning |
|---:|---|
| 0 | Absent |
| 1 | Incidental, isolated, optional, example-only, or weakly integrated |
| 2 | Integrated into the runtime architecture |
| 3 | Central/dominant; core behavior depends on it |
| unknown | Evidence pack does not allow a responsible answer |

Rules:

- Positive strength requires cited evidence.
- Metadata/commit evidence alone cannot justify strength 2 or 3 for architectural gate/family questions.
- README/topic claims alone normally justify at most strength 1.
- Examples/tests alone normally justify at most strength 1 for the main application.
- Unknown is preferable to guessing.

## 3. Gate questions: paradigm classification

| ID | Objective question |
|---|---|
| GATE-01 | Is an LLM invoked in the selected subject's runtime path, rather than only in development tools, tests, examples, or documentation? |
| GATE-02 | Does the application's main output or core behavior depend on LLM inference? |
| GATE-03 | Does LLM output dynamically influence control flow, such as choosing the next action, branch, tool, agent, or workflow step? |
| GATE-04 | Does the system use LLM reasoning for task decomposition, planning, replanning, delegation, or iterative problem solving? |
| GATE-05 | Is LLM reasoning deeply integrated with contextual knowledge, retrieval, memory, or environment observations during execution? |
| GATE-06 | Does the LLM select, parameterize, or sequence tool/API/service execution as part of core behavior? |
| GATE-07 | If the LLM feature were removed, would a substantial deterministic application remain with its core workflow intact? |
| GATE-08 | Is the LLM mainly an optional/supporting feature attached to a traditional deterministic workflow? |

GATE-07 and GATE-08 are counterevidence questions: high strength argues against LLM-native classification.

## 4. Dimension questions

### Orchestration

| ID | Objective question |
|---|---|
| ORCH-01 | Is there a multi-step reasoning/execution loop whose next step depends on prior model output or observations? |
| ORCH-02 | Is work decomposed or delegated among agents, planners, executors, critics, or specialized roles? |
| ORCH-03 | Can execution be dynamically routed, replanned, retried with a changed strategy, or repaired at runtime? |

### Tool-use

| ID | Objective question |
|---|---|
| TOOL-01 | Are tools exposed through typed schemas, function calling, MCP, or structured tool interfaces? |
| TOOL-02 | Is tool execution broad or central enough that core behavior depends on external actions/data access through tools? |
| TOOL-03 | Are tool permissions, sandboxing, validation, timeouts, retries, or recovery mechanisms implemented? |

### Knowledge integration / RAG

| ID | Objective question |
|---|---|
| KNOW-01 | Is there an ingestion/indexing pipeline for external or domain knowledge, such as embeddings, vector search, or structured retrieval? |
| KNOW-02 | Is retrieved knowledge used in the runtime reasoning path, rather than only in examples or offline preparation? |
| KNOW-03 | Are grounding, citations, source provenance, freshness, or index/version controls implemented? |

### Context and memory

| ID | Objective question |
|---|---|
| MEM-01 | Is conversational/session context explicitly managed beyond a single prompt? |
| MEM-02 | Is there persistent memory across sessions, users, tasks, or runs? |
| MEM-03 | Are memory policies implemented for summarization, forgetting, versioning, privacy, relevance decay, or retrieval? |

### Governance

| ID | Objective question |
|---|---|
| GOV-01 | Are policies, guardrails, validators, output constraints, or safety checks enforced around LLM behavior? |
| GOV-02 | Are human-in-the-loop approval, access control, or permission boundaries implemented for consequential actions? |
| GOV-03 | Are auditability, compliance, explainability, or domain-risk controls central architectural concerns? |

### Observability and provenance

| ID | Objective question |
|---|---|
| OBS-01 | Are prompts, model calls, tool calls, agent steps, costs, latency, or errors traced with run/step identifiers? |
| OBS-02 | Can an execution be reconstructed or replayed from logs, checkpoints, retrieved sources, and decision provenance? |
| OBS-03 | Are evaluation, monitoring, drift detection, feedback analysis, or quality gates implemented? |

### Adaptivity

| ID | Objective question |
|---|---|
| ADAPT-01 | Does the system adapt behavior from feedback, outcomes, user corrections, or evaluation signals? |
| ADAPT-02 | Does it dynamically route among models, tools, prompts, strategies, or fallback paths based on context or failure? |
| ADAPT-03 | Does it perform self-repair, plan revision, reflection, or learning that changes later execution? |

### Multimodality

| ID | Objective question |
|---|---|
| MULTI-01 | Are non-text inputs such as image, audio, video, or structured sensor/document data processed in the runtime path? |
| MULTI-02 | Are non-text outputs generated or coordinated as part of core behavior? |
| MULTI-03 | Is cross-modal reasoning central, rather than a simple file upload or transcription preprocessing step? |

## 5. Family-dominance questions

These questions prevent a family label from being assigned merely because a mechanism exists.

| ID | Objective question |
|---|---|
| FAM-AGENTIC | Is autonomous/semi-autonomous planning, delegation, and multi-step execution the dominant architectural emphasis? |
| FAM-RAG | Is retrieval-grounded knowledge access the dominant architectural emphasis? |
| FAM-TOOL | Is tool-mediated execution the dominant architectural emphasis? |
| FAM-GOVERNANCE | Is governance, risk control, auditability, or human oversight the dominant architectural emphasis? |
| FAM-MEMORY | Is persistent context/memory the dominant architectural emphasis? |
| FAM-WORKFLOW | Is durable workflow/state-machine execution with checkpoints, retries, replay, or plan repair the dominant architectural emphasis? |

## 6. How dimension scores are computed

For each dimension, deterministic code computes a weighted mean of known answers:

```text
dimension_score = sum(weight_i * strength_i / 3) / sum(weight_i for known answers)
coverage = known_weight / total_weight
```

Initial weights are equal within a dimension. Unknown answers do not count as zero; they reduce coverage and confidence.

Example:

```text
ORCH answers: 3, 2, 3
dimension_score = (3/3 + 2/3 + 3/3) / 3 = 0.89
coverage = 1.00
```

The report can display both normalized score `0.89` and strength-like score `2.67/3`.

## 7. How the paradigm verdict is computed

Initial gate logic, to be calibrated on benchmark repositories:

```text
runtime_core = GATE-01 >= 2
main_dependence = GATE-02 >= 2
dynamic_control = GATE-03 >= 2 or GATE-04 >= 2
deep_integration = GATE-05 >= 2 or GATE-06 >= 2
                   or max(knowledge, tool_use, context_memory) >= 0.67
deterministic_core_remains = GATE-07 >= 2
optional_support = GATE-08 >= 2
```

Classification:

| Verdict | Initial rule |
|---|---|
| Traditional | GATE-01 = 0 |
| LLM-augmented | Runtime LLM exists, but optional/supporting or deterministic core remains dominant; dynamic control is weak |
| LLM-based | Main output depends on LLM, but deterministic wrapper controls flow; dynamic control is weak |
| LLM-native | Runtime core + dynamic control + deep integration, without dominant optional/deterministic counterevidence |
| Borderline | Gate evidence conflicts or scores fall near thresholds |
| Insufficient evidence | Key gate questions are unknown or evidence coverage is too low |

This is intentionally rule-based. A simple average would allow many weak traits to compensate for the absence of LLM-driven control flow, which is central to the paper's definition.

## 8. How family scores are computed

Family score combines:

- 70% taxonomy-dimension profile from the paper's family mapping;
- 30% family-dominance answer.

```text
family_score = 0.70 * profile_score + 0.30 * (family_dominance_strength / 3)
```

Initial profiles:

| Family | Dimension profile |
|---|---|
| Agentic | Orchestration .35, Tool-use .20, Observability .15, Adaptivity .15, Context/memory .15 |
| RAG-centric | Knowledge .45, Observability .20, Governance .20, Orchestration .15 |
| Tool-heavy | Tool-use .45, Orchestration .25, Observability .20, Governance .10 |
| Governance-critical | Governance .45, Observability .25, Knowledge .15, Orchestration .15 |
| Memory-intensive | Context/memory .45, Governance .20, Observability .20, Orchestration .15 |
| Workflow-centric | Orchestration .35, Context/memory .25, Governance .20, Adaptivity .20 |

Initial labeling rule, to be calibrated:

- Primary family: highest score, at least `0.67`, with dominance strength at least `2`.
- Secondary family: score at least `0.55`, dominance strength at least `2`, or score within `0.12` of the primary.
- If paradigm is not LLM-native, family scores may be shown as weak traits, but official family labels are not assigned.
- Multimodality and self-adaptation are reported as cross-cutting traits.

## 9. Confidence computation

Confidence is not the LLM's self-reported confidence alone. Deterministic code combines:

- gate/dimension evidence coverage;
- proportion of primary runtime-code/config evidence;
- mean rubric-answer confidence;
- amount of counterevidence;
- unknown key questions;
- disagreement between models, when a second model is used;
- distance from classification thresholds.

Low confidence produces `borderline` or `insufficient_evidence` instead of forcing a label.

## 10. Worked example

Hypothetical evidence:

- Runtime agent loop decomposes tasks and chooses tools: GATE-01=3, GATE-03=3, GATE-04=3.
- Tools are typed and central: GATE-06=3, TOOL dimension=0.89.
- Retrieval exists but is secondary: KNOW dimension=0.44.
- Persistent memory is integrated: MEM dimension=0.67.
- Governance is present but not dominant: GOV dimension=0.44.
- Removing the LLM destroys the core workflow: GATE-07=0, GATE-08=0.

Computed verdict:

```text
Paradigm: LLM-native
Primary family: Agentic
Secondary family: Tool-heavy
Cross-cutting traits: self-adaptation if ADAPT is high
Maturity note: governance/observability may still be weak
```

The report must cite the evidence IDs behind every gate and family claim.

## 11. Calibration requirement

All weights and thresholds above are initial hypotheses. They must be calibrated against manually labeled benchmark repositories and frozen by rubric/scoring version before comparative evaluation. Changing weights after seeing benchmark results creates a new scoring version; it must not silently rewrite prior verdicts.
