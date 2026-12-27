"""Fuzzy lookup over the bot's fixed name lists."""

from collections.abc import Sequence

from rapidfuzz import process


def best_match(query: str, choices: Sequence[str]) -> str:
    """Closest entry in `choices`. The lists come from rocbot.sqlite and are never empty."""
    match = process.extractOne(query, choices)
    if match is None:
        raise LookupError(f"no choices to match {query!r} against")
    return match[0]
