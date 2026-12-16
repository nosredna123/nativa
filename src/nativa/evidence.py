"""Evidence-pack construction from a repository snapshot."""

import hashlib
import re
from pathlib import Path

from nativa.acquisition import Snapshot
from nativa.inventory import inventory
from nativa.signals import signals_for

SECRET_PATTERN = re.compile(
    r"(?i)\b(api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*['\"][^'\"]+['\"]"
)
BOUNDARY_PATTERN = re.compile(
    r"create_agent\(|AgentExecutor\(|create_react_agent\(|tools\s*=|\.invoke\(|\.ainvoke\(|"
    r"tool_calls|function_call|bind_tools|StateGraph|add_node|add_edge"
)
TIER_BY_PATH = (
    (("test", "tests", "spec"), "tests", "test"),
    (("docker", "deploy", ".github/workflows"), "deployment", "config_excerpt"),
    (("docs", "adr", "architecture"), "architecture_doc", "doc_excerpt"),
)


def _tier_kind(path: Path) -> tuple[str, str]:
    lowered = "/".join(path.parts).lower()
    if path.name.lower().startswith("readme"):
        return "readme", "doc_excerpt"
    if path.name in {"package.json", "pyproject.toml", "requirements.txt", "build.gradle.kts"}:
        return "package_metadata", "dependency"
    for tokens, tier, kind in TIER_BY_PATH:
        if any(token in lowered for token in tokens):
            return tier, kind
    if path.suffix.lower() in {".json", ".toml", ".yaml", ".yml", ".ini", ".cfg"}:
        return "runtime_config", "config_excerpt"
    return "runtime_code", "code_excerpt"


def _excerpt(lines: list[str], center: int, radius: int = 12) -> tuple[int, int, str, bool]:
    start = max(0, center - radius)
    end = min(len(lines), center + radius + 1)
    text = "\n".join(lines[start:end])
    redacted_text, substitutions = SECRET_PATTERN.subn(r"\1='[REDACTED]'", text)
    return start + 1, end, redacted_text, bool(substitutions)


