"""Cortex CLI — cortex init, cortex run, cortex status."""

import sys
import json
import click
from pathlib import Path

from . import __version__
from .config import (
    load_config, save_config, CORTEX_DIR, MEMORY_FILE,
    HASH_FILE, MAX_TOKENS_PER_SESSION, MAX_FILES_PER_RUN,
)
from .scanner import scan_files
from .hasher import detect_changes, save_hashes
from .memory import load_memory, write_memory
from .summarizer import summarize_file, count_tokens


def get_openai_client(api_key: str):
    try:
        from openai import OpenAI
        return OpenAI(api_key=api_key)
    except ImportError:
        click.echo("❌ openai package not found. Run: pip install openai", err=True)
        sys.exit(1)


def find_project_root() -> Path:
    """Walk up from cwd to find .cortex dir or default to cwd."""
    cwd = Path.cwd()
    for parent in [cwd, *cwd.parents]:
        if (parent / CORTEX_DIR).exists():
            return parent
    return cwd


@click.group()
@click.version_option(__version__, prog_name="cortex")
def cli():
    """Cortex — persistent memory layer for AI coding agents.

    Maintains a CORTEX_MEMORY.md file in your repo that summarizes
    your codebase for AI assistants. Only re-summarizes changed files.
    """
    pass


@cli.command()
@click.option("--api-key", envvar="OPENAI_API_KEY", default="", help="OpenAI API key")
@click.option("--max-tokens-session", default=MAX_TOKENS_PER_SESSION,
              help=f"Max tokens per session (default: {MAX_TOKENS_PER_SESSION})")
@click.option("--max-files", default=MAX_FILES_PER_RUN,
              help=f"Max files to process per run (default: {MAX_FILES_PER_RUN})")
def init(api_key, max_tokens_session, max_files):
    """Initialize Cortex in the current project."""
    project_root = Path.cwd()
    cortex_dir = project_root / CORTEX_DIR

    if cortex_dir.exists():
        click.echo("⚠️  Cortex already initialized. Run `cortex run` to update memory.")
        return

    cortex_dir.mkdir()

    # Write .gitignore inside .cortex (hashes are local, memory file is committed)
    (cortex_dir / ".gitignore").write_text("hashes.json\nconfig.json\n")

    config = {
        "max_tokens_per_session": max_tokens_session,
        "max_files_per_run": max_files,
        "openai_api_key": api_key,
        "model": "gpt-4o-mini",
        "max_tokens_per_file": 2000,
        "max_file_size_kb": 100,
    }
    save_config(project_root, config)

    click.echo("✅ Cortex initialized!")
    click.echo(f"   Config: {CORTEX_DIR}/config.json")
    click.echo(f"   Memory: {MEMORY_FILE} (commit this file)")
    click.echo(f"   Hashes: {HASH_FILE} (gitignored, local only)")
    click.echo("")
    click.echo("Next steps:")
    click.echo("  1. Set your API key: export OPENAI_API_KEY=sk-...")
    click.echo("  2. Run: cortex run")
    click.echo("  3. Paste CORTEX_MEMORY.md into your AI assistant as context")

    if not api_key:
        click.echo("")
        click.echo("⚠️  No API key set. Set OPENAI_API_KEY env var before running.")


