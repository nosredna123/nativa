"""Input validation: JSON Schema plus semantic checks."""

import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator


class ValidationError(ValueError):
    """Raised when a NATIVA input document is invalid."""


def _schema_path() -> Path:
    # Repository layout during development; packaged schema resources come later.
    return Path(__file__).resolve().parents[2] / "schemas" / "input.schema.json"


def load_input(path: Path) -> dict[str, Any]:
    """Load and validate a repository-list input document."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        schema = json.loads(_schema_path().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(str(exc)) from exc

    errors = sorted(Draft202012Validator(schema).iter_errors(document), key=str)
    if errors:
        raise ValidationError("; ".join(error.message for error in errors))

    ids = [repository["id"] for repository in document["repositories"]]
    duplicates = sorted({repository_id for repository_id in ids if ids.count(repository_id) > 1})
    if duplicates:
        raise ValidationError(f"duplicate repository ids: {', '.join(duplicates)}")
    return document
