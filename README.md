# 🧠 Cortex

> Persistent memory layer for AI coding agents.

Cortex maintains a `CORTEX_MEMORY.md` file in your repository that summarizes your entire codebase — so your AI assistant (Cursor, Claude, ChatGPT, Copilot) understands your project without reading every file from scratch each session.

**No lock-in. No external server. No database. Just a markdown file in your repo.**

---

## The Problem

Every AI coding session starts blank. You paste context, re-explain your architecture, re-describe your patterns — over and over. For large codebases, this wastes tokens and time, and the AI still misses most of your project.

## The Solution

Cortex builds and maintains a structured summary of your codebase:

```
CORTEX_MEMORY.md  ← commit this, paste into your AI assistant
.cortex/
  hashes.json     ← local only (gitignored), tracks what changed
  config.json     ← local only (gitignored), your settings
```

On each session:
1. Cortex hashes every source file
2. Compares against stored hashes from last run
3. Re-summarizes **only changed files** (saves tokens)
4. Updates `CORTEX_MEMORY.md`
5. You paste the file into your AI — done

---

## Install

```bash
pip install cortex-agent
```

**Requirements:** Python 3.9+, OpenAI API key

---

## Quickstart

```bash
# 1. Go to your project
cd my-project

# 2. Initialize Cortex
cortex init

# 3. Set your OpenAI API key
export OPENAI_API_KEY=sk-...

# 4. Generate memory (first run summarizes everything)
cortex run

# 5. Open CORTEX_MEMORY.md and paste it into your AI assistant
```

From the second run onwards, only **changed files** are re-summarized.

---

## Commands

### `cortex init`

Initializes Cortex in the current directory.

```bash
cortex init
cortex init --api-key sk-...                    # set key directly
cortex init --max-tokens-session 8000           # tighter budget
cortex init --max-files 30                      # fewer files per run
```

Creates:
- `.cortex/config.json` — your settings (gitignored)
- `.cortex/.gitignore` — ensures hashes/config stay local

---

### `cortex run`

Updates `CORTEX_MEMORY.md` for the current project.

```bash
cortex run                    # normal run (only changed files)
cortex run --force            # re-summarize everything
cortex run --dry-run          # preview what would be processed
cortex run --api-key sk-...   # override API key for this run
```

**Token safety:** Cortex stops summarizing when the session token budget is reached. Already-summarized files are preserved in memory.

---

### `cortex status`

Shows current memory status and what has changed since the last run.

```bash
cortex status
```

Output:
```
🧠 Cortex Status — my-project/
   Memory file:  ✅ exists
   Hash file:    ✅ exists
   Model:        gpt-4o-mini
   Token budget: 10,000 / session
   Max files:    50 / run
   Tracked files: 42
   Changed since last run: 3
   ⚠️  Run `cortex run` to update
```

---

### `cortex clear`

Removes all Cortex data (memory file + hashes). Useful for a fresh start.

```bash
cortex clear
```

---

## Token Limits (Alpha)

Cortex is conservative with tokens by default. This is intentional for the alpha release.

| Limit | Default | Description |
|---|---|---|
| Per-file token budget | 2,000 | Max tokens used to summarize one file |
| Per-session token budget | 10,000 | Max tokens spent in a single `cortex run` |
| Max file size | 100 KB | Files larger than this are skipped |
| Max files per run | 50 | Files processed per session |
| Summary response size | 300 tokens | Max length of each file's summary |

**Why conservative limits?**
- Alpha users should not face surprise API bills
- GPT-4o mini at 10,000 tokens costs ~$0.003 per session
- At 1,000 sessions/month: ~$3 total

**Customize limits** in `.cortex/config.json`:

```json
{
  "max_tokens_per_session": 10000,
  "max_tokens_per_file": 2000,
  "max_file_size_kb": 100,
  "max_files_per_run": 50,
  "model": "gpt-4o-mini"
}
```

