"""Hash-based staleness detection for Cortex."""

import hashlib
import json
from pathlib import Path
from typing import Dict, Tuple, List

from .config import HASH_FILE


def hash_file(filepath: Path) -> str:
    """Compute SHA-256 hash of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def load_hashes(project_root: Path) -> Dict[str, str]:
    """Load stored hashes from previous session."""
    hash_path = project_root / HASH_FILE
    if not hash_path.exists():
        return {}
    with open(hash_path) as f:
        return json.load(f)


def save_hashes(project_root: Path, hashes: Dict[str, str]):
    """Persist current hashes to disk."""
    hash_path = project_root / HASH_FILE
    hash_path.parent.mkdir(exist_ok=True)
    with open(hash_path, "w") as f:
        json.dump(hashes, f, indent=2)


def detect_changes(
    project_root: Path,
    current_files: List[Path],
) -> Tuple[List[Path], List[str], Dict[str, str]]:
    """
    Compare current files against stored hashes.

    Returns:
        changed_files: Files that are new or modified
        deleted_keys: Relative paths no longer on disk
        current_hashes: Full hash map of current files
    """
    stored = load_hashes(project_root)
    current_hashes: Dict[str, str] = {}
    changed_files: List[Path] = []

    for filepath in current_files:
        rel = str(filepath.relative_to(project_root))
        file_hash = hash_file(filepath)
        current_hashes[rel] = file_hash

        if stored.get(rel) != file_hash:
            changed_files.append(filepath)

    # Ghost entries — files deleted or renamed
    deleted_keys = [k for k in stored if k not in current_hashes]

    return changed_files, deleted_keys, current_hashes
