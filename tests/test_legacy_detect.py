import json
from collections.abc import Callable
from pathlib import Path

import pytest

from openodia import legacy
from openodia.legacy import _detect

ROOT = Path(__file__).resolve().parents[1]
ORTT_SENTENCES = json.loads((ROOT / "tests" / "fixtures" / "legacy_ortt_sentences.json").read_text(encoding="utf-8"))[
    "ORTTSarala"
]
AKRUTI_WORDS = ("IWÿò@û", "bûeZ", "Kcð", "ùiaû", "gòlû", "ù_ûLeú", "ùcøiêcú", "^ò«û")


def test_each_font_has_its_own_vowel_sign_keys() -> None:
    assert _detect._EVIDENCE == {
        "ORTTSarala": frozenset("ÊËÌÐÑÒ×Þßàãäåæóô‡"),
        "AkrutiOriSarala": frozenset("éêëìíðò÷øùúû"),
    }


def test_the_fifty_ortt_sentences_are_ortt() -> None:
    assert len(ORTT_SENTENCES) == 50
    for row in ORTT_SENTENCES:
        guess = legacy.detect_font(row["legacy"])
        assert guess["font"] == "ORTTSarala", row["legacy"]
        assert guess["confidence"] == 1.0
        assert legacy.to_unicode_auto(row["legacy"]) == row["unicode"]


@pytest.mark.parametrize("typed", AKRUTI_WORDS)
def test_akruti_words_are_akruti(typed: str) -> None:
    assert legacy.detect_font(typed) == {"font": "AkrutiOriSarala", "confidence": 1.0}
    assert legacy.to_unicode_auto(typed) == legacy.to_unicode(typed, font="AkrutiOriSarala")


def test_the_confidence_is_the_share_of_the_winning_fonts_keys() -> None:
    assert legacy.detect_font("JXÏÞA ùû ò") == {"font": "AkrutiOriSarala", "confidence": 0.75}
    assert legacy.detect_font("ÞÐÒ û") == {"font": "ORTTSarala", "confidence": 0.75}


def test_a_tie_gives_no_font_and_leaves_the_text() -> None:
    assert legacy.detect_font("Þû") == {"font": None, "confidence": 0.5}
    assert legacy.to_unicode_auto("Þû") == "Þû"


@pytest.mark.parametrize("text", ["", "Hello, world!", "JXA 123", "K", "\u00e7a"])
def test_text_without_vowel_sign_keys_has_no_font(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize("text", ["ଓଡ଼ିଆ", "ଓଡ଼ିଆ ùû", "ÞÐ ।", "ÞÐ ॥", "ÞÐ\u0b00", "ÞÐ\u0b7f"])
def test_text_with_odia_letters_or_a_danda_is_already_unicode(text: str) -> None:
    assert legacy.detect_font(text) == {"font": None, "confidence": 0.0}
    assert legacy.to_unicode_auto(text) == text


@pytest.mark.parametrize("text", ["ÞÐ\u0aff", "ÞÐ\u0b80", "ÞÐ\u0963", "ÞÐ\u0966"])
def test_code_points_next_to_the_odia_block_and_dandas_do_not_block_a_guess(text: str) -> None:
    assert legacy.detect_font(text)["font"] == "ORTTSarala"


def test_accented_latin_text_can_look_like_akruti() -> None:
    assert legacy.detect_font("café") == {"font": "AkrutiOriSarala", "confidence": 1.0}


@pytest.mark.parametrize("call", [legacy.detect_font, legacy.to_unicode_auto])
def test_text_must_be_a_string(call: Callable[[bytes], object]) -> None:
    with pytest.raises(TypeError, match="^text must be str; turn legacy font bytes into keystrokes with decode first$"):
        call(b"JX")


DETECT_SENTENCE = (
    "`legacy.detect_font(text)` guesses the font from the keys for vowel signs, the left matra and the reph, because no "
    "two fonts share one of those keys. It returns a dict with the keys `font` and `confidence`, typed as `FontGuess`. "
    "`legacy.to_unicode_auto(text)` converts with that font. Text with an Odia code point or a danda gets no font and "
    "stays as it is. Latin text with accented letters, such as `café`, can look like AkrutiOriSarala, so pass `font` "
    "to `to_unicode` when you know the font."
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
