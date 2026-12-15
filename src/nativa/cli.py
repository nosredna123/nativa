"""NATIVA command-line interface.

The scaffold implements validation and dry-run estimation. Classification and
benchmark execution are explicit follow-up stages, not silent stubs.
"""

import argparse
import csv
import hashlib
import json
from datetime import UTC, datetime
import sys
from pathlib import Path

from nativa import __version__
from nativa.acquisition import AcquisitionError, acquire
from nativa.config import load_config
from nativa.evidence import build_evidence_pack
from nativa.judges import JudgeValidationError, classify_evidence
from nativa.metrics import canonical_hash
from nativa.openrouter import OpenRouterError
from nativa.validation import ValidationError, load_input

ESTIMATED_COST_PER_REPOSITORY_USD = 0.16



def _summary_row(repository: dict, result: dict, output_dir: Path) -> dict:
    verdict = result.get("verdict") or {}
    metrics_path = output_dir / "metrics.json"
    manifest_path = output_dir / "run_manifest.json"
    metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else {}
    totals = metrics.get("call_totals", {})
    comparison = metrics.get("comparison") or {}
    families = verdict.get("families", [])
    return {
        "repository_id": repository["id"],
        "commit_sha": verdict.get("commit_sha") or repository.get("ref"),
        "status": "pending_batch" if result.get("status") == "pending_batch" else "completed",
        "paradigm": verdict.get("paradigm"),
        "primary_family": next((f["family"] for f in families if f.get("label") == "primary"), None),
        "secondary_families": [f["family"] for f in families if f.get("label") == "secondary"],
        "confidence": verdict.get("confidence"),
        "judge_agreement": verdict.get("judge_agreement"),
        "dispute_count": comparison.get("dispute_count", len(result.get("disputes", []))),
        "cost_usd": result.get("total_cost_usd", totals.get("cost_usd", 0)),
        "input_tokens": totals.get("input_tokens", 0),
        "output_tokens": totals.get("output_tokens", 0),
        "reasoning_tokens": totals.get("reasoning_tokens", 0),
        "latency_ms": totals.get("latency_ms_total", 0),
        "evidence_count": metrics.get("evidence", {}).get("evidence_count", 0),
        "evidence_estimated_tokens": metrics.get("evidence", {}).get("coverage", {}).get("estimated_tokens"),
        "cache_hit": bool(result.get("cache_hit")),
        "verdict_path": str(output_dir / "verdict.json"),
        "metrics_path": str(metrics_path),
        "manifest_path": str(manifest_path),
    }


def _write_summary(out: Path, document: dict, rows: list[dict], mode: str) -> None:
    out.mkdir(parents=True, exist_ok=True)
    summary = {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "input_hash": canonical_hash(document),
        "execution_mode": mode,
        "repository_count": len(rows),
        "completed_count": sum(row["status"] == "completed" for row in rows),
        "failed_count": sum(row["status"] == "failed" for row in rows),
        "pending_count": sum(row["status"] == "pending_batch" for row in rows),
        "repositories": rows,
        "total_cost_usd": round(sum(float(row.get("cost_usd") or 0) for row in rows), 8),
        "total_input_tokens": sum(int(row.get("input_tokens") or 0) for row in rows),
        "total_output_tokens": sum(int(row.get("output_tokens") or 0) for row in rows),
        "total_reasoning_tokens": sum(int(row.get("reasoning_tokens") or 0) for row in rows),
        "total_latency_ms": round(sum(float(row.get("latency_ms") or 0) for row in rows), 3),
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    fields = [
        "repository_id", "commit_sha", "status", "paradigm", "primary_family",
        "secondary_families", "confidence", "judge_agreement", "dispute_count",
        "cost_usd", "input_tokens", "output_tokens", "reasoning_tokens",
        "latency_ms", "evidence_count", "evidence_estimated_tokens", "cache_hit",
        "verdict_path", "metrics_path", "manifest_path", "error_path",
    ]
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            csv_row = dict(row)
            csv_row["secondary_families"] = ";".join(row.get("secondary_families", []))
            writer.writerow(csv_row)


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
            mode = args.mode or config.execution_mode
            rows: list[dict] = []
            total_cost = 0.0
            failures = 0
            for repository in document["repositories"]:
                output_dir = args.out / repository["id"]
                if total_cost >= config.max_batch_cost_usd:
                    failures += 1
                    output_dir.mkdir(parents=True, exist_ok=True)
                    error = {"repository_id": repository["id"], "error": "batch cost cap reached before repository", "total_cost_usd": total_cost, "max_batch_cost_usd": config.max_batch_cost_usd}
                    (output_dir / "error.json").write_text(json.dumps(error, indent=2) + "\n")
                    rows.append({"repository_id": repository["id"], "status": "failed", "cost_usd": 0, "error_path": str(output_dir / "error.json")})
                    continue
                try:
                    snapshot = acquire(repository, args.workdir)
                    pack = build_evidence_pack(
                        snapshot,
                        subject_path=repository.get("path"),
                        target_tokens=config.target_evidence_tokens,
                        max_tokens=config.max_evidence_tokens,
                    )
                    result = classify_evidence(
                        pack, config, output_dir, mode=mode, resume=args.resume,
                    )
                    row = _summary_row(repository, result, output_dir)
                    rows.append(row)
                    total_cost += float(row.get("cost_usd") or 0)
                    if result["status"] == "pending_batch":
                        print(f"pending batch: {repository['id']} ({result['pending_role']}); rerun with --resume")
                    else:
                        verdict = result["verdict"]
                        print(f"verdict: {repository['id']} {verdict['paradigm']} confidence={verdict['confidence']} cost=${row['cost_usd']:.4f}")
                except Exception as exc:  # one repository must not erase batch metrics
                    failures += 1
                    output_dir.mkdir(parents=True, exist_ok=True)
                    error = {"repository_id": repository["id"], "error_type": type(exc).__name__, "error": str(exc)}
                    (output_dir / "error.json").write_text(json.dumps(error, indent=2) + "\n")
                    rows.append({"repository_id": repository["id"], "status": "failed", "cost_usd": 0, "error_path": str(output_dir / "error.json")})
                    print(f"error: {repository['id']}: {exc}", file=sys.stderr)
                finally:
                    _write_summary(args.out, document, rows, mode)
            print(f"summary: {args.out / 'summary.json'} total_cost=${total_cost:.4f}")
            return 2 if failures else 0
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
