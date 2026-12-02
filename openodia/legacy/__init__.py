"""Convert text typed in legacy 8-bit Odia fonts to Unicode Odia.

``openodia.legacy`` needs a release newer than 0.2.0: ``import openodia.legacy``
fails on 0.2.0.

``decode`` turns the bytes of text typed in an 8-bit Odia font into a string of
keystroke characters. Each defined byte uses cp1252. The five bytes that codec
leaves undefined, 0x81, 0x8D, 0x8F, 0x90 and 0x9D, stay as those code points.

``to_unicode`` converts those keystrokes to NFC Unicode Odia. ``SUPPORTED_FONTS``
is ``("ORTTSarala", "AkrutiOriSarala")``. Output is NFC, so ଡ଼ is consonant plus nukta.

After the glyph table, ``to_unicode`` rebuilds each syllable in Unicode order: reph,
base consonant, subjoined forms in the order typed, vowel sign, then nasal or visarga. A
reph, vowel sign, nasal or visarga typed before a subjoined form gives the same output
as typed after it (``ÒLÕÔÍ`` and ``ÒLÔÍÕ`` both give ``କ୍ୟ୍ରେଂ``). A reph typed in a
syllable with no base consonant stays where it was typed. The left matra ``Ò``, typed
before the consonant, joins its right half ``ß``, ``×`` or ``Ð`` into ୈ, ୌ or ୋ wherever
that half is typed in the syllable (``ÒLàÔß`` and ``ÒLÔßà`` both give ``ର୍କ୍ୟୈ``). Only the first right half
joins it, and a later one stays as typed (``ÒLÐß`` gives ``କୋß``). A second ``Ò`` in the
same syllable gives େ after the joined sign (``ÒLÒÐ`` gives ``କୋେ``). A second reph in
the same syllable is dropped (``Làà`` gives ``ର୍କ``). Nasals and visarga keep the order
typed (``LÓÕ`` gives ``କଃଂ``). A
nukta, ``Ï`` or a Unicode ``଼``, goes right after the consonant typed last before it in
the same syllable, ahead of any halant or zero-width joiner, also when a vowel sign,
nasal, visarga or reph is typed in between (``XÐÏ`` and ``XÏÐ`` both give ``ଡ଼ା``). In a
syllable with no consonant, a nukta goes ahead of the vowel signs. ``ú`` typed after
କ, ସ or ପ puts a half ta before that consonant (``DLúf`` gives ``ଉତ୍କଳ``). A run of
numeric separators all convert (``1Ð2Ð3`` gives ``୧|୨|୩``).

The ORTTSarala glyph table and the ``ú`` half-ta rule come from the OdiaWikimedia
ORTT-Sarala converter, https://github.com/OdiaWikimedia/Converter.

For AkrutiOriSarala the syllable rules above apply with its own keys. The left matra is
``ù``, and its right halves ``÷``, ``û`` and ``ø`` give ୈ, ୋ and ୌ (``ùKû`` gives ``କୋ``).
The reph is ``ð`` (``Kûð`` gives ``ର୍କା``). A Unicode ``଼`` follows the nukta rule
(``Wû଼`` gives ``ଡ଼ା``). ``Wÿ`` and ``Xÿ`` give ଡ଼ and ଢ଼. The ``ú`` half-ta rule and the
numeric separator rule are for ORTTSarala only (``Kú`` gives ``କୀ`` and ``1û2`` gives
``୧ା୨``). The AkrutiOriSarala glyph table comes from the OdiaWikimedia Akruti-Sarala converter,
with one change: ``Gø`` gives ``ଐ``, where that converter puts a space before ``ଐ``. As in that
converter, the table has ``ô`` only after ``[``, ``]``, ``L``, ``c`` and ``_`` (``[ô`` gives
``ଥି``, ``cô`` gives ``ତ୍ମ`` and ``_ô`` gives ``ତ୍ପ``), and ``to_unicode`` leaves any other
``ô`` as typed (``Kô`` gives ``କô``). The text of the Akruti 2006 fonts catalog,
https://www.akruti.com/downloads/font-catalogs/Oriya/Akruti%20Regular%20Oriya%20%282006%29%20Font%20Catalog.pdf,
has ``ô`` only after ``[``, in ``RûYò[ôfû`` (``RûYò[ôfû`` gives ``ଜାଣିଥିଲା``). Some other keys
have two readings, one in this table and one in the SIL map of AkrutiOriSarala-99; the docs
list them, and this table follows the converter.

``legacy.detect_font(text)`` converts each word of the text with each font and picks the font
whose result has the most words that ``spell.is_correct`` accepts. A word is a run of characters
between whitespace, as ``str.split`` sees it. A word counts for a font only when it holds a
non-ASCII key that the font does not turn into only spaces and dandas, or into nothing, because English text is
typed with the same ASCII keys and AkrutiOriSarala types the danda with ``ö``. A word of one or two letters, as
``str.isalpha`` sees each character after ``.?!,;:`` and ASCII quotes at the ends are left out, does not
count, because Latin text produces such words (``jó``, ``dû``, ``É``). The typographic quotes ``“``, ``”``,
``‘``, ``’``, ``«`` and ``»`` stay, because a font maps each of those keys to Odia. A text made only of such
short words still gets no font, even when the keys are legacy font keys (``LÞ``, ``Kò Pû``). Its conversion,
with ASCII punctuation, whitespace and dandas at the ends left out, must start with a letter, as
``str.isalpha`` sees it, and be a word that ``spell.is_correct`` accepts. It returns a dict with
the keys ``font`` and ``confidence``, typed as ``FontGuess``. ``confidence`` is the count for
that font divided by the count for all fonts. ``legacy.to_unicode_auto(text)`` converts the
whole text with that font. A tie, text with no known word, text of ASCII words only, and text
with an Odia code point or a danda get no font, and ``to_unicode_auto`` leaves them as they are,
so plain ASCII text does not change. A text that mixes the two fonts gets the one font with the
most known words, and the words of the other font are converted with it and come out wrong:
split such a text into runs of one font and call ``to_unicode_auto`` on each run. For example,
``Niels Möller wrote this code.``, ``Köln`` and ``£5`` get no font, and ``½`` alone gets
ORTTSarala (``ଷ୍ଟ``). Hungarian ``Ez egy jó film.``, French ``Elle a dû partir.`` and Portuguese ``É um bom dia`` get no font. Latin text can still
match when a longer word converts to a known word: ``detect_font`` gives AkrutiOriSarala for Italian ``ciò`` (``ମସି``). Pass ``font`` to
``to_unicode`` when you know the font.

Examples:
    >>> from openodia import legacy
    >>> legacy.decode(b"JX\\xcf\\x85")
    'JXÏ…'
    >>> legacy.decode(b"\\x8d")
    '\\x8d'
    >>> legacy.to_unicode(legacy.decode(b"JX\\xcf\\xdeA"), font="ORTTSarala")
    'ଓଡ଼ିଆ'
    >>> legacy.to_unicode("IWÿò@û", font="AkrutiOriSarala")
    'ଓଡ଼ିଆ'
    >>> legacy.detect_font("IWÿò@û")
    {'font': 'AkrutiOriSarala', 'confidence': 1.0}
    >>> legacy.to_unicode_auto("JXÏÞA")
    'ଓଡ଼ିଆ'
"""

from openodia.legacy._convert import SUPPORTED_FONTS, to_unicode
from openodia.legacy._decode import decode
from openodia.legacy._detect import FontGuess, detect_font, to_unicode_auto

__all__ = ["SUPPORTED_FONTS", "FontGuess", "decode", "detect_font", "to_unicode", "to_unicode_auto"]
