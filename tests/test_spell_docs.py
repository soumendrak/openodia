"""The ranking rule in the docstring, AGENTS.md, the docs and the CHANGELOG, run against the code."""

import math
import unicodedata
from pathlib import Path

import pytest

from openodia import spell

_ROOT = Path(__file__).resolve().parent.parent
_PASSAGES = {
    "docstring": (
        None,
        "closest akshara distance first. Words at the same akshara distance are ordered by a score, lowest first, then by code point: the Damerau-Levenshtein distance over NFC code points, plus {q} times a weighted akshara distance, minus {c} times the natural log of how often the word appears in the dictionary. The weighted akshara distance counts a replaced akshara as 1 when the two have the same number of consonants and differ in one part only (one consonant letter, the vowel sign and other marks, or the final halant). It counts 2 when they differ in more parts or have different numbers of consonants, as ``ସ`` and ``ସ୍ୱ`` do. One letter of distance weighs the same as appearing e**(1/{c}), about {letter}, times as often. A replaced akshara that costs 2 weighs {q} more than one that costs 1, the same as appearing about {akshara} times less often, so ``ବିସ୍ୱ`` gives ``ବିଶ୍ୱ`` before the common ``ବିଟ୍``. For ``ବୀଚ୍ଛେଦ``, ``ବିଚ୍ଛେଦ`` (one letter away, seen {near} times in the dictionary) ranks ahead of ``ଉଚ୍ଛେଦ`` (two letters away, seen {far} times). A vowel sign such as ``ୈ`` or ``ୌ`` is one NFC code point, so it counts as one letter: ``ଭାବୈଲା`` gives ``ଭାବିଲା`` first. ``correct_text`` replaces each unknown Odia word with its first suggestion and leaves whitespace, punctuation, digits and non-Odia text as written. It does not join or split words. A word with no candidate within distance 2 is left as written.",
    ),
    "AGENTS.md": (
        "AGENTS.md",
        "Candidates are ranked by akshara distance. At the same akshara distance they are ranked by letter (NFC code point, so a vowel sign such as `ୌ` is one letter) distance, plus {q} times a weighted akshara distance, minus {c} times the natural log of how often the word appears in the bundled dictionary, then by code point. The weighted akshara distance counts a replaced akshara as 1 when the two have the same number of consonants and differ in one part only (one consonant letter, the vowel sign and other marks, or the final halant). It counts 2 when they differ in more parts or have different numbers of consonants, as `ସ` and `ସ୍ୱ` do. So each letter closer counts as much as appearing about {letter} times as often, and a replaced akshara that costs 2 counts as much as appearing about {akshara} times less often than one that costs 1.",
    ),
    "docs/index.md": (
        "docs/index.md",
        "- A suggestion is a dictionary word within akshara edit distance 2, closest first. Among words at the same akshara distance, each letter closer counts as much as appearing about {letter} times as often in the offline dictionary. Replacing an akshara by one that differs in more than one part (`ତା` by `ମି`) or that has a different number of consonants (`ସ` by `ସ୍ୱ`, `ସ୍ୱ` by `ଟ୍`) counts as much as appearing about {akshara} times less often than a one-part change (`ତା` by `ତି`). Letters are NFC code points, so a vowel sign such as `ୌ` is one letter.",
    ),
    "docs/guides/text-processing.md": (
        "docs/guides/text-processing.md",
        "`spell` looks words up in the offline dictionary. `suggest` returns the closest dictionary words (akshara edit distance at most 2). Among words at the same akshara distance, each letter closer counts as much as appearing about {letter} times as often in the dictionary, and replacing an akshara by one that differs in more than one part, or that has a different number of consonants (`ସ` by `ସ୍ୱ`), counts as much as appearing about {akshara} times less often than a one-part change, so `ବୀଚ୍ଛେଦ` gives `ବିଚ୍ଛେଦ` before the more frequent `ଉଚ୍ଛେଦ`. Letters are NFC code points, so a vowel sign such as `ୈ` is one letter and `ଭାବୈଲା` gives `ଭାବିଲା` first.",
    ),
    "CHANGELOG.md": (
        "CHANGELOG.md",
        "Suggestions use akshara edit distance up to 2 against the offline dictionary, ranked by akshara distance, then, at the same akshara distance, by letter distance weighed against how often the word appears there (each letter closer counts as much as appearing about {letter} times as often, and an akshara replaced by one that differs in more than one part, or that has a different number of consonants (`ସ` by `ସ୍ୱ`), counts as much as appearing about {akshara} times less often than a one-part change), so `spell.suggest`, `spell.correct_text` and `openodia spell` output pick `ବିଚ୍ଛେଦ` for `ବୀଚ୍ଛେଦ` and `ସ୍ୱିଗଲିଙ୍ଗ୍` for `ଶ୍ୱିଗଲିଙ୍ଗ୍`; `spell.is_correct` and `openodia spell --check` are unchanged by this ranking.",
    ),
}
_SUBSTITUTION_EXAMPLES = (
    ("\u0b38", "\u0b38\u0b4d\u0b71", 2),
    ("\u0b38\u0b4d\u0b71", "\u0b1f\u0b4d", 2),
    ("\u0b24\u0b3e", "\u0b2e\u0b3f", 2),
    ("\u0b24\u0b3e", "\u0b24\u0b3f", 1),
)


