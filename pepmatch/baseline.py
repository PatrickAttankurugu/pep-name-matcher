"""AfricaPEP's production name matcher, vendored as the baseline.

Copied from AfricaPEP (MIT licence, Copyright (c) 2026 AfricaPEP Contributors):
  africapep/pipeline/normaliser.py   _TRANSLITERATION_MAP, _transliterate_name
  africapep/pipeline/phonetic.py     phonetic_similarity
  africapep/pipeline/scoring.py      orthographic score and the "best" policy

The logic is unchanged so the baseline numbers describe what AfricaPEP runs.
Thresholds mirror africapep/pipeline/resolver.py and scripts/eval_name_matching.py.
"""
from __future__ import annotations

import unicodedata

import jellyfish
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

SCREENING_THRESHOLD = 0.75
MERGE_THRESHOLD = 0.85

_TRANSLITERATION_MAP = {
    # French diacritics
    "é": "e", "è": "e", "ê": "e", "ë": "e",
    "à": "a", "â": "a", "ä": "a",
    "ù": "u", "û": "u", "ü": "u",
    "î": "i", "ï": "i",
    "ô": "o", "ö": "o",
    "ç": "c",
    "ñ": "n",
    "ÿ": "y",
    # Common Arabic transliteration characters
    "ā": "a", "ī": "i", "ū": "u",
    "ḥ": "h", "ḍ": "d", "ṣ": "s", "ṭ": "t", "ẓ": "z",
    "ḳ": "k", "ġ": "gh",
    "'": "", "ʿ": "", "ʾ": "",
    "\u0300": "", "\u0301": "", "\u0302": "", "\u0308": "",  # combining accents
}


def transliterate_name(name: str) -> str:
    """Remove diacritics and transliterate French/Arabic characters to ASCII."""
    result = name
    for char, replacement in _TRANSLITERATION_MAP.items():
        result = result.replace(char, replacement)
        result = result.replace(char.upper(), replacement.upper() if replacement else "")
    decomposed = unicodedata.normalize("NFKD", result)
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _tokens(name: str) -> list[str]:
    folded = transliterate_name(name or "").lower()
    return [t for t in folded.replace("-", " ").split() if t.isalpha()]


def _encode_token(token: str) -> tuple[str, str]:
    try:
        primary = jellyfish.metaphone(token)
    except Exception:  # noqa: BLE001
        primary = ""
    try:
        alternate = jellyfish.soundex(token)
    except Exception:  # noqa: BLE001
        alternate = ""
    return primary, alternate


def phonetic_keys(name: str) -> list[tuple[str, str]]:
    return [_encode_token(t) for t in _tokens(name)]


def _tokens_match(a: tuple[str, str], b: tuple[str, str]) -> bool:
    return bool((a[0] and a[0] == b[0]) or (a[1] and a[1] == b[1]))


def phonetic_similarity(a: str, b: str) -> float:
    """Greedy one-to-one token alignment on (metaphone, soundex) codes."""
    keys_a = phonetic_keys(a)
    keys_b = phonetic_keys(b)
    if not keys_a or not keys_b:
        return 0.0
    unmatched_b = list(keys_b)
    matched = 0
    for ka in keys_a:
        for i, kb in enumerate(unmatched_b):
            if _tokens_match(ka, kb):
                matched += 1
                unmatched_b.pop(i)
                break
    return matched / max(len(keys_a), len(keys_b))


def orthographic_score(a: str, b: str) -> float:
    """Best of Levenshtein token-sort and Jaro-Winkler, 0.0-1.0."""
    levenshtein = fuzz.token_sort_ratio(a, b) / 100.0
    jaro_winkler = JaroWinkler.similarity(a.lower(), b.lower())
    return max(levenshtein, jaro_winkler)


def baseline_score(a: str, b: str) -> float:
    """AfricaPEP screening score: max(orthographic, phonetic)."""
    return max(orthographic_score(a, b), phonetic_similarity(a, b))
