import json
from collections.abc import Callable
from pathlib import Path

import pytest

from openodia import legacy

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


def test_a_single_letter_can_match_the_wrong_font() -> None:
    assert legacy.detect_font("K") == {"font": "AkrutiOriSarala", "confidence": 1.0}


@pytest.mark.parametrize("call", [legacy.detect_font, legacy.to_unicode_auto])
def test_text_must_be_a_string(call: Callable[[bytes], object]) -> None:
    with pytest.raises(TypeError, match="^text must be str; turn legacy font bytes into keystrokes with decode first$"):
        call(b"JX")


DETECT_SENTENCE = (
    "`legacy.detect_font(text)` converts the text with each font and picks the font whose result has the "
    "most words that `spell.is_correct` accepts. It returns a dict with the keys `font` and `confidence`,"
    " typed as `FontGuess`. `legacy.to_unicode_auto(text)` converts with that font. A tie, text with no k"
    "nown word, and text with an Odia code point or a danda get no font, and `to_unicode_auto` leaves the"
    "m as they are. A short text can match the wrong font: `K` is the word `କ` in AkrutiOriSarala. Pass `"
    "font` to `to_unicode` when you know the font."
)


@pytest.mark.parametrize(
    "page", ["README.md", "docs/index.md", "docs/llms.txt", "CHANGELOG.md", "openodia/legacy/__init__.py"]
)
def test_each_page_states_how_the_font_is_guessed(page: str) -> None:
    text = " ".join((ROOT / page).read_text(encoding="utf-8").replace("``", "`").split())
    assert DETECT_SENTENCE in text


@pytest.mark.parametrize("page", ["README.md", "docs/index.md"])
def test_the_detect_examples_on_each_page_are_what_the_functions_give(page: str) -> None:
    lines = (ROOT / page).read_text(encoding="utf-8").splitlines()
    assert "legacy.detect_font(\"IWÿò@û\")  # {'font': 'AkrutiOriSarala', 'confidence': 1.0}" in lines
    assert "legacy.to_unicode_auto(\"JXÏÞA\")  # 'ଓଡ଼ିଆ'" in lines
    assert repr(legacy.detect_font("IWÿò@û")) == "{'font': 'AkrutiOriSarala', 'confidence': 1.0}"
    assert legacy.to_unicode_auto("JXÏÞA") == "ଓଡ଼ିଆ"
