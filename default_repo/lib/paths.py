"""Resolve project root for imports and data files."""

import os
from pathlib import Path


def project_root() -> Path:
    # In our containerized CI/image environment the repository is often
    # available under /home/src/default_repo. Prefer that path when present
    # to avoid resolving the project root to /home/src, which may miss files
    # located inside the checked-out repository folder.
    if os.path.isdir("/home/src/default_repo"):
        return Path("/home/src/default_repo")
    if os.path.isdir("/home/src"):
        default_repo = Path("/home/src") / "default_repo"
        if default_repo.is_dir():
            return default_repo
        return Path("/home/src")
    start = Path(__file__).resolve().parent
    for parent in [start, *start.parents]:
        if (parent / "global_climate_energy_2020_2024.csv").exists():
            return parent
    return start.parent


def ensure_sys_path() -> None:
    import sys

    root = str(project_root())
    if root not in sys.path:
        sys.path.insert(0, root)
