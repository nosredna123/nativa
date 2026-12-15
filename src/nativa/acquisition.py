"""Safe repository acquisition at an exact commit.

Repository code is never executed, installed, imported, or built.
"""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


class AcquisitionError(RuntimeError):
    pass


@dataclass(frozen=True)
class Snapshot:
    repository_id: str
    url: str
    commit_sha: str
    path: Path


def validate_github_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "github.com":
        raise AcquisitionError("only public https://github.com repositories are supported in v1")
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2:
        raise AcquisitionError("GitHub URL must identify exactly one owner/repository")
    return url.removesuffix(".git").rstrip("/")


def _git(args: list[str], cwd: Path | None = None) -> str:
    completed = subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", *args],
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        timeout=600,
        env={"GIT_LFS_SKIP_SMUDGE": "1", "PATH": "/usr/local/bin:/usr/bin:/bin"},
    )
    if completed.returncode:
        raise AcquisitionError(completed.stderr.strip() or "git command failed")
    return completed.stdout.strip()


def acquire(repository: dict, workdir: Path) -> Snapshot:
    """Clone blobless, resolve/check out the requested ref, and return exact SHA."""
    url = validate_github_url(repository["url"])
    repository_id = repository["id"]
    destination = workdir / repository_id
    if not destination.exists():
        destination.parent.mkdir(parents=True, exist_ok=True)
        _git(
            [
                "clone",
                "--filter=blob:none",
                "--no-checkout",
                "--no-recurse-submodules",
                url,
                str(destination),
            ]
        )
    ref = repository.get("commit") or repository.get("ref") or "HEAD"
    if not re.fullmatch(r"[A-Za-z0-9._/-]+", ref):
        raise AcquisitionError("unsafe repository ref")
    _git(["fetch", "--filter=blob:none", "origin", ref], cwd=destination)
    commit_sha = _git(["rev-parse", "FETCH_HEAD^{commit}"], cwd=destination)
    _git(["checkout", "--detach", commit_sha], cwd=destination)
    return Snapshot(repository_id, url, commit_sha, destination)
