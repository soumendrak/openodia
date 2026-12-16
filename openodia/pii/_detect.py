"""Rule-based detection of Indian PII in Odia and Latin text."""

from __future__ import annotations

import re
import unicodedata
from bisect import bisect_left
from collections.abc import Callable, Iterable
from itertools import accumulate
from typing import NamedTuple

from openodia.numbers import odia_to_ascii
from openodia.pii._date import find_dates
from openodia.pii._entity import PII_TYPES, PIIEntity, PIIType
from openodia.pii._money import MONEY
from openodia.pii._verhoeff import is_valid

_URL = re.compile(r"(?i:https?://|(?<![A-Za-z0-9@.-])www\.)(?:[^\s<>\"'।]|'(?=[^\s<>\"'।.,;:!?)\]]))*[^\s<>\"'।.,;:!?)\]]")
_EMAIL = re.compile(
    r"(?<![A-Za-z0-9])[A-Za-z0-9._%+\-!#$&'*/=?^`{|}~]{1,64}@[A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63})*\.[A-Za-z]{2,63}"
)
_PHONE = re.compile(r"(?<![0-9])(?:\(?(?:\+|00)91\)?[ -]?|91[ -]|0)?[6-9][0-9]{4}[ -]?[0-9]{5}(?![0-9])")
_AADHAAR = re.compile(r"(?<![0-9])[2-9][0-9]{3}([ -]?)[0-9]{4}\1[0-9]{4}(?![0-9])")
_PAN = re.compile(r"(?<![A-Za-z])[A-Z]{3}[PCHFATBLJG][A-Z][0-9]{4}[A-Z](?![A-Za-z])")
_PINCODE = re.compile(
    r"(?:(?<![A-Za-z])pin(?:[\s-]?code)?|ପିନ[\u0B00-\u0B7F\u200c\u200d]{0,10})[\s:.-]{0,3}(?<![0-9])([1-9][0-9]{5})(?![0-9])",
    re.IGNORECASE,
)

_CHECKSUM_PASSED = 0.95
_SHAPE_ONLY = 0.5


def _fixed(confidence: float) -> Callable[[str], float]:
    return lambda _: confidence


def _aadhaar_confidence(number: str) -> float:
    return _CHECKSUM_PASSED if is_valid(re.sub(r"\D", "", number)) else _SHAPE_ONLY


_DETECTORS: tuple[tuple[PIIType, re.Pattern[str], int, Callable[[str], float]], ...] = (
    ("EMAIL", _EMAIL, 0, _fixed(0.95)),
    ("URL", _URL, 0, _fixed(0.9)),
    ("AADHAAR", _AADHAAR, 0, _aadhaar_confidence),
    ("PAN", _PAN, 0, _fixed(0.95)),
    ("PHONE", _PHONE, 0, _fixed(0.9)),
    ("PINCODE", _PINCODE, 1, _fixed(0.8)),
    ("MONEY", MONEY, 0, _fixed(0.9)),
)
_RANK: dict[PIIType, int] = {kind: rank for rank, kind in enumerate((*(kind for kind, *_ in _DETECTORS), "DATE"))}


class _Candidate(NamedTuple):
    start: int
    end: int
    kind: PIIType
    confidence: float


def _collapse(group: list[_Candidate]) -> _Candidate:
    lead = min(group, key=lambda c: (c.start - c.end, _RANK[c.kind]))
    return _Candidate(group[0].start, max(c.end for c in group), lead.kind, lead.confidence)


def _without_money_that_overlaps(candidates: list[_Candidate]) -> list[_Candidate]:
    """Drop each MONEY candidate that overlaps a candidate of another type.

    A sorted sweep with a running maximum of the end positions, so ``O(n log n)``.
    """
    others = sorted((c for c in candidates if c.kind != "MONEY"), key=lambda c: c.start)
    starts = [c.start for c in others]
    reach = list(accumulate((c.end for c in others), max))

    def overlaps_another_type(money: _Candidate) -> bool:
        before_end = bisect_left(starts, money.end)
        return before_end > 0 and reach[before_end - 1] > money.start

    return [c for c in candidates if c.kind != "MONEY" or not overlaps_another_type(c)]


def _merge(candidates: Iterable[_Candidate]) -> list[_Candidate]:
    """Join overlapping candidates into one span each, typed by the longest member.

    Equal lengths go to the earlier type in :data:`_RANK`. One sorted pass, so linear in the
    number of candidates.
    """
    merged: list[_Candidate] = []
    group: list[_Candidate] = []
    group_end = 0
    for candidate in sorted(candidates, key=lambda c: (c.start, -c.end)):
        if group and candidate.start >= group_end:
            merged.append(_collapse(group))
            group = []
        group.append(candidate)
        group_end = max(group_end, candidate.end) if len(group) > 1 else candidate.end
    if group:
        merged.append(_collapse(group))
    return merged