def _flat(text: str) -> str:
    return " ".join(text.split())


def _live() -> dict[str, str | int]:
    frequency = spell._frequencies()
    return {
        "c": f"{spell._FREQUENCY_WEIGHT:g}",
        "q": f"{spell._AKSHARA_WEIGHT:g}",
        "letter": f"{math.exp(1 / spell._FREQUENCY_WEIGHT):.1f}",
        "akshara": f"{math.exp(spell._AKSHARA_WEIGHT / spell._FREQUENCY_WEIGHT):.0f}",
        "near": frequency["\u0b2c\u0b3f\u0b1a\u0b4d\u0b1b\u0b47\u0b26"],
        "far": frequency["\u0b09\u0b1a\u0b4d\u0b1b\u0b47\u0b26"],
    }


def _text(source: str | None) -> str:
    if source is None:
        assert spell.__doc__ is not None
        return _flat(spell.__doc__)
    return _flat((_ROOT / source).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", sorted(_PASSAGES))
def test_the_ranking_passage_states_the_live_weights_and_the_consonant_count_rule(name: str) -> None:
    source, template = _PASSAGES[name]
    assert template.format(**_live()) in _text(source), name


@pytest.mark.parametrize(("left", "right", "cost"), _SUBSTITUTION_EXAMPLES)
def test_each_substitution_example_in_the_docs_costs_what_the_docs_say(left: str, right: str, cost: int) -> None:
    assert spell._substitution(unicodedata.normalize("NFC", left), unicodedata.normalize("NFC", right)) == cost


def test_the_ranking_examples_in_the_docs_hold_on_live_output() -> None:
    wide = spell.suggest("\u0b2c\u0b3f\u0b38\u0b4d\u0b71", top_k=100)
    assert wide.index("\u0b2c\u0b3f\u0b36\u0b4d\u0b71") < wide.index("\u0b2c\u0b3f\u0b1f\u0b4d")
    typo = "\u0b2c\u0b40\u0b1a\u0b4d\u0b1b\u0b47\u0b26"
    near = "\u0b2c\u0b3f\u0b1a\u0b4d\u0b1b\u0b47\u0b26"
    far = "\u0b09\u0b1a\u0b4d\u0b1b\u0b47\u0b26"
    assert spell._letter_distance(typo, near) == 1
    assert spell._letter_distance(typo, far) == 2
    assert spell.suggest(typo, top_k=1) == [near]
    assert spell._frequencies()[near] < spell._frequencies()[far]


def test_the_documented_weights_are_exactly_three_and_eighty_five_hundredths() -> None:
    assert spell._AKSHARA_WEIGHT == 3
    assert spell._FREQUENCY_WEIGHT == 0.85
