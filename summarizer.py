"""LLM-based file summarization with strict token limits."""

from pathlib import Path
from typing import Optional
import tiktoken

from .config import (
    OPENAI_MODEL,
    MAX_TOKENS_PER_FILE,
    OPENAI_SUMMARY_MAX_TOKENS,
)

# Token encoder for gpt-4o-mini
_encoder = None

def get_encoder():
    global _encoder
    if _encoder is None:
        _encoder = tiktoken.encoding_for_model("gpt-4o-mini")
    return _encoder


def count_tokens(text: str) -> int:
    return len(get_encoder().encode(text))


def truncate_to_tokens(text: str, max_tokens: int) -> str:
    """Truncate text to max_tokens tokens."""
    enc = get_encoder()
    tokens = enc.encode(text)
    if len(tokens) <= max_tokens:
        return text
    return enc.decode(tokens[:max_tokens])


def summarize_file(
    filepath: Path,
    project_root: Path,
    client,  # openai.OpenAI client
    session_tokens_used: int,
    max_tokens_per_session: int,
) -> Optional[str]:
    """
    Summarize a single file using OpenAI.
    Returns None if token budget exceeded or on error.
    """
    # Check session budget
    if session_tokens_used >= max_tokens_per_session:
        return None

    rel_path = filepath.relative_to(project_root)
    content = filepath.read_text(errors="ignore")

    if not content.strip():
        return f"_Empty file._"

    # Truncate file content to fit within per-file token limit
    # Reserve tokens for prompt overhead (~200) and summary response
    max_input_tokens = MAX_TOKENS_PER_FILE - OPENAI_SUMMARY_MAX_TOKENS - 200
    content = truncate_to_tokens(content, max_input_tokens)

    prompt = f"""Analyze this source file and provide a concise summary.

File: {rel_path}

```
{content}
```

Respond in this exact format (be brief):
**Purpose**: One sentence describing what this file does.
**Key classes/functions**: Comma-separated list of main exports/classes/functions.
**Dependencies**: Key imports or dependencies used.
**Notes**: Any important patterns, gotchas, or architectural decisions (1-2 sentences max). If none, write "None."
"""

    prompt_tokens = count_tokens(prompt)

    # Check if this call would exceed session budget
    estimated_total = session_tokens_used + prompt_tokens + OPENAI_SUMMARY_MAX_TOKENS
    if estimated_total > max_tokens_per_session:
        return None

    try:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=OPENAI_SUMMARY_MAX_TOKENS,
            temperature=0.1,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"_Summary unavailable: {e}_"


def tokens_used_by_response(response_text: str) -> int:
    return count_tokens(response_text)
