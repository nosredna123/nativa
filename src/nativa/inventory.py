"""Deterministic repository inventory and component detection."""

from dataclasses import dataclass
from pathlib import Path

EXCLUDED_DIRS = {
    ".git", "node_modules", ".next", "dist", "build", "coverage", "__pycache__",
    ".venv", "venv", "vendor", "target", ".idea", ".vscode",
}
NOISE_DIRS = {"backup", "backups", "teste", "testes-antigos", "planning", ".planning", "planejamento", ".gsd", "specs"}
BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".ppt", ".pptx", ".doc",
    ".docx", ".xls", ".xlsx", ".zip", ".tar", ".gz", ".mp3", ".mp4", ".bin",
    ".sqlite", ".db", ".parquet", ".pkl", ".pickle", ".onnx", ".pt", ".pth",
}
LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock"}
TEXT_SUFFIXES = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".kt", ".kts", ".java", ".go", ".rb",
    ".php", ".cs", ".json", ".toml", ".yaml", ".yml", ".md", ".txt", ".sql",
    ".graphql", ".prisma", ".env.example", ".ini", ".cfg",
}
LANGUAGES = {
    ".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".kt": "Kotlin", ".java": "Java", ".go": "Go",
    ".rb": "Ruby", ".php": "PHP", ".cs": "C#",
}
FRAMEWORK_HINTS = {
    "fastapi": "FastAPI", "flask": "Flask", "django": "Django", "express": "Express",
    "next": "Next.js", "react": "React", "ktor": "Ktor", "langchain": "LangChain",
    "langgraph": "LangGraph", "dspy": "DSPy",
}


@dataclass(frozen=True)
class Inventory:
    files: tuple[Path, ...]
    excluded_categories: tuple[str, ...]
    components: tuple[dict, ...]
    subject_excluded_files: int = 0


def _normalize_prefix(prefix: str) -> str:
    normalized = prefix.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.strip("/")


def _matches_prefix(relative: Path, prefixes: tuple[str, ...]) -> bool:
    path = relative.as_posix()
    for raw_prefix in prefixes:
        prefix = _normalize_prefix(raw_prefix)
        if prefix and (path == prefix or path.startswith(prefix + "/")):
            return True
    return False


def _component_kind(path: Path) -> str:
    lowered = "/".join(path.parts).lower()
    if any(token in lowered for token in ("frontend", "front-end", "client", "web/src")):
        return "frontend"
    if any(token in lowered for token in ("ai-service", "ai_service", "agent-service")):
        return "ai_service"
    if any(token in lowered for token in ("worker", "jobs", "queue")):
        return "worker"
    if any(token in lowered for token in ("backend", "back-end", "server", "api")):
        return "backend"
    if "test" in lowered:
        return "tests"
    if "docs" in lowered:
        return "docs"
    return "other"


def inventory(
    root: Path,
    max_file_bytes: int = 1_000_000,
    *,
    include_prefixes: tuple[str, ...] = (),
    exclude_prefixes: tuple[str, ...] = (),
) -> Inventory:
    """Inventory eligible files, applying subject prefixes before selection.

    Prefixes are repository-relative paths. ``exclude_prefixes`` is a
    blacklist: matching files never enter the candidate pool, so evidence
    budget is spent on eligible files instead of shrinking after selection.
    ``include_prefixes``, when non-empty, is the corresponding whitelist.
    """
    selected: list[Path] = []
    excluded: set[str] = set()
    subject_excluded_files = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():
            continue
        relative = path.relative_to(root)
        if _matches_prefix(relative, exclude_prefixes):
            excluded.add("subject_excluded_prefix")
            subject_excluded_files += 1
            continue
        if include_prefixes and not _matches_prefix(relative, include_prefixes):
            excluded.add("subject_not_included_prefix")
            subject_excluded_files += 1
            continue
        parts = {part.lower() for part in relative.parts}
        if parts & EXCLUDED_DIRS:
            excluded.add("generated_or_vendor")
            continue
        if parts & NOISE_DIRS:
            excluded.add("backup_or_planning")
            continue
        if path.name in LOCKFILES:
            excluded.add("lockfiles")
            continue
        if path.suffix.lower() in BINARY_SUFFIXES:
            excluded.add("binary_or_document_assets")
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name not in {
            "Dockerfile", "README", "LICENSE", "Makefile",
        }:
            excluded.add("unsupported_file_types")
            continue
        if path.stat().st_size > max_file_bytes:
            excluded.add("oversized_files")
            continue
        selected.append(relative)

    groups: dict[str, list[Path]] = {}
    for relative in selected:
        root_part = relative.parts[0] if len(relative.parts) > 1 else "."
        groups.setdefault(root_part, []).append(relative)

    components = []
    for index, (root_part, files) in enumerate(sorted(groups.items()), start=1):
        text = ""
        for relative in files:
            if relative.name in {"package.json", "pyproject.toml", "requirements.txt", "build.gradle.kts"}:
                text += (root / relative).read_text(encoding="utf-8", errors="ignore").lower()
        components.append(
            {
                "id": f"component-{index}",
                "kind": _component_kind(Path(root_part)),
                "paths": [root_part],
                "languages": sorted({LANGUAGES[path.suffix.lower()] for path in files if path.suffix.lower() in LANGUAGES}),
                "frameworks": sorted(name for hint, name in FRAMEWORK_HINTS.items() if hint in text),
            }
        )
    return Inventory(tuple(selected), tuple(sorted(excluded)), tuple(components), subject_excluded_files)
