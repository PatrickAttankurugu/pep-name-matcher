"""String-similarity features for a pair of names.

Every feature is symmetric: f(a, b) == f(b, a). Tests check this.
"""
from __future__ import annotations

import jellyfish
import numpy as np
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler, Levenshtein

from pepmatch.baseline import orthographic_score, phonetic_similarity
from pepmatch.normalize import core_tokens, has_honorific

FEATURE_NAMES = [
    "baseline_orthographic",
    "baseline_phonetic",
    "jw_folded",
    "levenshtein_norm",
    "token_sort_ratio",
    "token_set_ratio",
    "partial_ratio",
    "wratio",
    "char3_jaccard",
    "token_jaccard",
    "token_align_mean",
    "token_align_min",
    "first_token_jw",
    "last_token_jw",
    "cross_order_jw",
    "n_tokens_min",
    "n_tokens_max",
    "n_tokens_diff",
    "length_ratio",
    "initials_compat",
    "has_initial",
    "metaphone_jaccard",
    "nysiis_jaccard",
    "soundex_jaccard",
    "honorific_mismatch",
    "token_subset",
]


def _jw(a: str, b: str) -> float:
    return JaroWinkler.similarity(a, b) if a and b else 0.0


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 0.0
    return len(a & b) / len(a | b)


def _char_ngrams(s: str, n: int = 3) -> set[str]:
    s = f" {s} "
    return {s[i:i + n] for i in range(max(len(s) - n + 1, 1))}


def _codes(toks: list[str], fn) -> set[str]:
    out = set()
    for t in toks:
        if t.isalpha():
            try:
                code = fn(t)
            except Exception:  # noqa: BLE001
                code = ""
            if code:
                out.add(code)
    return out


def _align(short: list[str], long: list[str]) -> list[float]:
    """Best Jaro-Winkler for each token of `short` against any token of `long`."""
    return [max((_jw(s, t) for t in long), default=0.0) for s in short]


def initials_compat(ta: list[str], tb: list[str]) -> float:
    """Fraction of tokens in the shorter name that pair one-to-one with a token
    in the longer name, where a pair is exact equality or an initial that
    matches the other token's first letter."""
    short, long = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    if not short:
        return 0.0
    pool = list(long)
    hits = 0
    for s in short:
        for i, t in enumerate(pool):
            if s == t or (len(s) == 1 and t.startswith(s)) or (len(t) == 1 and s.startswith(t)):
                hits += 1
                pool.pop(i)
                break
    return hits / len(short)


def compute_features(a: str, b: str) -> dict[str, float]:
    ta, tb = core_tokens(a), core_tokens(b)
    ca, cb = " ".join(ta), " ".join(tb)
    if not ta or not tb:
        align = [0.0]
    elif len(ta) == len(tb):
        a1, a2 = _align(ta, tb), _align(tb, ta)
        align = a1 if (np.mean(a1), min(a1)) >= (np.mean(a2), min(a2)) else a2
    else:
        short, long = (ta, tb) if len(ta) < len(tb) else (tb, ta)
        align = _align(short, long)

    first_jw = _jw(ta[0], tb[0]) if ta and tb else 0.0
    last_jw = _jw(ta[-1], tb[-1]) if ta and tb else 0.0
    cross = 0.0
    if ta and tb:
        cross = min(_jw(ta[0], tb[-1]), _jw(ta[-1], tb[0]))

    la, lb = len(ca), len(cb)
    feats = {
        "baseline_orthographic": max(orthographic_score(a, b), orthographic_score(b, a)),
        "baseline_phonetic": max(phonetic_similarity(a, b), phonetic_similarity(b, a)),
        "jw_folded": _jw(ca, cb),
        "levenshtein_norm": Levenshtein.normalized_similarity(ca, cb),
        "token_sort_ratio": fuzz.token_sort_ratio(ca, cb) / 100.0,
        "token_set_ratio": fuzz.token_set_ratio(ca, cb) / 100.0,
        "partial_ratio": max(fuzz.partial_ratio(ca, cb), fuzz.partial_ratio(cb, ca)) / 100.0,
        "wratio": max(fuzz.WRatio(ca, cb), fuzz.WRatio(cb, ca)) / 100.0,
        "char3_jaccard": _jaccard(_char_ngrams(ca), _char_ngrams(cb)),
        "token_jaccard": _jaccard(set(ta), set(tb)),
        "token_align_mean": float(np.mean(align)),
        "token_align_min": float(min(align)),
        "first_token_jw": first_jw,
        "last_token_jw": last_jw,
        "cross_order_jw": cross,
        "n_tokens_min": float(min(len(ta), len(tb))),
        "n_tokens_max": float(max(len(ta), len(tb))),
        "n_tokens_diff": float(abs(len(ta) - len(tb))),
        "length_ratio": (min(la, lb) / max(la, lb)) if max(la, lb) else 0.0,
        "initials_compat": max(initials_compat(ta, tb), initials_compat(tb, ta)),
        "has_initial": float(any(len(t) == 1 for t in ta + tb)),
        "metaphone_jaccard": _jaccard(_codes(ta, jellyfish.metaphone), _codes(tb, jellyfish.metaphone)),
        "nysiis_jaccard": _jaccard(_codes(ta, jellyfish.nysiis), _codes(tb, jellyfish.nysiis)),
        "soundex_jaccard": _jaccard(_codes(ta, jellyfish.soundex), _codes(tb, jellyfish.soundex)),
        "honorific_mismatch": float(has_honorific(a) != has_honorific(b)),
        "token_subset": float(bool(ta) and bool(tb) and (set(ta) <= set(tb) or set(tb) <= set(ta))),
    }
    return feats


def feature_matrix(pairs: list[tuple[str, str]]) -> np.ndarray:
    return np.array(
        [[compute_features(a, b)[k] for k in FEATURE_NAMES] for a, b in pairs],
        dtype=np.float32,
    )