@cli.command()
@click.option("--api-key", envvar="OPENAI_API_KEY", default="", help="OpenAI API key")
@click.option("--dry-run", is_flag=True, help="Show what would be processed without calling OpenAI")
@click.option("--force", is_flag=True, help="Re-summarize all files (ignore hashes)")
def run(api_key, dry_run, force):
    """Update CORTEX_MEMORY.md for the current project."""
    project_root = find_project_root()
    config = load_config(project_root)

    # Resolve API key
    resolved_key = api_key or config.get("openai_api_key", "")
    if not resolved_key and not dry_run:
        click.echo("❌ No OpenAI API key found.", err=True)
        click.echo("   Set it via: export OPENAI_API_KEY=sk-...", err=True)
        click.echo("   Or: cortex init --api-key sk-...", err=True)
        sys.exit(1)

    max_tokens_session = config["max_tokens_per_session"]
    max_files = config["max_files_per_run"]

    click.echo(f"🧠 Cortex v{__version__} — scanning {project_root.name}/")

    # Scan files
    all_files = scan_files(project_root)
    click.echo(f"   Found {len(all_files)} source files")

    if not all_files:
        click.echo("   No source files found. Check your project directory.")
        return

    # Detect changes
    if force:
        changed_files = all_files
        deleted_keys = []
        from .hasher import load_hashes
        _, _, current_hashes = detect_changes(project_root, all_files)
    else:
        changed_files, deleted_keys, current_hashes = detect_changes(project_root, all_files)

    click.echo(f"   Changed/new: {len(changed_files)} files")
    if deleted_keys:
        click.echo(f"   Deleted/renamed: {len(deleted_keys)} entries will be pruned")

    if not changed_files and not deleted_keys:
        click.echo("✅ Memory is up to date. Nothing to do.")
        return

    # Load existing summaries
    summaries = load_memory(project_root)

    # Prune deleted/renamed entries
    for key in deleted_keys:
        summaries.pop(key, None)

    if dry_run:
        click.echo("\n📋 Dry run — files that would be summarized:")
        for f in changed_files[:max_files]:
            click.echo(f"   {f.relative_to(project_root)}")
        if len(changed_files) > max_files:
            click.echo(f"   ... and {len(changed_files) - max_files} more (hit file limit)")
        return

    # Initialize OpenAI client
    client = get_openai_client(resolved_key)

    session_tokens = 0
    files_processed = 0
    files_skipped = 0
    files_to_process = changed_files[:max_files]

    if len(changed_files) > max_files:
        click.echo(f"⚠️  File limit: processing {max_files} of {len(changed_files)} changed files")

    with click.progressbar(files_to_process, label="   Summarizing") as bar:
        for filepath in bar:
            if session_tokens >= max_tokens_session:
                files_skipped += len(files_to_process) - files_processed
                break

            summary = summarize_file(
                filepath=filepath,
                project_root=project_root,
                client=client,
                session_tokens_used=session_tokens,
                max_tokens_per_session=max_tokens_session,
            )

            rel = str(filepath.relative_to(project_root))

            if summary is None:
                files_skipped += 1
                click.echo(f"\n⚠️  Token budget reached. Skipping remaining files.")
                break
            else:
                summaries[rel] = summary
                session_tokens += count_tokens(summary) + 500  # approximate prompt overhead
                files_processed += 1

    budget_remaining = max(0, max_tokens_session - session_tokens)

    # Write updated memory
    write_memory(
        project_root=project_root,
        summaries=summaries,
        tokens_used=session_tokens,
        files_processed=files_processed,
        files_skipped=files_skipped,
        budget_remaining=budget_remaining,
    )

    # Save updated hashes
    save_hashes(project_root, current_hashes)

    click.echo(f"\n✅ Done!")
    click.echo(f"   Files processed: {files_processed}")
    click.echo(f"   Files skipped:   {files_skipped}")
    click.echo(f"   Tokens used:     {session_tokens:,} / {max_tokens_session:,}")
    click.echo(f"   Memory saved to: {MEMORY_FILE}")
    click.echo(f"\n💡 Paste {MEMORY_FILE} into your AI assistant as context.")


@cli.command()
def status():
    """Show current Cortex memory status."""
    project_root = find_project_root()
    config = load_config(project_root)
    memory_path = project_root / MEMORY_FILE
    hash_path = project_root / HASH_FILE

    click.echo(f"🧠 Cortex Status — {project_root.name}/")
    click.echo(f"   Memory file:  {'✅ exists' if memory_path.exists() else '❌ not found'}")
    click.echo(f"   Hash file:    {'✅ exists' if hash_path.exists() else '❌ not found (run cortex run)'}")
    click.echo(f"   Model:        {config.get('model', 'gpt-4o-mini')}")
    click.echo(f"   Token budget: {config.get('max_tokens_per_session', 10000):,} / session")
    click.echo(f"   Max files:    {config.get('max_files_per_run', 50)} / run")

    if hash_path.exists():
        import json
        hashes = json.loads(hash_path.read_text())
        click.echo(f"   Tracked files: {len(hashes)}")

    all_files = scan_files(project_root)
    if hash_path.exists():
        from .hasher import detect_changes
        changed, deleted, _ = detect_changes(project_root, all_files)
        click.echo(f"   Changed since last run: {len(changed)}")
        if deleted:
            click.echo(f"   Deleted/renamed: {len(deleted)}")
        if not changed and not deleted:
            click.echo("   ✅ Memory is up to date")
        else:
            click.echo("   ⚠️  Run `cortex run` to update")


@cli.command()
def clear():
    """Remove all Cortex data (hashes + memory file)."""
    project_root = find_project_root()
    memory_path = project_root / MEMORY_FILE
    hash_path = project_root / HASH_FILE

    if click.confirm("⚠️  This will delete CORTEX_MEMORY.md and all hashes. Continue?"):
        if memory_path.exists():
            memory_path.unlink()
            click.echo(f"   Deleted {MEMORY_FILE}")
        if hash_path.exists():
            hash_path.unlink()
            click.echo(f"   Deleted {HASH_FILE}")
        click.echo("✅ Cortex data cleared. Run `cortex run` to regenerate.")


def main():
    cli()
