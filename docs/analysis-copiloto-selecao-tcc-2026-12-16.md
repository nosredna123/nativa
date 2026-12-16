# NATIVA analysis: copiloto-selecao-tcc at v1.0-defesa

Run `2026-12-16_1149_copiloto-selecao-tcc_single_reference-default_balanced-v1.1`
classified https://github.com/Luccasoli/copiloto-selecao-tcc at tag
`v1.0-defesa`, pinned commit
`fb295a5fc566628347140159a63f47704b1c0bac`, under the current reference
default configuration (balanced v1.1). Cost was USD 0.193116925 under the
USD 0.50 cap.

## Verdict

- Paradigm: **llm_based**
- Confidence: 0.9213
- Judge agreement: 0.9474
- Material disputes: 2 (KNOW-02, FAM-TOOL), adjudicated
- Primary family: none (`family_status: not_applicable`, because family
  labels are assigned only to LLM-native verdicts under balanced v1.1)
- Highest family score: governance_critical 0.6103, followed by
  tool_heavy 0.3578, memory_intensive 0.2994, workflow_centric 0.2906,
  rag_centric 0.2819 and agentic 0.2217

Dimension scores: governance 0.778, observability/provenance 0.778,
tool use 0.556, context/memory 0.222, knowledge integration 0.167,
orchestration 0.111, adaptivity 0.111, multimodality 0.000.

Evidence comprised 87 items from 58 files (~40,114 estimated tokens),
almost entirely runtime code (85 items) plus 2 test items, spanning the
agent service, backend and both frontends.

## Reading the verdict

The system is clearly LLM-centred: judges found strong governance and
observability/provenance signals and meaningful tool use, consistent with
an agent service using LangGraph-style graphs, MCP adapters and audit /
evaluation flows. It did not, however, satisfy the balanced v1.1
LLM-native gates. Orchestration and adaptivity scores are low, knowledge
integration is weak (the evidence pack's only missing signal area was
knowledge/RAG, and KNOW-02 remained unknown after adjudication), and
context/memory evidence is limited. Under the Maia taxonomy as
operationalized here, that profile is an LLM-based application with
notably strong governance/observability traits, rather than an
LLM-native architecture whose runtime behaviour is predominantly
orchestrated, adaptive and knowledge-integrated around the model.

The governance_critical family score (0.6103) should be read as a trait
signal, not a family assignment: balanced v1.1 deliberately withholds
primary/secondary family labels from non-LLM-native verdicts.

## Overengineering caveat

**This classification alone does not prove overengineering.** NATIVA
measures architectural paradigm against a taxonomy; it does not measure
whether the architecture's complexity is justified by requirements,
users, scale, risk, maintainability, delivery cost or educational goals.
An `llm_based` verdict combined with strong governance/observability
machinery is compatible with several readings, including: deliberate
engineering for a sensitive selection process, a thesis artefact designed
to demonstrate techniques, future-proofing, or — possibly — complexity
beyond what the problem required. Distinguishing those requires evidence
outside this run: stated requirements and non-functional constraints,
actual usage and failure modes, simpler-baseline comparisons, maintenance
history, and human expert judgement. The verdict can motivate that
question; it cannot answer it.

## Limitations

- Single fresh run; stochastic judge variation means stability is unknown
  until repeated runs are compared.
- Evidence extraction is the reference keyword/regex ingestion (v1);
  signal-dense runtime code dominates the pack, so docs/config/tests are
  thinly represented.
- Knowledge integration coverage was partial (0.667) and KNOW-02 stayed
  unknown, so the RAG/knowledge reading is the least certain part.
- The pinned tree was reconstructed through the GitHub API/raw content
  with blob-hash verification; repository code was never executed.
