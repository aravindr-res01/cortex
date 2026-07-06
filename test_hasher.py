"""Tests for hash-based staleness detection."""

import json
import tempfile
from pathlib import Path

from cortex.hasher import hash_file, detect_changes, save_hashes, load_hashes


def test_hash_file_stable(tmp_path):
    f = tmp_path / "test.py"
    f.write_text("print('hello')")
    h1 = hash_file(f)
    h2 = hash_file(f)
    assert h1 == h2


def test_hash_file_changes(tmp_path):
    f = tmp_path / "test.py"
    f.write_text("print('hello')")
    h1 = hash_file(f)
    f.write_text("print('world')")
    h2 = hash_file(f)
    assert h1 != h2


def test_detect_changes_new_file(tmp_path):
    f = tmp_path / "new.py"
    f.write_text("x = 1")
    changed, deleted, hashes = detect_changes(tmp_path, [f])
    assert f in changed
    assert len(deleted) == 0


def test_detect_changes_no_change(tmp_path):
    f = tmp_path / "stable.py"
    f.write_text("x = 1")
    _, _, hashes = detect_changes(tmp_path, [f])
    save_hashes(tmp_path, hashes)

    changed, deleted, _ = detect_changes(tmp_path, [f])
    assert len(changed) == 0
    assert len(deleted) == 0


def test_detect_changes_deleted(tmp_path):
    f = tmp_path / "gone.py"
    f.write_text("x = 1")
    _, _, hashes = detect_changes(tmp_path, [f])
    save_hashes(tmp_path, hashes)

    f.unlink()
    _, deleted, _ = detect_changes(tmp_path, [])
    assert "gone.py" in deleted
