from typing import TypedDict

from openodia.legacy._convert import _FONTS, SUPPORTED_FONTS, _Font, to_unicode

_VOWEL_SIGNS = frozenset("ାିୀୁୂୃେୈୋୌ")


class FontGuess(TypedDict):
    """The font ``detect_font`` picks, or None, and the share of evidence for it."""

    font: str | None
    confidence: float


def _is_unicode_odia(char: str) -> bool:
    return "\u0b00" <= char <= "\u0b7f" or char in "\u0964\u0965"


def _evidence(font: _Font) -> frozenset[str]:
    signs = {key for key, target in font.pairs if target and set(target) <= _VOWEL_SIGNS}
    marks = {font.marker, font.reph, *font.halves}
    return frozenset(char for char in signs | marks if not _is_unicode_odia(char))


_EVIDENCE = {name: _evidence(_FONTS[name]) for name in SUPPORTED_FONTS}


def _check(text: object) -> None:
    if not isinstance(text, str):
        raise TypeError("text must be str; turn legacy font bytes into keystrokes with decode first")


def detect_font(text: str) -> FontGuess:
    """Guess which font in ``SUPPORTED_FONTS`` the keystrokes in ``text`` were typed in.

    Each font has its own keys for vowel signs, the left matra and the reph, and no two
    fonts share one. The guess is the font with the most of its keys in ``text``.
    ``confidence`` is that count divided by the count for all fonts. ``font`` is None, with
    confidence 0.0, when ``text`` has none of these keys or holds an Odia code point
    (U+0B00 to U+0B7F) or a danda (U+0964, U+0965), because that text is already Unicode.
    On a tie, ``font`` is None and ``confidence`` is the share of each tied font.

    Raises:
        TypeError: ``text`` is not ``str``.
    """
    _check(text)
    if any(_is_unicode_odia(char) for char in text):
        return {"font": None, "confidence": 0.0}
    counts = {name: sum(char in keys for char in text) for name, keys in _EVIDENCE.items()}
    total = sum(counts.values())
    if total == 0:
        return {"font": None, "confidence": 0.0}
    best = max(counts.values())
    leaders = [name for name, count in counts.items() if count == best]
    return {"font": leaders[0] if len(leaders) == 1 else None, "confidence": best / total}


def to_unicode_auto(text: str) -> str:
    """Convert ``text`` with the font ``detect_font`` picks, or return it unchanged when it picks none.

    Raises:
        TypeError: ``text`` is not ``str``.
    """
    font = detect_font(text)["font"]
    return text if font is None else to_unicode(text, font)
