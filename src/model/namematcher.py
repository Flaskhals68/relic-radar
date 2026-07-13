import difflib
from typing import Iterable


DEFAULT_CUTOFF = 0.8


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
    if not raw_name:
        return None

    by_lower = {name.lower(): name for name in known_names}

    candidate = raw_name.strip()
    if candidate.lower() in by_lower:
        return by_lower[candidate.lower()]

    matches = difflib.get_close_matches(
        candidate.lower(), by_lower.keys(), n=1, cutoff=cutoff
    )
    return by_lower[matches[0]] if matches else None
