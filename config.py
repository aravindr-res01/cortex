"""Cortex configuration and defaults."""

import os
import json
from pathlib import Path

# ── Token limits (alpha/conservative) ──────────────────────────────────────
MAX_TOKENS_PER_FILE = 2000       # Max tokens for a single file summary
MAX_TOKENS_PER_SESSION = 10000   # Max tokens spent per cortex run
MAX_FILE_SIZE_KB = 100           # Skip files larger than this
MAX_FILES_PER_RUN = 50           # Max files to process per session

# ── OpenAI settings ─────────────────────────────────────────────────────────
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_SUMMARY_MAX_TOKENS = 300  # Max tokens in each summary response

# ── File patterns to ignore ─────────────────────────────────────────────────
IGNORE_PATTERNS = [
    ".git", "__pycache__", "node_modules", ".env", "*.pyc",
    "*.pyo", "*.pyd", "*.so", "*.dylib", "*.dll", "*.exe",
    "*.jpg", "*.jpeg", "*.png", "*.gif", "*.svg", "*.ico",
    "*.pdf", "*.zip", "*.tar", "*.gz", "*.lock",
    "package-lock.json", "yarn.lock", "poetry.lock",
    "CORTEX_MEMORY.md", ".cortex",
]

# ── Supported source file extensions ────────────────────────────────────────
SOURCE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go",
    ".rs", ".cpp", ".c", ".h", ".cs", ".rb", ".php",
    ".swift", ".kt", ".scala", ".sh", ".bash", ".sql",
    ".html", ".css", ".scss", ".vue", ".svelte",
}

CORTEX_DIR = ".cortex"
MEMORY_FILE = "CORTEX_MEMORY.md"
HASH_FILE = ".cortex/hashes.json"
CONFIG_FILE = ".cortex/config.json"

DEFAULT_CONFIG = {
    "max_tokens_per_file": MAX_TOKENS_PER_FILE,
    "max_tokens_per_session": MAX_TOKENS_PER_SESSION,
    "max_file_size_kb": MAX_FILE_SIZE_KB,
    "max_files_per_run": MAX_FILES_PER_RUN,
    "model": OPENAI_MODEL,
    "openai_api_key": "",
}


def load_config(project_root: Path) -> dict:
    config_path = project_root / CONFIG_FILE
    if config_path.exists():
        with open(config_path) as f:
            user_config = json.load(f)
        return {**DEFAULT_CONFIG, **user_config}
    return DEFAULT_CONFIG.copy()


def save_config(project_root: Path, config: dict):
    config_path = project_root / CONFIG_FILE
    config_path.parent.mkdir(exist_ok=True)
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
