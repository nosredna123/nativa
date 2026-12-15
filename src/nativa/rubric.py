"""Rubric v1 question identifiers and dimension mapping."""

GATE_QUESTIONS = tuple(f"GATE-{index:02d}" for index in range(1, 9))

DIMENSIONS: dict[str, tuple[str, str, str]] = {
    "orchestration": ("ORCH-01", "ORCH-02", "ORCH-03"),
    "tool_use": ("TOOL-01", "TOOL-02", "TOOL-03"),
    "knowledge_integration": ("KNOW-01", "KNOW-02", "KNOW-03"),
    "context_memory": ("MEM-01", "MEM-02", "MEM-03"),
    "governance": ("GOV-01", "GOV-02", "GOV-03"),
    "observability_provenance": ("OBS-01", "OBS-02", "OBS-03"),
    "adaptivity": ("ADAPT-01", "ADAPT-02", "ADAPT-03"),
    "multimodality": ("MULTI-01", "MULTI-02", "MULTI-03"),
}

FAMILY_QUESTIONS = {
    "agentic": "FAM-AGENTIC",
    "rag_centric": "FAM-RAG",
    "tool_heavy": "FAM-TOOL",
    "governance_critical": "FAM-GOVERNANCE",
    "memory_intensive": "FAM-MEMORY",
    "workflow_centric": "FAM-WORKFLOW",
}

QUESTION_IDS = (
    GATE_QUESTIONS
    + tuple(question for questions in DIMENSIONS.values() for question in questions)
    + tuple(FAMILY_QUESTIONS.values())
)
