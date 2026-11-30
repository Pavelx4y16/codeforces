import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple


@dataclass(frozen=True)
class VersionInfo:
    revision: str
    commit_date: str


def _read_git_version() -> Tuple[Optional[str], Optional[str]]:
    project_root = Path(__file__).resolve().parents[3]

    try:
        result = subprocess.run(
            ["git", "show", "-s", "--format=%h|%cs", "HEAD"],
            cwd=project_root,
            check=True,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None, None

    revision, separator, commit_date = result.stdout.strip().partition("|")
    if not separator:
        return None, None

    return revision or None, commit_date or None


def get_version_info() -> VersionInfo:
    revision = os.getenv("APP_REVISION")
    commit_date = os.getenv("APP_REVISION_DATE")

    if not revision or not commit_date:
        git_revision, git_commit_date = _read_git_version()
        revision = revision or git_revision
        commit_date = commit_date or git_commit_date

    return VersionInfo(
        revision=revision or "unknown",
        commit_date=commit_date or "unknown",
    )