**Important:** Increasing limits increases OpenAI API costs. See [cost estimates](#cost-estimates) below.

---

## Cost Estimates

Cortex uses **GPT-4o mini** — the cheapest OpenAI model suitable for summarization.

| Scenario | Tokens/session | Cost/session | Cost/month (daily use) |
|---|---|---|---|
| Small project (10 files changed) | ~3,000 | ~$0.001 | ~$0.03 |
| Medium project (30 files changed) | ~8,000 | ~$0.002 | ~$0.06 |
| Large project (50 files, full budget) | ~10,000 | ~$0.003 | ~$0.09 |
| 1,000 users × 10 sessions/day | 100M tokens | — | ~$15/day |

**Pricing as of 2026:**
- Input: $0.15 per million tokens
- Output: $0.60 per million tokens

Cortex minimizes costs through:
1. **Hash-based diffing** — only re-summarizes changed files
2. **Session budget cap** — hard stops at `max_tokens_per_session`
3. **File size limits** — skips large binary-adjacent files
4. **Efficient prompting** — structured summaries in ~300 output tokens per file

---

## How Staleness Detection Works

Cortex uses SHA-256 file hashes to track changes:

```
Session start
    │
    ▼
Read CORTEX_MEMORY.md      ← existing summaries
Read .cortex/hashes.json   ← stored hashes from last run
    │
    ▼
Hash all current files
    │
    ▼
Compare hashes
    ├── Match  → use existing summary (free, no API call)
    ├── Changed → re-summarize (API call)
    ├── New file → summarize (API call)
    └── Deleted → prune from memory
    │
    ▼
Write updated CORTEX_MEMORY.md
Write updated .cortex/hashes.json
```

**Why not file-watcher or git hooks?**
- File watchers are noisy and expensive (LLM call on every save)
- Git hooks only fire on commit, missing mid-session changes
- Hash check on session start is simple, reliable, and cheap

---

## What Goes in CORTEX_MEMORY.md

Each file gets a structured summary:

```markdown
### `src/auth/jwt.py`

**Purpose**: Handles JWT token generation, validation, and refresh logic.
**Key classes/functions**: `generate_token`, `validate_token`, `refresh_token`, `JWTConfig`
**Dependencies**: `python-jose`, `datetime`, `os`
**Notes**: Tokens expire in 24h by default. Refresh tokens use a separate secret key defined in env vars.
```

The file is human-readable, git-diffable, and can be pasted directly into any AI assistant.

---

## Recommended Workflow

### Solo developer

```bash
# Start of coding session
cortex run

# Paste CORTEX_MEMORY.md into Cursor / Claude / ChatGPT
# Code as normal

# End of session (optional — Cortex detects changes on next run)
git commit -m "feat: ..."
```

### Team

```bash
# One developer runs cortex after significant changes
cortex run
git add CORTEX_MEMORY.md
git commit -m "chore: update cortex memory"
git push

# Other developers get fresh context by pulling
git pull
# CORTEX_MEMORY.md is always up to date
```

**Tip:** Add `cortex run` to your pre-commit hook for automatic updates.

---

## What Files Does Cortex Process?

Cortex processes these extensions by default:

`.py` `.js` `.ts` `.jsx` `.tsx` `.java` `.go` `.rs` `.cpp` `.c` `.h` `.cs` `.rb` `.php` `.swift` `.kt` `.scala` `.sh` `.bash` `.sql` `.html` `.css` `.scss` `.vue` `.svelte`

Cortex automatically ignores:
- `.git/`, `node_modules/`, `__pycache__/`
- Binary files (images, executables, archives)
- Lock files (`package-lock.json`, `poetry.lock`, etc.)
- `.env` files (security)
- Files over 100 KB

---

## Environment Variables

| Variable | Description |
|---|---|
| `OPENAI_API_KEY` | Your OpenAI API key (recommended over config file) |

---

## Limitations (Alpha v0.1.0)

- **OpenAI only** — GPT-4o mini. Multi-model support planned for v0.2.
- **Conservative token limits** — designed to prevent bill shock. Increase in config if needed.
- **No IDE plugin** — manual paste workflow for now. MCP server integration planned for v0.2.
- **No real-time watching** — run `cortex run` at session start manually.
- **Single repo** — no monorepo cross-repo linking yet.
- **English prompts only** — summaries are generated in English.

---

## Roadmap

**v0.1 (current)**
- CLI: `init`, `run`, `status`, `clear`
- Hash-based staleness detection
- Conservative token limits
- OpenAI GPT-4o mini

**v0.2**
- MCP server integration (auto-inject into Cursor/Claude Code)
- Multi-model support (Claude, local models via Ollama)
- Git hook auto-install
- Failure memory (stores what didn't work and why)

**v0.3**
- VS Code extension
- Team memory sync
- Decision audit trail

---

## Contributing

PRs welcome. Please open an issue first for major changes.

```bash
git clone https://github.com/aravindr-res01/cortex
cd cortex
pip install -e ".[dev]"
```

---

## License

MIT — see [LICENSE](LICENSE)

---

## FAQ

**Q: Is my code sent to OpenAI?**
Yes — file contents are sent to OpenAI for summarization. If you have sensitive code, review OpenAI's data policies. Local model support (Ollama) is planned for v0.2.

**Q: Can I use this with Claude / ChatGPT / Gemini?**
Yes — Cortex generates a plain markdown file. Paste it into any AI assistant.

**Q: What if I hit the token limit mid-run?**
Cortex stops gracefully. Already-summarized files are preserved. Run `cortex run` again — it will pick up only the remaining changed files (those already summarized won't re-hash as changed).

**Q: How is this different from Cursor's built-in indexing?**
Cursor's indexing is opaque, locked to Cursor, and not committed to your repo. Cortex's memory is human-readable markdown, version-controlled, and works with any AI tool.

**Q: Can I edit CORTEX_MEMORY.md manually?**
You can, but the next `cortex run` will overwrite any file sections it re-summarizes. Safe to add sections outside the `## File Summaries` block.
