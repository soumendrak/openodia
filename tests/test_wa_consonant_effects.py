"""The CHANGELOG entry for `ୱ` as a consonant: what it says about hyphenate and spell, run against the code."""

import re
import unicodedata
from pathlib import Path


from openodia import cli, sandhi, spell, syllable
from openodia.corpus.dictionary import get_dictionary

_ODIA_RUN = re.compile(r"[\u0b00-\u0b7f]+")
_PAIR = re.compile(r'`(?P<call>[a-z_.]+)\("(?P<arg>[^"`]+)"\)` gives `(?P<new>[^`]+)` \(it gave `(?P<old>[^`]+)`\)')
_PINNED_OLD = {
    ("hyphenate", "ଭୁବନେଶ୍ୱର"): "ଭୁ-ବ-ନେ-ଶ୍ୱର",
    ("hyphenate", "ଅଣ୍ଡରୱର୍କସ୍"): "ଅ-ଣ୍ଡ-ରୱର୍କ-ସ୍",
    ("correct_text", "ୱାଟଶୁ"): "ୱାଟର",
    ("correct_text", "ୱାଶେଲ"): "ୱାସେଲ",
}
_CALLS = {"hyphenate": syllable.hyphenate, "correct_text": spell.correct_text}
_OUTLINE = (
    "- `ୱ` as a consonant also changes `syllable.hyphenate`, `spell.suggest`, `spell.correct_text` and `openodia spell`. "
    "`hyphenate` used to treat `ୱ` as a break with no hyphen beside it, and now puts a hyphen between aksharas: "
    "<pair>, and <pair>. "
    "Spell ranking counts aksharas, and a conjunct with `ୱ` is now one akshara. "
    "The ranking also weighs a replaced akshara (see the `openodia.spell` entry above), "
    "so the first suggestion changes for some misspelt words with `ୱ`: "
    "<pair>, and <pair>. "
    "`spell.is_correct`, `openodia spell --check` and `sandhi.split` do not change."
)


def _line() -> str:
    changelog = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
    [line] = [line for line in changelog.splitlines() if line.startswith("- `ୱ` as a consonant also changes")]
    return line


def _pairs() -> list[tuple[str, str, str, str]]:
    return [(m["call"], m["arg"], m["new"], m["old"]) for m in _PAIR.finditer(_line())]


def _wa_words() -> list[str]:
    tokens = {token for value in get_dictionary().values() for token in _ODIA_RUN.findall(unicodedata.normalize("NFC", value))}
    return sorted(token for token in tokens if "ୱ" in token)


def test_the_changelog_wa_effects_line_is_its_pinned_wording_around_the_examples() -> None:
    assert _PAIR.sub("<pair>", _line()) == _OUTLINE


def test_each_changelog_effect_example_gives_its_stated_new_output() -> None:
    pairs = _pairs()
    assert len(pairs) == 4
    for call, arg, new, _old in pairs:
        assert _CALLS[call.rsplit(".", 1)[-1]](arg) == new, (call, arg)


def test_each_changelog_effect_example_states_the_pinned_pre_fix_output_as_its_old_one() -> None:
    pairs = _pairs()
    assert {(call, arg) for call, arg, _new, _old in pairs} == set(_PINNED_OLD)
    for call, arg, new, old in pairs:
        assert old == _PINNED_OLD[call, arg], (call, arg)
        assert new != old, (call, arg)


def test_hyphenate_puts_a_hyphen_between_all_aksharas_of_each_dictionary_word_with_wa() -> None:
    words = _wa_words()
    assert len(words) > 3000
    for word in words:
        assert syllable.hyphenate(word) == "-".join(syllable.split(word)), word


def test_the_changelog_names_the_calls_that_do_not_change() -> None:
    assert spell.is_correct("ଭୁବନେଶ୍ୱର")
    assert not spell.is_correct("ବିସ୍ୱ")
    assert sandhi.split("ଭୁବନେଶ୍ୱର") == ["ଭୁବନେଶ୍ୱର"]
    assert cli.main(["spell", "--check", "ଭୁବନେଶ୍ୱର"]) == 0
