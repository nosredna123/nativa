import json
from pathlib import Path

from jsonschema import Draft202012Validator

from nativa.acquisition import Snapshot, validate_github_url
from nativa.evidence import build_evidence_pack
from nativa.inventory import inventory
from nativa.signals import signals_for

ROOT = Path(__file__).resolve().parents[1]


def test_bilingual_signals_and_counterevidence() -> None:
    signals = signals_for("agente usa ferramenta e memória; fallback mock")
    assert {"orchestration", "tool_use", "memory_context", "counter_mock_fallback"} <= set(signals)


def test_github_url_validation() -> None:
    assert validate_github_url("https://github.com/owner/repo.git") == "https://github.com/owner/repo"


def test_inventory_excludes_noise(tmp_path: Path) -> None:
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "app.py").write_text("client.chat.completions.create()")
    (tmp_path / "backup").mkdir()
    (tmp_path / "backup" / "old.py").write_text("mock")
    (tmp_path / "slides.pdf").write_bytes(b"pdf")
    result = inventory(tmp_path)
    assert [path.as_posix() for path in result.files] == ["backend/app.py"]
    assert "backup_or_planning" in result.excluded_categories
    assert "binary_or_document_assets" in result.excluded_categories


def test_evidence_pack_matches_schema_and_redacts_secret(tmp_path: Path) -> None:
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "app.py").write_text(
        "api_key='sk-secret-value'\n"
        "agent = create_agent(tools=[search_tool])\n"
        "result = agent.invoke({'messages': history})\n"
    )
    (tmp_path / "README.md").write_text("# Agente com memória\n")
    snapshot = Snapshot(
        "demo", "https://github.com/owner/demo", "a" * 40, tmp_path
    )
    pack = build_evidence_pack(snapshot)
    schema = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    assert list(Draft202012Validator(schema).iter_errors(pack)) == []
    assert "sk-secret-value" not in json.dumps(pack)
    assert any(item["redacted"] for item in pack["evidence"])
    assert all("/blob/" + "a" * 40 + "/" in item["permalink"] for item in pack["evidence"])


def test_inventory_excludes_planning_dirs(tmp_path: Path) -> None:
    (tmp_path / ".planning").mkdir()
    (tmp_path / ".planning" / "plan.md").write_text("agent tool memory")
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / "app.py").write_text("agent.invoke()")
    result = inventory(tmp_path)
    assert [path.as_posix() for path in result.files] == ["backend/app.py"]


def test_boundary_excerpt_and_overlap_suppression(tmp_path: Path) -> None:
    (tmp_path / "agent.py").write_text(
        "from langchain.agents import create_agent\n"
        + "\n".join(f"value_{i} = {i}" for i in range(60))
        + "\nagent = create_agent(model=model, tools=[search_tool])\n",
        encoding="utf-8",
    )
    pack = build_evidence_pack(
        Snapshot("repo", "https://github.com/example/repo", "a" * 40, tmp_path)
    )
    assert any("create_agent(model=" in item["excerpt"] for item in pack["evidence"])
    ranges = [(item["path"], item["start_line"], item["end_line"]) for item in pack["evidence"]]
    assert len(ranges) == len(set(ranges))


def test_inventory_subject_blacklist_and_whitelist(tmp_path: Path) -> None:
    (tmp_path / "results" / "runs").mkdir(parents=True)
    (tmp_path / "results" / "runs" / "old.py").write_text("agent.invoke()")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "app.py").write_text("agent.invoke()")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("agent memory")

    blacklisted = inventory(tmp_path, exclude_prefixes=("results/",))
    assert [path.as_posix() for path in blacklisted.files] == [
        "docs/guide.md",
        "src/app.py",
    ]
    assert blacklisted.subject_excluded_files == 1
    assert "subject_excluded_prefix" in blacklisted.excluded_categories

    whitelisted = inventory(tmp_path, include_prefixes=("src",))
    assert [path.as_posix() for path in whitelisted.files] == ["src/app.py"]
    assert whitelisted.subject_excluded_files == 2


def test_subject_blacklist_refills_evidence_budget(tmp_path: Path) -> None:
    from nativa.specs import EvidenceExtractor, SubjectPolicy

    # Blacklisted artifacts would dominate selection if merely post-filtered.
    (tmp_path / "results").mkdir()
    for index in range(8):
        (tmp_path / "results" / f"artifact_{index}.py").write_text(
            "agent = create_agent(tools=[search_tool])\n"
            "result = agent.invoke({'messages': history})\n" * 8
        )
    (tmp_path / "src").mkdir()
    for index in range(8):
        (tmp_path / "src" / f"module_{index}.py").write_text(
            f"# module {index}\n"
            "agent = create_agent(tools=[search_tool])\n"
            "result = agent.invoke({'messages': history})\n"
        )

    snapshot = Snapshot("demo", "https://github.com/owner/demo", "b" * 40, tmp_path)
    extractor = EvidenceExtractor(target_tokens=300, max_tokens=400)
    pack = build_evidence_pack(
        snapshot,
        extractor=extractor,
        subject_policy=SubjectPolicy(
            name="exclude-results-v1",
            source="test",
            exclude_prefixes=("results/",),
        ),
    )

    assert pack["evidence"]
    assert all(not item["path"].startswith("results/") for item in pack["evidence"])
    assert {item["path"].split("/")[0] for item in pack["evidence"]} == {"src"}
    # Refill: eligible source fills the budget instead of a shrunken pack.
    assert pack["coverage"]["estimated_tokens"] >= 300
    assert pack["coverage"]["subject_excluded_files"] == 8
    assert pack["subject_policy"]["exclude_prefixes"] == ["results/"]
    schema = json.loads((ROOT / "schemas" / "evidence.schema.json").read_text())
    assert list(Draft202012Validator(schema).iter_errors(pack)) == []
