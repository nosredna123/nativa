"""Bilingual architectural signal patterns.

Signals guide evidence retrieval. Dependency or naming signals alone are not
positive architectural evidence; judges must inspect cited runtime excerpts.
"""

import re

SIGNAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "llm_provider": re.compile(r"\b(openai|anthropic|gemini|groq|ollama|huggingface|bedrock|vertexai)\b", re.I),
    "llm_call": re.compile(r"(chat\.completions|responses\.create|generate_content|generate_text|generate\w*\(|InvokeModel|invoke_model|bedrock-runtime|completion\(|invoke\(|ainvoke\(|create_agent|AgentExecutor|model\.generate|llm\.|client\.post\(.*(?:chat|completion|generate)|fetch\(.*(?:chat|completion|generate)|axios\.post\(.*(?:chat|completion|generate))", re.I),
    "prompt": re.compile(r"\b(system_prompt|prompt|instru[cç][aã]o|você é|voce e|you are)\b", re.I),
    "orchestration": re.compile(r"\b(create_agent|agent|agente|orchestrat\w*|orquestra\w*|planner|planejador|workflow|fluxo)\b", re.I),
    "tool_use": re.compile(r"\b(tools?|ferramentas?|function_call\w*|tool_choice|bind_tools)\b", re.I),
    "knowledge_rag": re.compile(r"\b(rag|retriev\w*|recupera\w*|embedding\w*|vector\w*|vetor\w*|chroma|pgvector|faiss)\b", re.I),
    "memory_context": re.compile(r"\b(memory|mem[oó]ria|chat_history|hist[oó]rico|conversation|conversa|contexto)\b", re.I),
    "governance": re.compile(r"\b(guardrail\w*|policy|pol[ií]tica|approval|aprova[cç][aã]o|audit\w*|auditoria|permission|permiss[aã]o)\b", re.I),
    "observability": re.compile(r"\b(trace|tracing|telemetry|telemetria|provenance|proveniência|langsmith|opentelemetry)\b", re.I),
    "adaptivity": re.compile(r"\b(feedback|adapt\w*|personaliza\w*|learn\w*|aprend\w*|fine.?tun\w*)\b", re.I),
    "multimodality": re.compile(r"\b(image|imagem|audio|[aá]udio|vision|vis[aã]o|multimodal|whisper|ocr)\b", re.I),
    "workflow_queue": re.compile(r"\b(queue|fila|webhook|celery|bullmq|kafka|rabbitmq|cron)\b", re.I),
    "counter_mock_fallback": re.compile(r"\b(mock|dummy|fake|fallback|placeholder|hardcoded)\b", re.I),
    "counter_deterministic_dispatch": re.compile(r"\b(if|elif|switch|match)\b.*\b(intent|inten[cç][aã]o|category|categoria)\b", re.I),
}


def signals_for(text: str) -> list[str]:
    return sorted(name for name, pattern in SIGNAL_PATTERNS.items() if pattern.search(text))