def validated_types(types: Iterable[str] | None) -> frozenset[str]:
    if isinstance(types, (str, bytes)):
        raise TypeError("types must be a list of PII type names, not a single string; wrap it in a list")
    wanted = frozenset(PII_TYPES if types is None else types)
    unknown = wanted - set(PII_TYPES)
    if unknown:
        raise ValueError(f"unknown PII type {sorted(unknown)[0]!r}; choose from {', '.join(PII_TYPES)}")
    return wanted


def _validate_min_confidence(value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError(f"min_confidence must be a number between 0 and 1, got {value!r}")


def _candidates(text: str, wanted: frozenset[str], min_confidence: float) -> Iterable[_Candidate]:
    if "DATE" in wanted:
        for start, end, confidence in find_dates(text):
            if confidence >= min_confidence:
                yield _Candidate(start, end, "DATE", confidence)
    for kind, pattern, group, confidence_of in _DETECTORS:
        if kind not in wanted:
            continue
        for match in pattern.finditer(text):
            start, end = match.span(group)
            confidence = confidence_of(text[start:end])
            if confidence >= min_confidence:
                yield _Candidate(start, end, kind, confidence)


_LETTERS_THAT_COMPOSE_WITH_THE_PREVIOUS = (("\u1161", "\u1175"), ("\u11a8", "\u11c2"), ("\U00016d67", "\U00016d67"))


def _attaches_to_previous(char: str) -> bool:
    if unicodedata.category(char) in {"Mn", "Mc", "Me"}:
        return True
    return any(low <= char <= high for low, high in _LETTERS_THAT_COMPOSE_WITH_THE_PREVIOUS)


def _mark_runs(text: str) -> Iterable[tuple[int, int]]:
    start = 0
    while start < len(text):
        end = start + 1
        while end < len(text) and _attaches_to_previous(text[end]):
            end += 1
        yield start, end
        start = end


def _nfc_ends(chunk: str, nfc_chunk: str, origin: int) -> list[int]:
    ends: list[int] = []
    taken = 0
    for length in range(1, len(nfc_chunk) + 1):
        target = nfc_chunk[:length]
        end = taken + 1
        while end <= len(chunk) and unicodedata.normalize("NFC", chunk[:end]) != target:
            end += 1
        if end > len(chunk):
            ends.extend([origin + len(chunk)] * (len(nfc_chunk) - len(ends)))
            return ends
        ends.append(origin + end)
        taken = end
    return ends


_LONGEST_EXACT_RUN = 32


def _nfc_bounds(text: str) -> tuple[str, list[int] | None]:
    if unicodedata.is_normalized("NFC", text):
        return text, None
    bounds = [0]

    def parts() -> Iterable[str]:
        for start, end in _mark_runs(text):
            nfc_chunk = unicodedata.normalize("NFC", text[start:end])
            if end - start > _LONGEST_EXACT_RUN:
                bounds.extend([end] * len(nfc_chunk))
            else:
                bounds.extend(_nfc_ends(text[start:end], nfc_chunk, start))
            yield nfc_chunk

    return "".join(parts()), bounds


def detect(text: str, types: Iterable[str] | None = None, min_confidence: float = 0.0) -> list[PIIEntity]:
    """Find PII spans in ``text``, sorted by position and never overlapping.

    Odia and ASCII digits are both recognised. ``types`` limits the search to some of
    ``PII_TYPES``. ``min_confidence`` (0 to 1) drops weaker matches first. Matches that
    overlap are merged into one entity spanning all of them, so for every detected value no
    part of it is left visible; see the limits below. Its type and confidence come from the
    longest match; on a tie the earlier of EMAIL, URL, AADHAAR, PAN, PHONE, PINCODE, MONEY, DATE wins.
    A MONEY match that overlaps a match of another type is dropped, so MONEY never changes the span
    or the type of another match. Only the types in ``types`` and the matches that reach
    ``min_confidence`` count.

    Limits: an email local part over 64 characters is not found, and one with punctuation keeps
    its earlier part visible; one that starts with non-ASCII letters keeps those letters visible.

    Raises:
        TypeError: ``text`` is not a ``str``, or ``types`` is a bare string.
        ValueError: ``types`` names an unknown type, or ``min_confidence`` is outside 0 to 1.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    wanted = validated_types(types)
    _validate_min_confidence(min_confidence)
    nfc_text, bounds = _nfc_bounds(text)
    candidates = list(_candidates(odia_to_ascii(nfc_text), wanted, min_confidence))
    if bounds is not None:
        candidates = [found._replace(start=bounds[found.start], end=bounds[found.end]) for found in candidates]
        candidates.extend(_candidates(odia_to_ascii(text), wanted, min_confidence))
    return [
        PIIEntity(found.kind, text[found.start : found.end], found.start, found.end, found.confidence)
        for found in _merge(_without_money_that_overlaps(candidates))
    ]
