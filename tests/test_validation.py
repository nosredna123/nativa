import json
from pathlib import Path

import pytest

from nativa.validation import ValidationError, load_input

ROOT = Path(__file__).resolve().parents[1]


def test_example_input_is_valid() -> None:
    document = load_input(ROOT / "examples" / "repos.example.json")
    assert len(document["repositories"]) == 2


def test_target_corpus_is_valid() -> None:
    document = load_input(ROOT / "data" / "gesad-extensao3-repos.json")
    assert len(document["repositories"]) == 14


def test_duplicate_ids_are_rejected(tmp_path: Path) -> None:
    path = tmp_path / "repos.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "repositories": [
                    {"id": "same", "url": "https://github.com/owner/one"},
                    {"id": "same", "url": "https://github.com/owner/two"},
                ],
            }
        )
    )
    with pytest.raises(ValidationError, match="duplicate"):
        load_input(path)
