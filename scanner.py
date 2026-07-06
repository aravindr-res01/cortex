"""Scans project for relevant source files."""

import fnmatch
from pathlib import Path
from typing import List

from .config import IGNORE_PATTERNS, SOURCE_EXTENSIONS, MAX_FILE_SIZE_KB


def should_ignore(path: Path) -> bool:
    """Check if a path matches any ignore pattern."""
    for pattern in IGNORE_PATTERNS:
        if fnmatch.fnmatch(path.name, pattern):
            return True
        if fnmatch.fnmatch(str(path), f"*/{pattern}/*"):
            return True
        if pattern in path.parts:
            return True
    return False


def scan_files(project_root: Path) -> List[Path]:
    """
    Recursively scan project for source files.
    Respects ignore patterns, size limits, and extension whitelist.
    """
    files = []
    for filepath in sorted(project_root.rglob("*")):
        if not filepath.is_file():
            continue
        if should_ignore(filepath):
            continue
        if filepath.suffix not in SOURCE_EXTENSIONS:
            continue
        size_kb = filepath.stat().st_size / 1024
        if size_kb > MAX_FILE_SIZE_KB:
            continue
        files.append(filepath)
    return files
