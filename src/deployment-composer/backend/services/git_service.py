from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(os.environ.get("REPO_ROOT", "."))


def commit_file(path: str, message: str) -> str:
    from git import Repo

    repo = Repo(REPO_ROOT)
    repo.git.add(path)
    commit = repo.index.commit(message)
    return commit.hexsha[:7]
