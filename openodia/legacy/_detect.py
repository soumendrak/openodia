from functools import cache
from string import punctuation, whitespace
from typing import TypedDict

from openodia.legacy._convert import SUPPORTED_FONTS, to_unicode
from openodia.spell import is_correct


class FontGuess(TypedDict):
    """The font ``detect_font`` picks, or None, and the share of known words for it."""

    font: str | None
    confidence: float


_DANDAS = "\u0964\u0965"
_BREAKS = set(whitespace + _DANDAS)
_INTENDED_MARKS = ".?!,;:'\"\u201c\u201d\u2018\u2019\u00ab\u00bb"


def _maps_to_odia(char: str) -> bool:
    return any(any("\u0b00" <= out <= "\u0b7f" for out in to_unicode(char, font)) for font in SUPPORTED_FONTS)


_SENTENCE_MARKS = "".join(char for char in _INTENDED_MARKS if not _maps_to_odia(char))


def _is_unicode_odia(char: str) -> bool:
    return "\u0b00" <= char <= "\u0b7f" or char in _DANDAS


@cache
def _is_evidence(char: str, font: str) -> bool:
    return not char.isascii() and not set(to_unicode(char, font)) <= _BREAKS


def _is_known(word: str, font: str) -> bool:
    core = word.strip(_SENTENCE_MARKS + whitespace + _DANDAS)
    if len(core) <= 2 and core.isalpha():
        return False
    converted = to_unicode(word, font).strip(punctuation + whitespace + _DANDAS)
    return any(_is_evidence(char, font) for char in word) and converted[:1].isalpha() and is_correct(converted)


def _known_words(text: str, font: str) -> int:
    return sum(_is_known(word, font) for word in text.split())


def _check(text: object) -> None:
    if not isinstance(text, str):
        raise TypeError("text must be str; turn legacy font bytes into keystrokes with decode first")


def detect_font(text: str) -> FontGuess:
    """Guess which font in ``SUPPORTED_FONTS`` the keystrokes in ``text`` were typed in.

    Each word of ``text`` is converted with each font. A word is a run of characters between
    whitespace, as ``str.split`` sees it. A word counts for a font only when it holds a
    non-ASCII key that the font does not turn into only spaces and dandas, or into nothing, because English text
    is typed with the same ASCII keys and AkrutiOriSarala types the danda with ``ö``. A word of
    one or two letters, as ``str.isalpha`` sees each character after ``.?!,;:`` and ASCII
    quotes at the ends are left out, does not count, because Latin text produces
    such words (``jó``, ``dû``, ``É``). The typographic quotes ``“``, ``”``, ``‘``, ``’``,
    ``«`` and ``»`` stay, because a font maps each of those keys to Odia. A text made
    only of such short words still gets no font, even when the keys are legacy font
    keys (``LÞ``, ``Kò Pû``). Its
    conversion, with ASCII punctuation, whitespace and dandas at the ends left out, must start
    with a letter, as ``str.isalpha`` sees it, and be a word that ``spell.is_correct`` accepts.
    The guess is the font whose result has the most words that ``spell.is_correct`` accepts.
    ``confidence`` is that count divided by the count for all fonts. ``font`` is None, with
    confidence 0.0, when no result has a known word or when ``text`` holds an Odia code point
    (U+0B00 to U+0B7F) or a danda (U+0964, U+0965), because that text is already Unicode. On a
    tie, ``font`` is None and ``confidence`` is the share of each tied font. A text that mixes
    the two fonts gets the one font with the most known words, and the words of the other font
    are converted with it and come out wrong.

    Raises:
        TypeError: ``text`` is not ``str``.
    """
    _check(text)
    if any(_is_unicode_odia(char) for char in text):
        return {"font": None, "confidence": 0.0}
    counts = {font: _known_words(text, font) for font in SUPPORTED_FONTS}
    total = sum(counts.values())
    if total == 0:
        return {"font": None, "confidence": 0.0}
    best = max(counts.values())
    leaders = [font for font, count in counts.items() if count == best]
    return {"font": leaders[0] if len(leaders) == 1 else None, "confidence": best / total}


def to_unicode_auto(text: str) -> str:
    """Convert ``text`` with the font ``detect_font`` picks, or return it unchanged when it picks none.

    ASCII text has no known word, so it comes back unchanged.

    Raises:
        TypeError: ``text`` is not ``str``.
    """
    font = detect_font(text)["font"]
    return text if font is None else to_unicode(text, font)
