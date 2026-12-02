import json
import random
import string
from collections.abc import Callable
from pathlib import Path

import pytest

from openodia import legacy, spell

ROOT = Path(__file__).resolve().parents[1]
ORTT_SENTENCES = json.loads((ROOT / "tests" / "fixtures" / "legacy_ortt_sentences.json").read_text(encoding="utf-8"))[
    "ORTTSarala"
]
AKRUTI_WORDS = ("IWÿò@û", "bûeZ", "Kcð", "ùiaû", "gòlû", "ù_ûLeú", "Kãc")


def test_the_fifty_ortt_sentences_are_ortt() -> None:
    assert len(ORTT_SENTENCES) == 50
    for row in ORTT_SENTENCES:
        assert legacy.detect_font(row["legacy"]) == {"font": "ORTTSarala", "confidence": 1.0}, row["legacy"]
        assert legacy.to_unicode_auto(row["legacy"]) == row["unicode"]


@pytest.mark.parametrize("typed", AKRUTI_WORDS)
def test_akruti_words_are_akruti(typed: str) -> None:
    assert legacy.detect_font(typed) == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto(typed) == legacy.to_unicode(typed, font="AkrutiOriSarala")


@pytest.mark.parametrize(("typed", "font", "word"), [("DLúf", "ORTTSarala", "ଉତ୍କଳ"), ("Kãc", "AkrutiOriSarala", "କ୍ରମ")])
def test_a_key_that_is_a_vowel_sign_in_the_other_font_does_not_decide(typed: str, font: str, word: str) -> None:
    assert legacy.detect_font(typed) == {"font": font, "confidence": 1.0}
    assert legacy.to_unicode_auto(typed) == word


def test_the_confidence_is_the_share_of_known_words_for_the_font() -> None:
    assert legacy.detect_font("IWÿò@û Kcð JXÏÞA") == {"font": "AkrutiOriSarala", "confidence": 2 / 3}


def test_a_tie_gives_no_font_and_leaves_the_text() -> None:
    assert legacy.detect_font("IWÿò@û JXÏÞA") == {"font": None, "confidence": 0.5}
    assert legacy.to_unicode_auto("IWÿò@û JXÏÞA") == "IWÿò@û JXÏÞA"


