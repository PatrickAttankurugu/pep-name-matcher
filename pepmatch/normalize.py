"""Name normalisation shared by the dataset builder, features and app."""
from __future__ import annotations

import re
import unicodedata

from pepmatch.baseline import transliterate_name

# Forms of address and titles that appear in front of names in screening input.
# "nana", "togbe", "naa" and similar are deliberately absent: in Ghana they are
# often part of the registered name, so stripping them would lose identity.
HONORIFICS = frozenset({
    "hon", "honourable", "honorable", "dr", "mr", "mrs", "ms", "miss", "prof",
    "professor", "he", "his", "her", "excellency", "alhaji", "alhaja", "hajia",
    "hajj", "chief", "sir", "dame", "rev", "reverend", "sheikh", "cheikh",
    "gen", "general", "col", "colonel", "lt", "maj", "major", "capt", "captain",
    "justice", "mallam", "senator", "sen", "rt", "president", "minister",
    "ambassador", "amb", "eng", "engr", "barrister", "bishop", "pastor",
})

_PUNCT = re.compile(r"[\.\,\;\:\(\)\[\]\"'`’‘/\\]")
_SPACE = re.compile(r"\s+")


def fold(name: str) -> str:
    """Lowercase, ASCII-fold and strip punctuation. Hyphens become spaces."""
    s = unicodedata.normalize("NFC", name or "")
    s = transliterate_name(s).lower()
    s = s.replace("-", " ")
    s = _PUNCT.sub(" ", s)
    s = "".join(ch for ch in s if ch.isalnum() or ch == " ")
    return _SPACE.sub(" ", s).strip()


def tokens(name: str) -> list[str]:
    return fold(name).split()


def strip_honorifics(toks: list[str]) -> list[str]:
    """Drop leading honorific tokens. Keeps at least one token."""
    i = 0
    while i < len(toks) - 1 and toks[i] in HONORIFICS:
        i += 1
    return toks[i:]


def core_tokens(name: str) -> list[str]:
    return strip_honorifics(tokens(name))


def has_honorific(name: str) -> bool:
    toks = tokens(name)
    return bool(toks) and toks[0] in HONORIFICS and len(toks) > 1


def is_latin_name(name: str) -> bool:
    """True when every letter in the name is Latin script."""
    letters = [ch for ch in name if ch.isalpha()]
    if len(letters) < 2:
        return False
    for ch in letters:
        try:
            if "LATIN" not in unicodedata.name(ch):
                return False
        except ValueError:
            return False
    return True
