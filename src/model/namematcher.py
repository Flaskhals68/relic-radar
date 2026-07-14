import difflib
import re
from typing import Iterable


DEFAULT_CUTOFF = 0.8

UNTRADABLE_REWARDS = ["Forma Blueprint"]

_NON_NAME_CHARS = re.compile(r"[^A-Za-z0-9& ]+")

_COUNT_PREFIX = re.compile(r"^\s*\d+\s*[xX]\s*")


def clean_ocr_name(raw_name: str) -> str:
    """
    Strip the debris OCR picks up around a reward name: characters that cannot
    occur in an item name, the "2 X" bulk-reward count, and the one-character
    fragments left by icon speckle (no item name contains a single-letter word,
    so those are always noise).
    """
    text = _NON_NAME_CHARS.sub(" ", raw_name)
    text = _COUNT_PREFIX.sub("", text.strip())
    return " ".join(token for token in text.split() if len(token) > 1)


def resolve_item_name(
    raw_name: str,
    known_names: Iterable[str],
    cutoff: float = DEFAULT_CUTOFF,
) -> str | None:
    """
    Map an OCR'd reward name onto the closest known item name.

    Returns None when nothing is close enough, so the caller can fall back to
    showing the raw text rather than pricing the wrong item.
    """
    candidate = clean_ocr_name(raw_name)
    if not candidate:
        return None

    by_lower = {name.lower(): name for name in known_names}

    if candidate.lower() in by_lower:
        return by_lower[candidate.lower()]

    matches = difflib.get_close_matches(
        candidate.lower(), by_lower.keys(), n=1, cutoff=cutoff
    )
    return by_lower[matches[0]] if matches else None