def build_evidence_pack(
    snapshot: Snapshot,
    *,
    subject_path: str | None = None,
    target_tokens: int = 40_000,
    max_tokens: int = 60_000,
    extractor=None,
    subject_policy=None,
) -> dict:
    from nativa.specs import EvidenceExtractor, SubjectPolicy
    extractor = extractor or EvidenceExtractor(target_tokens=target_tokens, max_tokens=max_tokens)
    subject_policy = subject_policy or SubjectPolicy()
    target_tokens = extractor.target_tokens
    max_tokens = extractor.max_tokens
    """Build a cited evidence pack; repository text is data, never instructions."""
    root = snapshot.path / subject_path if subject_path else snapshot.path
    inv = inventory(
        root,
        include_prefixes=tuple(subject_policy.include_prefixes),
        exclude_prefixes=tuple(subject_policy.exclude_prefixes),
    )
    candidates: list[dict] = []

    component_by_root = {
        component["paths"][0]: component["id"] for component in inv.components
    }
    for relative in inv.files:
        text = (root / relative).read_text(encoding="utf-8", errors="ignore")
        file_signals = signals_for(text)
        tier, kind = _tier_kind(relative)
        if not file_signals and tier not in {"readme", "package_metadata"}:
            continue
        lines = text.splitlines() or [""]
        signal_centers = [index for index, line in enumerate(lines) if signals_for(line)]
        boundary_centers = [
            index for index, line in enumerate(lines) if BOUNDARY_PATTERN.search(line)
        ]
        centers = list(dict.fromkeys(boundary_centers + signal_centers))[:10] or [0]
        for center in centers:
            radius = extractor.boundary_radius if BOUNDARY_PATTERN.search(lines[center]) else extractor.excerpt_radius
            start, end, excerpt, redacted = _excerpt(lines, center, radius=radius)
            excerpt_signals = signals_for(excerpt) or file_signals
            polarity = (
                "counter"
                if any(signal.startswith("counter_") for signal in excerpt_signals)
                else "supporting"
            )
            score = len(excerpt_signals) * 10
            score += {
                "runtime_code": 40,
                "runtime_config": 30,
                "deployment": 15,
                "tests": 0,
                "architecture_doc": -10,
                "readme": -20,
                "package_metadata": -15,
            }.get(tier, 0)
            lowered_path = relative.as_posix().lower()
            if any(token in lowered_path for token in ("frontend", "front-end", "client/src", "web/src")):
                score -= extractor.frontend_penalty
            if any(token in lowered_path for token in ("backend", "back-end", "server", "api", "ai-service")):
                score += extractor.backend_bonus
            score += 10 if polarity == "counter" else 0
            if BOUNDARY_PATTERN.search(excerpt):
                score += extractor.boundary_bonus
            if any(token in lowered_path for token in ("/batches/", "/dataset/", "/datasets/", "/corpus/")):
                score -= extractor.dataset_penalty
            candidates.append(
                {
                    "_score": score,
                    "tier": tier,
                    "kind": "counterevidence" if polarity == "counter" else kind,
                    "component_id": component_by_root.get(relative.parts[0] if len(relative.parts) > 1 else "."),
                    "path": relative.as_posix(),
                    "start_line": start,
                    "end_line": end,
                    "permalink": (
                        f"{snapshot.url}/blob/{snapshot.commit_sha}/"
                        f"{(Path(subject_path) / relative).as_posix() if subject_path else relative.as_posix()}"
                        f"#L{start}-L{end}"
                    ),
                    "excerpt": excerpt,
                    "content_hash": "sha256:" + hashlib.sha256(excerpt.encode()).hexdigest(),
                    "signals": excerpt_signals,
                    "polarity": polarity,
                    "redacted": redacted,
                }
            )

    # Deduplicate identical excerpts, then select within the token budget.
    unique = {item["content_hash"]: item for item in candidates}
    ordered = sorted(unique.values(), key=lambda item: (-item["_score"], item["path"], item["start_line"]))
    selected: list[dict] = []
    estimated_tokens = 0
    per_file: dict[str, int] = {}
    per_directory: dict[str, int] = {}
    tier_counts: dict[str, int] = {}
    frontend_count = 0
    tier_caps = {"tests": extractor.tests_cap, "architecture_doc": extractor.architecture_doc_cap, "readme": extractor.readme_cap, "package_metadata": extractor.package_metadata_cap}
    for item in ordered:
        if per_file.get(item["path"], 0) >= extractor.per_file_cap:
            continue
        if any(
            existing["path"] == item["path"]
            and max(existing["start_line"], item["start_line"])
            <= min(existing["end_line"], item["end_line"])
            for existing in selected
        ):
            continue
        directory = str(Path(item["path"]).parent)
        directory_cap = extractor.dataset_directory_cap if any(
            token in f"/{item['path'].lower()}/"
            for token in ("/batches/", "/dataset/", "/datasets/", "/corpus/")
        ) else extractor.directory_cap
        if per_directory.get(directory, 0) >= directory_cap:
            continue
        if tier_counts.get(item["tier"], 0) >= tier_caps.get(item["tier"], 10_000):
            continue
        lowered_path = item["path"].lower()
        is_frontend = any(
            token in lowered_path for token in ("frontend", "front-end", "client/src", "web/src")
        )
        if is_frontend and frontend_count >= extractor.frontend_cap:
            continue
        # Pilot calibration: Portuguese/code prompts averaged about 2.1 chars/token.
        item_tokens = max(1, len(item["excerpt"]) // 2)
        if selected and estimated_tokens + item_tokens > max_tokens:
            continue
        selected.append(item)
        per_file[item["path"]] = per_file.get(item["path"], 0) + 1
        per_directory[directory] = per_directory.get(directory, 0) + 1
        tier_counts[item["tier"]] = tier_counts.get(item["tier"], 0) + 1
        if is_frontend:
            frontend_count += 1
        estimated_tokens += item_tokens
        if estimated_tokens >= target_tokens:
            break

    if not selected:
        raise ValueError("no evidence could be selected from repository snapshot")

    evidence = []
    for index, item in enumerate(selected, start=1):
        clean = {key: value for key, value in item.items() if not key.startswith("_") and value is not None}
        evidence.append({"id": f"E{index:03d}", **clean})

    present_signals = {signal for item in evidence for signal in item["signals"]}
    missing = [
        area
        for area in ("llm_call", "orchestration", "tool_use", "knowledge_rag", "governance", "observability")
        if area not in present_signals
    ]
    repository = {
        "id": snapshot.repository_id,
        "url": snapshot.url,
        "commit_sha": snapshot.commit_sha,
    }
    if subject_path:
        repository["subject_path"] = subject_path
    return {
        "schema_version": "1.0",
        "repository": repository,
        "components": list(inv.components),
        "evidence": evidence,
        "extractor": {"name": extractor.name, "version": extractor.version, "source": extractor.source, "hash": extractor.hash},
        "subject_policy": {
            "name": subject_policy.name,
            "version": subject_policy.version,
            "source": subject_policy.source,
            "hash": subject_policy.hash,
            "include_prefixes": list(subject_policy.include_prefixes),
            "exclude_prefixes": list(subject_policy.exclude_prefixes),
        },
        "coverage": {
            "files_inventoried": len(inv.files),
            "files_selected": len({item["path"] for item in evidence}),
            "estimated_tokens": estimated_tokens,
            "excluded_categories": list(inv.excluded_categories),
            "subject_excluded_files": inv.subject_excluded_files,
            "missing_areas": missing,
        },
    }