@pytest.mark.parametrize("text", ["", "   ", "Hello, world!", "JXA 123", "café", "ùcøiêcú", "^ò«û", "IWÿò@ûJXÏÞA"])
def test_text_with_no_known_word_has_no_font(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize("text", ["JXÏÞA,", "(JXÏÞA).", "JXÏÞA!  JXÏÞA?", '"JXÏÞA"'])
def test_punctuation_at_the_ends_of_a_word_is_left_out(text: str) -> None:
    assert legacy.detect_font(text)["font"] == "ORTTSarala"


@pytest.mark.parametrize("text", ["ଓଡ଼ିଆ", "ଓଡ଼ିଆ IWÿò@û", "JXÏÞA ।", "JXÏÞA ॥", "JXÏÞA \u0b00", "JXÏÞA \u0b7f"])
def test_text_with_odia_letters_or_a_danda_is_already_unicode(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize("text", ["JXÏÞA \u0aff", "JXÏÞA \u0b80", "JXÏÞA \u0963", "JXÏÞA \u0966"])
def test_code_points_next_to_the_odia_block_and_dandas_do_not_block_a_guess(text: str) -> None:
    assert legacy.detect_font(text)["font"] == "ORTTSarala"


def test_a_word_of_ascii_characters_only_counts_for_no_font() -> None:
    assert legacy.detect_font("K") == {"font": None, "confidence": 0.0}
    assert legacy.detect_font("IWÿò@û Kcð JXÏÞA K bm 2026") == {"font": "AkrutiOriSarala", "confidence": 2 / 3}
    assert legacy.detect_font("JXÏÞA K") == {"font": "ORTTSarala", "confidence": 1.0}


ENGLISH = (
    "I am at home",
    "Files: *",
    "whether or not they are linked directly with the Library itself.",
    "Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>",
    "You are not responsible for enforcing compliance by third parties to this License.",
    "Hello, world! 123 + 456 = 579",
)


@pytest.mark.parametrize("text", ENGLISH)
def test_plain_english_is_left_as_it_is(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


def test_two_thousand_seeded_ascii_lines_are_left_as_they_are() -> None:
    rng = random.Random(194)
    alphabet = string.ascii_letters + string.digits + string.punctuation + "   "
    lines = ["".join(rng.choices(alphabet, k=rng.randint(1, 80))) for _ in range(2000)]
    assert [line for line in lines if legacy.to_unicode_auto(line) != line] == []


@pytest.mark.parametrize(
    "text",
    ["Niels Möller wrote this code.", "The hotel in Köln is near the station.", "Köln", "£5", "Price £5", "Malmö"],
)
def test_latin_text_with_one_accented_letter_or_a_symbol_has_no_font(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


def test_a_danda_key_is_no_evidence_of_a_font() -> None:
    assert legacy.to_unicode("Kö", font="AkrutiOriSarala") == "କ ।"
    assert spell.is_correct("କ")
    assert legacy.detect_font("Kö") == {"font": None, "confidence": 0.0}
    assert legacy.detect_font("IWÿò@ûö") == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto("IWÿò@ûö") == "ଓଡ଼ିଆ ।"


def test_a_conversion_that_starts_with_a_sign_is_no_word() -> None:
    assert legacy.to_unicode("è", font="AkrutiOriSarala") == "୍ସ"
    assert spell.is_correct("୍ସ")
    assert legacy.detect_font("è") == {"font": None, "confidence": 0.0}
    assert legacy.detect_font("Kãc") == {"font": "AkrutiOriSarala", "confidence": 1.0}


def test_one_symbol_alone_can_match_a_font() -> None:
    assert legacy.detect_font("½") == {"font": "ORTTSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto("½") == "ଷ୍ଟ"


def test_a_latin_word_that_converts_to_a_known_word_can_match_a_font() -> None:
    assert legacy.detect_font("ciò") == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto("ciò") == "ମସି"


@pytest.mark.parametrize("text", ["a¤", "c¥", "d¤"])
def test_a_key_that_the_font_turns_into_an_empty_string_is_no_evidence(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize(
    "text",
    ["Ez egy jó film.", "Elle a dû partir.", "É um bom dia", "jó", "dû", "É"],
)
def test_short_latin_words_do_not_convert_hungarian_french_or_portuguese(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize(
    "text",
    [
        "Ez egy jó, film.",
        "Ez egy jó: film.",
        'Ez egy "jó" film.',
        "Elle a dû. partir.",
        '"É um bom dia',
        "Ez egy jó?",
        "jó!",
        "jó;",
        "Ez egy 'jó' film.",
    ],
)
def test_end_marks_on_short_latin_words_still_leave_the_text_unchanged(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


def test_the_intended_marks_include_typographic_quotes_that_a_font_maps_to_odia() -> None:
    from openodia.legacy._detect import _INTENDED_MARKS, _SENTENCE_MARKS, _maps_to_odia

    typographic = "\u201c\u201d\u2018\u2019\u00ab\u00bb"
    ascii_marks = ".?!,;:'\""
    for char in typographic:
        assert char in _INTENDED_MARKS
        assert _maps_to_odia(char)
        assert char not in _SENTENCE_MARKS
    for char in ascii_marks:
        assert char in _INTENDED_MARKS
        assert char in _SENTENCE_MARKS
    assert _INTENDED_MARKS == ascii_marks + typographic


def test_a_word_keeps_typographic_quotes_that_a_font_maps_to_odia() -> None:
    assert legacy.detect_font("Yû«") == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto("Yû«") == "ଣାନ୍ତ"
    assert legacy.detect_font("M”") == {"font": "ORTTSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto("M”") == "ଖଡ୍ଗ"


@pytest.mark.parametrize("text", ["LÞ", "Kò Pû"])
def test_a_text_of_only_short_legacy_words_gets_no_font(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


def test_a_text_that_mixes_the_two_fonts_gets_one_font_for_all_words() -> None:
    mixed = "JXÏÞA JXÏÞA IWÿò@û"
    assert legacy.detect_font(mixed) == {"font": "ORTTSarala", "confidence": 2 / 3}
    assert legacy.to_unicode_auto(mixed) == "ଓଡ଼ିଆ ଓଡ଼ିଆ ଐଠÿòଅ୰"
    assert legacy.to_unicode_auto("IWÿò@û") == "ଓଡ଼ିଆ"
    runs = [legacy.to_unicode_auto(run) for run in ("JXÏÞA JXÏÞA", "IWÿò@û")]
    assert runs == ["ଓଡ଼ିଆ ଓଡ଼ିଆ", "ଓଡ଼ିଆ"]


@pytest.mark.parametrize("space", ["\n", "\t", "\r\n", "\u00a0", "\u2003", "  "])
def test_a_word_ends_at_any_whitespace(space: str) -> None:
    assert legacy.detect_font(f"JXÏÞA{space}JXÏÞA") == {"font": "ORTTSarala", "confidence": 1.0}
    assert legacy.detect_font(f"bm{space}IWÿò@û") == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto(f"JXÏÞA{space}JXÏÞA") == f"ଓଡ଼ିଆ{space}ଓଡ଼ିଆ"


@pytest.mark.parametrize("text", ["“JXÏÞA”", "‘JXÏÞA’", "«JXÏÞA»", "JXÏÞA…", "JXÏÞA–"])
def test_punctuation_that_is_not_ascii_is_not_left_out(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


def test_text_that_is_unchanged_keeps_its_form() -> None:
    assert legacy.to_unicode_auto("cafe\u0301") == "cafe\u0301"
    assert len(legacy.to_unicode_auto("cafe\u0301")) == 5


@pytest.mark.parametrize("call", [legacy.detect_font, legacy.to_unicode_auto])
def test_text_must_be_a_string(call: Callable[[bytes], object]) -> None:
    with pytest.raises(TypeError, match="^text must be str; turn legacy font bytes into keystrokes with decode first$"):
        call(b"JX")


WORD_RULE = (
    "A word counts for a font only when it holds a non-ASCII key that the font does not turn into only spaces and dandas, "
    "or into nothing, because English text is typed with the same ASCII keys and AkrutiOriSarala types the danda with `ö`. "
    "A word of one or two letters, as `str.isalpha` sees each character after `.?!,;:` and ASCII quotes at the ends are left "
    "out, does not count, because Latin text produces such words (`jó`, `dû`, `É`). The typographic quotes `“`, `”`, `‘`, `’`, "
    "`«` and `»` stay, because a font maps each of those keys to Odia. A text made only of such short words still gets no "
    "font, even when the keys are legacy font keys (`LÞ`, `Kò Pû`). Its conversion, "
    "with ASCII punctuation, whitespace and dandas at the ends left out, must start with a letter, as `str.isalpha` sees "
    "it, and be a word that `spell.is_correct` accepts."
)
DETECT_SENTENCE = (
    "`legacy.detect_font(text)` converts each word of the text with each font and picks the font whose result has the "
    "most words that `spell.is_correct` accepts. A word is a run of characters between whitespace, as `str.split` sees it. "
    + WORD_RULE
    + " It returns a dict with the keys `font` and `confidence`, typed as `FontGuess`. "
    "`confidence` is the count for that font divided by the count for all fonts. `legacy.to_unicode_auto(text)` converts "
    "the whole text with that font. A tie, text with no known word, text of ASCII words only, and text with an Odia code "
    "point or a danda get no font, and `to_unicode_auto` leaves them as they are, so plain ASCII text does not change. "
    "A text that mixes the two fonts gets the one font with the most known words, and the words of the other font are "
    "converted with it and come out wrong: split such a text into runs of one font and call `to_unicode_auto` on each run. "
    "For example, `Niels Möller wrote this code.`, `Köln` and `£5` get no font, and `½` alone gets ORTTSarala (`ଷ୍ଟ`). "
    "Hungarian `Ez egy jó film.`, French `Elle a dû partir.` and Portuguese `É um bom dia` get no font. Latin text can "
    "still match when a longer word converts to a known word: `detect_font` gives AkrutiOriSarala for Italian `ciò` "
    "(`ମସି`). Pass `font` to `to_unicode` when you know the font."
)
DETECT_DOCSTRING = (
    "Guess which font in `SUPPORTED_FONTS` the keystrokes in `text` were typed in. Each word of `text` is converted with "
    "each font. A word is a run of characters between whitespace, as `str.split` sees it. "
    + WORD_RULE
    + " The guess is the font whose result has the most words that `spell.is_correct` accepts. `confidence` is "
    "that count divided by the count for all fonts. `font` is None, with confidence 0.0, when no result has a known word or "
    "when `text` holds an Odia code point (U+0B00 to U+0B7F) or a danda (U+0964, U+0965), because that text is already "
    "Unicode. On a tie, `font` is None and `confidence` is the share of each tied font. A text that mixes the two fonts "
    "gets the one font with the most known words, and the words of the other font are converted with it and come out "
    "wrong. Raises: TypeError: `text` is not `str`."
)
AUTO_DOCSTRING = (
    "Convert `text` with the font `detect_font` picks, or return it unchanged when it picks none. ASCII text has no known "
    "word, so it comes back unchanged. Raises: TypeError: `text` is not `str`."
)
GUESS_DOCSTRING = "The font `detect_font` picks, or None, and the share of known words for it."


def _flat(text: str | None) -> str:
    assert text is not None
    return " ".join(text.replace("``", "`").split())


@pytest.mark.parametrize(
    "page", ["README.md", "docs/index.md", "docs/llms.txt", "CHANGELOG.md", "openodia/legacy/__init__.py"]
)
def test_each_page_states_how_the_font_is_guessed(page: str) -> None:
    assert DETECT_SENTENCE in _flat((ROOT / page).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("doc", "expected"),
    [
        (legacy.detect_font.__doc__, DETECT_DOCSTRING),
        (legacy.to_unicode_auto.__doc__, AUTO_DOCSTRING),
        (legacy.FontGuess.__doc__, GUESS_DOCSTRING),
    ],
)
def test_each_docstring_states_the_rule(doc: str | None, expected: str) -> None:
    assert _flat(doc) == expected


@pytest.mark.parametrize("page", ["README.md", "docs/index.md"])
def test_the_detect_examples_on_each_page_are_what_the_functions_give(page: str) -> None:
    lines = (ROOT / page).read_text(encoding="utf-8").splitlines()
    assert "legacy.detect_font(\"IWÿò@û\")  # {'font': 'AkrutiOriSarala', 'confidence': 1.0}" in lines
    assert "legacy.to_unicode_auto(\"JXÏÞA\")  # 'ଓଡ଼ିଆ'" in lines
    assert repr(legacy.detect_font("IWÿò@û")) == "{'font': 'AkrutiOriSarala', 'confidence': 1.0}"
    assert legacy.to_unicode_auto("JXÏÞA") == "ଓଡ଼ିଆ"
