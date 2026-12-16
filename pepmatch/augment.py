"""Rule-based name variants used as labelled synthetic positives.

Each function takes a real public name and returns a transformed form of the
same name, or None when the rule does not apply. They model what screening
input looks like (reordered, abbreviated, titled, mistyped); they never create
a new person.
"""
from __future__ import annotations

import random

TITLES = ["Hon.", "Dr.", "H.E.", "Alhaji", "Mr.", "Mrs.", "Prof.", "Chief", "Senator"]


def _split(name: str) -> list[str]:
    return name.split()


def reorder_surname_first(name: str, rng: random.Random) -> str | None:
    parts = _split(name)
    if len(parts) < 2:
        return None
    if rng.random() < 0.5:
        return " ".join([parts[-1]] + parts[:-1])
    return f"{parts[-1].upper()}, {' '.join(parts[:-1])}"


def initialise_given(name: str, rng: random.Random) -> str | None:
    parts = _split(name)
    if len(parts) < 2:
        return None
    given = [f"{p[0]}." for p in parts[:-1] if p[:1].isalpha()]
    if not given:
        return None
    return " ".join(given + [parts[-1]])


def drop_middle(name: str, rng: random.Random) -> str | None:
    parts = _split(name)
    if len(parts) < 3:
        return None
    i = rng.randrange(1, len(parts) - 1)
    return " ".join(parts[:i] + parts[i + 1:])


def add_title(name: str, rng: random.Random) -> str | None:
    if len(_split(name)) < 2:
        return None
    return f"{rng.choice(TITLES)} {name}"


def typo(name: str, rng: random.Random) -> str | None:
    """One deletion, duplication or adjacent transposition inside a token."""
    letters = [i for i, ch in enumerate(name) if ch.isalpha()]
    if len(letters) < 6:
        return None
    i = rng.choice(letters[1:-1])
    op = rng.choice(["delete", "double", "swap"])
    if op == "delete":
        out = name[:i] + name[i + 1:]
    elif op == "double":
        out = name[:i] + name[i] + name[i:]
    else:
        if not name[i + 1:i + 2].isalpha():
            return None
        out = name[:i] + name[i + 1] + name[i] + name[i + 2:]
    return out if out != name else None


RULES = {
    "aug_reorder": reorder_surname_first,
    "aug_initials": initialise_given,
    "aug_drop_middle": drop_middle,
    "aug_title": add_title,
    "aug_typo": typo,
}


def random_variant(name: str, rng: random.Random) -> tuple[str, str] | None:
    """Apply one randomly chosen applicable rule. Returns (kind, variant)."""
    kinds = list(RULES)
    rng.shuffle(kinds)
    for kind in kinds:
        out = RULES[kind](name, rng)
        if out and out != name:
            return kind, out
    return None
