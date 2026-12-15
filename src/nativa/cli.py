"""NATIVA command-line interface.

The scaffold implements validation and dry-run estimation. Classification and
benchmark execution are explicit follow-up stages, not silent stubs.
"""

import argparse
import sys
from pathlib import Path

from nativa import __version__
from nativa.validation import ValidationError, load_input

ESTIMATED_COST_PER_REPOSITORY_USD = 0.16


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nativa", description="Classify LLM-native architectures")
    parser.add_argument("--version", action="version", version=f"nativa {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate a repository-list JSON file")
    validate.add_argument("input", type=Path)

    classify = subparsers.add_parser("classify", help="classify repositories")
    classify.add_argument("input", type=Path)
    classify.add_argument("--out", type=Path, default=Path("verdicts"))
    classify.add_argument("--dry-run", action="store_true")
    classify.add_argument("--resume", action="store_true")

    benchmark = subparsers.add_parser("benchmark", help="benchmark verdicts against labels")
    benchmark.add_argument("verdicts", type=Path)
    benchmark.add_argument("--labels", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            document = load_input(args.input)
            print(f"valid: {len(document['repositories'])} repositories")
            return 0
        if args.command == "classify":
            document = load_input(args.input)
            count = len(document["repositories"])
            if args.dry_run:
                estimate = count * ESTIMATED_COST_PER_REPOSITORY_USD
                print(f"dry-run: {count} repositories, estimated USD {estimate:.2f}")
                return 0
            print("classification pipeline is not implemented yet", file=sys.stderr)
            return 2
        if args.command == "benchmark":
            print("benchmark pipeline is not implemented yet", file=sys.stderr)
            return 2
    except ValidationError as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
