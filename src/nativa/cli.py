"""NATIVA command-line interface.

The scaffold implements validation and dry-run estimation. Classification and
benchmark execution are explicit follow-up stages, not silent stubs.
"""

import argparse
import json
import sys
from pathlib import Path

from nativa import __version__
from nativa.acquisition import AcquisitionError, acquire
from nativa.config import load_config
from nativa.evidence import build_evidence_pack
from nativa.judges import JudgeValidationError, classify_evidence
from nativa.openrouter import OpenRouterError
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
    classify.add_argument("--config", type=Path)
    classify.add_argument("--mode", choices=["sync", "batch"])
    classify.add_argument("--workdir", type=Path, default=Path(".nativa-cache/repos"))

    evidence = subparsers.add_parser("evidence", help="build evidence packs without LLM calls")
    evidence.add_argument("input", type=Path)
    evidence.add_argument("--out", type=Path, default=Path("verdicts"))
    evidence.add_argument("--workdir", type=Path, default=Path(".nativa-cache/repos"))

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
            config = load_config(args.config)
            for repository in document["repositories"]:
                snapshot = acquire(repository, args.workdir)
                pack = build_evidence_pack(
                    snapshot,
                    subject_path=repository.get("path"),
                    target_tokens=config.target_evidence_tokens,
                    max_tokens=config.max_evidence_tokens,
                )
                result = classify_evidence(
                    pack,
                    config,
                    args.out / repository["id"],
                    mode=args.mode,
                    resume=args.resume,
                )
                if result["status"] == "pending_batch":
                    print(f"pending batch: {repository['id']} ({result['pending_role']}); rerun with --resume")
                else:
                    verdict = result["verdict"]
                    print(f"verdict: {repository['id']} {verdict['paradigm']} confidence={verdict['confidence']}")
            return 0
        if args.command == "evidence":
            document = load_input(args.input)
            for repository in document["repositories"]:
                snapshot = acquire(repository, args.workdir)
                pack = build_evidence_pack(snapshot, subject_path=repository.get("path"))
                output = args.out / repository["id"] / "evidence.json"
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                print(f"evidence: {repository['id']} {snapshot.commit_sha[:7]} -> {output}")
            return 0
        if args.command == "benchmark":
            print("benchmark pipeline is not implemented yet", file=sys.stderr)
            return 2
    except (ValidationError, AcquisitionError, JudgeValidationError, OpenRouterError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
