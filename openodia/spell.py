"""Check Odia spelling against the offline dictionary.

A word is correct when its NFC form is a dictionary word or a bundled stopword.
Suggestions are other dictionary words within Damerau-Levenshtein distance 2
over aksharas (insertion, deletion, substitution, or transposition of two
adjacent aksharas, including a transposition combined with another edit),
closest akshara distance first. Words at the same akshara distance are ordered
by a score, lowest first, then by code point: the Damerau-Levenshtein distance
over NFC code points, plus 3 times a weighted akshara distance, minus 0.85 times
the natural log of how often the word appears in the dictionary. The weighted
akshara distance counts a replaced akshara as 1 when the two have the same number
of consonants and differ in one part only (one consonant letter, the vowel sign
and other marks, or the final halant). It counts 2 when they differ in more parts
or have different numbers of consonants, as ``ସ`` and ``ସ୍ୱ`` do. One letter of
distance weighs the same as appearing e**(1/0.85), about 3.2, times as often. A
replaced akshara that costs 2 weighs 3 more than one that costs 1, the same as
appearing about 34 times less often, so ``ବିସ୍ୱ`` gives ``ବିଶ୍ୱ`` before the common ``ବିଟ୍``. For ``ବୀଚ୍ଛେଦ``, ``ବିଚ୍ଛେଦ``
(one letter away, seen 11 times in the dictionary) ranks ahead of ``ଉଚ୍ଛେଦ``
(two letters away, seen 15 times). A vowel sign such as ``ୈ`` or ``ୌ`` is one NFC
code point, so it counts as one letter: ``ଭାବୈଲା`` gives ``ଭାବିଲା`` first.
``correct_text`` replaces
each unknown Odia word with its first suggestion and leaves whitespace, punctuation,
digits and non-Odia text as written. It does not join or split words. A word with
no candidate within distance 2 is left as written.

This module needs a release newer than 0.2.0: ``import openodia.spell`` fails on
0.2.0.

Examples:
    >>> from openodia import spell
    >>> spell.is_correct("ନମସ୍କାର")
    True
    >>> spell.is_correct("ନମସ୍କର")
    False
    >>> spell.suggest("ନମସ୍କର", top_k=1)
    ['ନମସ୍କାର']
    >>> spell.correct_text("ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତ")
    'ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତି'
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Callable
from functools import lru_cache
from typing import Any

from openodia.common.constants import STOPWORDS
from openodia.corpus.dictionary import get_dictionary
from openodia.syllable import split

_MAX_DISTANCE = 2
_FREQUENCY_WEIGHT = 0.85
_AKSHARA_WEIGHT = 3
_VIRAMA = "\u0b4d"
_WORD = re.compile(r"[\u0b00-\u0b63\u0b71\u200c\u200d]+")
_Entry = tuple[str, tuple[int, ...], frozenset[int]]


def _has_base(token: str) -> bool:
    for char in token:
        code = ord(char)
        if 0x0B05 <= code <= 0x0B39 or 0x0B5C <= code <= 0x0B61 or code == 0x0B71:
            return True
    return False


@lru_cache(maxsize=8192)
def _pieces(word: str) -> tuple[str, ...]:
    return tuple(split(unicodedata.normalize("NFC", word)))


@lru_cache(maxsize=1)
def _frequencies() -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in get_dictionary().values():
        normalized = unicodedata.normalize("NFC", value)
        for word in _WORD.findall(normalized):
            if _has_base(word):
                counts[word] = counts.get(word, 0) + 1
    for word in STOPWORDS:
        token = unicodedata.normalize("NFC", word)
        if _has_base(token) and token not in counts:
            counts[token] = 1
    return counts


@lru_cache(maxsize=1)
def _catalog() -> tuple[dict[str, int], dict[int, tuple[_Entry, ...]]]:
    vocab: dict[str, int] = {}
    grouped: dict[int, list[_Entry]] = {}
    for word in _frequencies():
        units = tuple(vocab.setdefault(part, len(vocab)) for part in _pieces(word))
        grouped.setdefault(len(units), []).append((word, units, frozenset(units)))
    return vocab, {length: tuple(entries) for length, entries in grouped.items()}


def _encode(word: str, vocab: dict[str, int]) -> tuple[int, ...]:
    local: dict[str, int] = {}
    fresh = -1
    encoded: list[int] = []
    for part in _pieces(word):
        known = vocab.get(part)
        if known is None:
            known = local.get(part)
            if known is None:
                known = fresh
                local[part] = fresh
                fresh -= 1
        encoded.append(known)
    return tuple(encoded)


def _within(left: tuple[Any, ...], right: tuple[Any, ...], limit: int, cost: Callable[[Any, Any], int] | None = None) -> int:
    last_seen: dict[Any, int] = {}
    left_len = len(left)
    right_len = len(right)
    width = right_len + 2
    ceiling = (left_len + right_len) * 2
    table = [ceiling] * ((left_len + 2) * width)
    for i in range(left_len + 1):
        table[(i + 1) * width] = ceiling
        table[(i + 1) * width + 1] = i
    for j in range(right_len + 1):
        table[j + 1] = ceiling
        table[width + j + 1] = j
    for i in range(1, left_len + 1):
        last_match = 0
        row = i * width
        next_row = row + width
        for j in range(1, right_len + 1):
            seen_row = last_seen.get(right[j - 1], 0)
            matched_col = last_match
            if left[i - 1] == right[j - 1]:
                step = 0
                last_match = j
            else:
                step = 1 if cost is None else cost(left[i - 1], right[j - 1])
            transposed = table[seen_row * width + matched_col] + (i - seen_row - 1) + 1 + (j - matched_col - 1)
            table[next_row + j + 1] = min(
                table[row + j] + step,
                table[next_row + j] + 1,
                table[row + j + 1] + 1,
                transposed,
            )
        last_seen[left[i - 1]] = i
    distance = table[(left_len + 1) * width + right_len + 1]
    if distance > limit:
        return limit + 1
    return distance


def _too_far(chars: frozenset[int], present: frozenset[int]) -> bool:
    return len(chars - present) > _MAX_DISTANCE or len(present - chars) > _MAX_DISTANCE


def _letter_distance(left: str, right: str) -> int:
    return _within(tuple(map(ord, left)), tuple(map(ord, right)), len(left) + len(right))


@lru_cache(maxsize=8192)
def _slots(akshara: str) -> tuple[tuple[str, ...], tuple[str, ...], bool]:
    consonants = tuple(char for char in akshara if _is_consonant(char))
    others = tuple(char for char in akshara if not _is_consonant(char) and char != _VIRAMA)
    return consonants, others, akshara.endswith(_VIRAMA)


def _is_consonant(char: str) -> bool:
    code = ord(char)
    return 0x0B15 <= code <= 0x0B39 or 0x0B5C <= code <= 0x0B5D or code in (0x0B5F, 0x0B71)


@lru_cache(maxsize=65536)
def _substitution(left: str, right: str) -> int:
    left_consonants, left_others, left_virama = _slots(left)
    right_consonants, right_others, right_virama = _slots(right)
    if len(left_consonants) != len(right_consonants):
        return 2
    differing = sum(a != b for a, b in zip(left_consonants, right_consonants, strict=True))
    differing += (left_others != right_others) + (left_virama != right_virama)
    return 1 if differing <= 1 else 2


def _akshara_cost(left: tuple[str, ...], right: tuple[str, ...]) -> int:
    return _within(left, right, 2 * (len(left) + len(right)), _substitution)


def _matches(token: str, top_k: int) -> list[str]:
    vocab, buckets = _catalog()
    units = _encode(token, vocab)
    pieces = _pieces(token)
    present = frozenset(code for code in units if code >= 0)
    frequencies = _frequencies()
    by_distance: dict[int, list[str]] = {}
    for size in range(max(0, len(units) - _MAX_DISTANCE), len(units) + _MAX_DISTANCE + 1):
        for candidate, candidate_units, chars in buckets.get(size, ()):
            if _too_far(chars, present):
                continue
            distance = _within(units, candidate_units, _MAX_DISTANCE)
            if distance <= _MAX_DISTANCE:
                by_distance.setdefault(distance, []).append(candidate)
    ranked: list[str] = []
    for distance in sorted(by_distance):
        if len(ranked) >= top_k:
            break
        group = by_distance[distance]
        group.sort(
            key=lambda candidate: (
                _letter_distance(token, candidate)
                + _AKSHARA_WEIGHT * _akshara_cost(pieces, _pieces(candidate))
                - _FREQUENCY_WEIGHT * math.log(frequencies[candidate]),
                candidate,
            )
        )
        ranked.extend(group)
    return ranked[:top_k]


def is_correct(word: str) -> bool:
    """Return whether ``word`` is in the dictionary after NFC normalization."""
    return unicodedata.normalize("NFC", word) in _frequencies()


def suggest(word: str, top_k: int = 5) -> list[str]:
    """Return up to ``top_k`` dictionary corrections, best first.

    A dictionary word returns itself and nothing else. An empty word returns
    ``[]``. ``top_k`` must be an integer greater than or equal to 0.
    """
    if isinstance(top_k, bool) or not isinstance(top_k, int):
        raise TypeError("top_k must be an integer")
    if top_k < 0:
        raise ValueError("top_k must be >= 0")
    if top_k == 0:
        return []
    token = unicodedata.normalize("NFC", word)
    if not token:
        return []
    if token in _frequencies():
        return [token]
    return _matches(token, top_k)


def correct_text(text: str) -> str:
    """Replace each misspelled Odia word with its first suggestion.

    Whitespace, punctuation, digits and non-Odia text are copied through.
    A known word keeps the characters it was written with.
    """

    def replace(match: re.Match[str]) -> str:
        token = match.group()
        if not _has_base(token) or is_correct(token):
            return token
        choices = suggest(token, top_k=1)
        if not choices:
            return token
        return choices[0]

    return _WORD.sub(replace, text)


__all__ = ["correct_text", "is_correct", "suggest"]
