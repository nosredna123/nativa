from pathlib import Path

from nativa.cli import main

ROOT = Path(__file__).resolve().parents[1]


def test_validate_command(capsys) -> None:
    assert main(["validate", str(ROOT / "examples" / "repos.example.json")]) == 0
    assert "valid: 2 repositories" in capsys.readouterr().out


def test_classify_dry_run(capsys) -> None:
    assert main(["classify", str(ROOT / "data" / "gesad-extensao3-repos.json"), "--dry-run"]) == 0
    assert "estimated USD 2.24" in capsys.readouterr().out
