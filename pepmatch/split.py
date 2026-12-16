"""Entity-level split: every Wikidata QID lands in exactly one split."""
from __future__ import annotations

import hashlib
from collections.abc import Iterable

SPLITS = ("train", "val", "test")
DEFAULT_FRACTIONS = (0.70, 0.15, 0.15)
SALT = "pep-name-matcher-v1"


def split_of(qid: str, fractions: tuple[float, float, float] = DEFAULT_FRACTIONS) -> str:
    """Deterministic split for a QID from a salted SHA-1 bucket."""
    h = int(hashlib.sha1(f"{SALT}:{qid}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    if h < fractions[0]:
        return "train"
    if h < fractions[0] + fractions[1]:
        return "val"
    return "test"


def assign(qids: Iterable[str], fractions: tuple[float, float, float] = DEFAULT_FRACTIONS) -> dict[str, str]:
    return {q: split_of(q, fractions) for q in qids}


def leaked_entities(rows: Iterable[dict]) -> set[str]:
    """QIDs that appear in more than one split. Empty set means no leakage.

    Each row needs keys qid_a, qid_b and split. A pair whose two QIDs come
    from different splits also counts as leakage.
    """
    seen: dict[str, str] = {}
    leaked: set[str] = set()
    for r in rows:
        for q in (r["qid_a"], r["qid_b"]):
            prev = seen.setdefault(q, r["split"])
            if prev != r["split"]:
                leaked.add(q)
    return leaked
