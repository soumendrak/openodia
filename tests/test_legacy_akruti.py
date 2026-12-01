import hashlib
import json
import re
import unicodedata
from pathlib import Path

import pytest

from openodia import legacy
from openodia.legacy import _convert

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "openodia" / "legacy" / "fonts" / "AkrutiOriSarala.json"
REFERENCE = ROOT / "tests" / "fixtures" / "legacy_akruti_reference.json"
RULE_PAGES = ("CHANGELOG.md", "docs/index.md", "openodia/legacy/__init__.py")
RULE = (
    "For AkrutiOriSarala the syllable rules above apply with its own keys. The left matra is `ù`, and its right "
    "halves `÷`, `û` and `ø` give ୈ, ୋ and ୌ (`ùKû` gives `କୋ`). The reph is `ð` (`Kûð` gives `ର୍କା`). A Unicode "
    "`଼` follows the nukta rule (`Wû଼` gives `ଡ଼ା`). `Wÿ` and `Xÿ` give ଡ଼ and ଢ଼. The `ú` half-ta rule and the "
    "numeric separator rule are for ORTTSarala only (`Kú` gives `କୀ` and `1û2` gives `୧ା୨`). The AkrutiOriSarala glyph table comes from the OdiaWikimedia Akruti-Sarala converter, with "
    "one change: `Gø` gives `ଐ`, where that converter puts a space before `ଐ`."
)
TABLE_SHA256 = "8a790e942347efb679502b802668ca229c3039f0543807d17ec27d589288f069"


def akruti(text: str) -> str:
    return legacy.to_unicode(text, font="AkrutiOriSarala")


def _page(name: str) -> str:
    return " ".join((ROOT / name).read_text(encoding="utf-8").replace("``", "`").split())


def test_akruti_is_the_second_supported_font() -> None:
    assert legacy.SUPPORTED_FONTS == ("ORTTSarala", "AkrutiOriSarala")


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("IWÿò@û", "ଓଡ଼ିଆ"),
        ("bûeZ", "ଭାରତ"),
        ("Kcð", "କର୍ମ"),
        ("ùiaû", "ସେବା"),
        ("gòlû", "ଶିକ୍ଷା"),
        ("ù_ûLeú", "ପୋଖରୀ"),
        ("ùcøiêcú", "ମୌସୁମୀ"),
        ("CZþKk", "ଉତ୍କଳ"),
        ("^ò«û", "ନିନ୍ତା"),
    ],
)
def test_words_typed_in_akruti_convert(typed: str, expected: str) -> None:
    assert akruti(typed) == expected


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("ùK", "କେ"),
        ("ùK÷", "କୈ"),
        ("ùKû", "କୋ"),
        ("ùKø", "କୌ"),
        ("ùKÛû", "କ୍ଧୋ"),
        ("ûù", "ୋ"),
        ("Kð", "ର୍କ"),
        ("Kûð", "ର୍କା"),
        ("Kðð", "ର୍କ"),
        ("KðKð", "ର୍କର୍କ"),
        ("ð", "ର୍"),
        ("Wÿ", "ଡ଼"),
        ("Wû଼", "ଡ଼ା"),
        ("Kú", "କୀ"),
        ("1û2", "୧ା୨"),
        ("Xÿ", "ଢ଼"),
        ("Gø", "ଐ"),
        ("ìï", "୍ରୂୂ"),
        (" û", " ।"),
        ("÷÷÷", ""),
    ],
)
def test_akruti_keys_follow_the_documented_rules(typed: str, expected: str) -> None:
    assert akruti(typed) == expected


def test_akruti_output_is_nfc_with_the_nukta_as_its_own_mark() -> None:
    assert [hex(ord(char)) for char in akruti("Wÿ")] == ["0xb21", "0xb3c"]
    assert unicodedata.is_normalized("NFC", akruti("IWÿò@û"))


def test_reference_outputs_from_the_odiawikimedia_converter_are_kept() -> None:
    data = json.loads(REFERENCE.read_text(encoding="utf-8"))
    rows = data["rows"]
    assert len(rows) == 709
    assert len({row["typed"] for row in rows}) == len(rows)
    for row in rows:
        assert akruti(row["typed"]) == row["reference"], row


def test_the_table_values_are_odia_text_except_the_purnacheda_pairs() -> None:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    allowed = {chr(code) for code in range(0x0B00, 0x0B80)} | {"\u200c", "\u200d"}
    odd = [(key, value) for key, value in table["pairs"] if not set(value) <= allowed]
    assert odd == [(" û", " ।"), ("ö", " ।")]
    assert ["ଏø", "ଐ"] in table["pairs"]


def test_the_table_is_pinned_with_one_pair_per_line() -> None:
    table = json.loads(TABLE.read_text(encoding="utf-8"))
    canonical = json.dumps(table, sort_keys=True, ensure_ascii=False).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == TABLE_SHA256
    pair_lines = [line for line in TABLE.read_text(encoding="utf-8").splitlines() if line.startswith("    [")]
    assert len(pair_lines) == len(table["pairs"]) == 200
    assert table["source"] == "https://github.com/OdiaWikimedia/Converter"
    assert _convert._FONTS["AkrutiOriSarala"].reph == "ð"


@pytest.mark.parametrize("page", RULE_PAGES)
def test_each_rules_page_states_the_akruti_rules(page: str) -> None:
    assert RULE in _page(page)


@pytest.mark.parametrize("page", ("README.md", "docs/index.md"))
def test_the_akruti_example_on_each_page_is_what_to_unicode_gives(page: str) -> None:
    line = 'legacy.to_unicode("IWÿò@û", font="AkrutiOriSarala")  # \'ଓଡ଼ିଆ\''
    assert line in (ROOT / page).read_text(encoding="utf-8").splitlines()
    assert akruti("IWÿò@û") == "ଓଡ଼ିଆ"


def test_every_example_in_the_akruti_rules_is_what_to_unicode_gives() -> None:
    examples = re.findall(r"`([^`]+)` gives `([^`]+)`", RULE)
    assert len(examples) == 6
    for typed, expected in examples:
        assert akruti(typed) == expected, typed
