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
CATALOG = "https://www.akruti.com/downloads/font-catalogs/Oriya/Akruti%20Regular%20Oriya%20%282006%29%20Font%20Catalog.pdf"
RULE = (
    "For AkrutiOriSarala the syllable rules above apply with its own keys. The left matra is `ù`, and its right "
    "halves `÷`, `û` and `ø` give ୈ, ୋ and ୌ (`ùKû` gives `କୋ`). The reph is `ð` (`Kûð` gives `ର୍କା`). A Unicode "
    "`଼` follows the nukta rule (`Wû଼` gives `ଡ଼ା`). `Wÿ` and `Xÿ` give ଡ଼ and ଢ଼. The `ú` half-ta rule and the "
    "numeric separator rule are for ORTTSarala only (`Kú` gives `କୀ` and `1û2` gives `୧ା୨`). The AkrutiOriSarala glyph table comes from the OdiaWikimedia Akruti-Sarala converter, with one change: "
    "`Gø` gives `ଐ`, where that converter puts a space before `ଐ`. As in that converter, the table has `ô` only after `[`, `]`, `L`, `c` and `_` "
    "(`[ô` gives `ଥି`, `cô` gives `ତ୍ମ` and `_ô` gives `ତ୍ପ`), and `to_unicode` leaves any other `ô` as typed (`Kô` gives `କô`). "
    "The text of the Akruti 2006 fonts catalog, "
    + CATALOG
    + ", has `ô` only after `[`, in `RûYò[ôfû` (`RûYò[ôfû` gives `ଜାଣିଥିଲା`). "
    "Some other keys have two readings, one in this table and one in the SIL map of AkrutiOriSarala-99; the docs list them, and this table follows the converter."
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
    assert sum("ô" in row["typed"] for row in rows) == 15


@pytest.mark.parametrize(
    ("typed", "expected"),
    [("ô", "ô"), ("Kô", "କô"), ("Kcô", "କତ୍ମ"), ("cô", "ତ୍ମ"), ("_ô", "ତ୍ପ"), ("[ô", "ଥି"), ("]ô", "ଧି"), ("Lô", "ଖି")],
)
def test_the_o_key_gives_what_the_odiawikimedia_converter_gives(typed: str, expected: str) -> None:
    rows = {row["typed"]: row["reference"] for row in json.loads(REFERENCE.read_text(encoding="utf-8"))["rows"]}
    assert akruti(typed) == expected
    assert rows.get(typed, expected) == expected


def test_the_catalog_text_has_the_o_key_only_in_the_sample_word() -> None:
    assert akruti("RûYò[ôfû") == "ଜାଣିଥିଲା"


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
    assert len(examples) == 11
    for typed, expected in examples:
        assert akruti(typed) == expected, typed


KEYS_WITH_TWO_READINGS = (
    ("`}`", "କ୍ର", "ତ୍କ"),
    ("`Ô`", "୍ଚ", "୍ଜ"),
    ("`Õ`", "୍ଜ", "୍ଝ"),
    ("`á`", "୍ମୃ", "ମ୍ତ"),
    ("`œ`", "ତ୍ସ୍ନ", "ସ୍ତ୍ନ"),
    ("`¼`", "ଶ୍ଛ", "ଶ୍ଥ"),
    ("`t`", "ଗ୍ଧ", "ଗ୍ଚ"),
    ("`*`", "ଞ୍ଚ", "the ASCII character `*`"),
    ("`<`", "ଣ୍ଟ", "an ASCII character (the map names byte 0x3C `left_square_bracket`)"),
    ("`ö`", "` ।` (a space, then ।)", "।, with no space"),
    ("`€` (byte 0x80)", "unchanged", "ଚ୍ଛ"),
    ("`„` (byte 0x84)", "unchanged", "କ୍ଷ୍ଙ"),
    ("`†` (byte 0x86)", "unchanged", "୍ହ"),
    ("`‡` (byte 0x87)", "unchanged", "ଡ୍ଡ"),
    ("`ˆ` (byte 0x88)", "unchanged", "୍କ"),
    ("byte 0x90", "unchanged", "୍ଞ"),
    ("`˜` (byte 0x98)", "unchanged", "୍ତ"),
    ("`·` (byte 0xB7)", "unchanged", "ଟ୍ଭ"),
    ("`ÿ` (byte 0xFF)", "unchanged", "଼"),
)
TYPED = {
    "`}`": "}",
    "`Ô`": "Ô",
    "`Õ`": "Õ",
    "`á`": "á",
    "`œ`": "œ",
    "`¼`": "¼",
    "`t`": "t",
    "`*`": "*",
    "`<`": "<",
    "`ö`": "ö",
    "`€` (byte 0x80)": "\u20ac",
    "`„` (byte 0x84)": "\u201e",
    "`†` (byte 0x86)": "\u2020",
    "`‡` (byte 0x87)": "\u2021",
    "`ˆ` (byte 0x88)": "\u02c6",
    "byte 0x90": "\x90",
    "`˜` (byte 0x98)": "\u02dc",
    "`·` (byte 0xB7)": "\u00b7",
    "`ÿ` (byte 0xFF)": "\u00ff",
}


TWO_READINGS_INTRO = (
    "Keys with two readings in AkrutiOriSarala. The first reading is what `to_unicode` gives. It follows the OdiaWikimedia "
    "converter. The second reading is from the SIL TECkit map of AkrutiOriSarala-99 (`Ori2Uni_AkrutiOriSarala99.map`). "
    'No glyph-level evidence settles these keys, so the table keeps the first reading. A key marked "unchanged" is not '
    "in the table, so `to_unicode` leaves it as typed."
)


def test_the_docs_list_every_key_with_two_readings_in_a_table() -> None:
    page = (ROOT / "docs/index.md").read_text(encoding="utf-8")
    header = "| Key | `to_unicode` gives | SIL map gives |\n| --- | --- | --- |\n"
    rows = "".join(f"| {key} | {ours} | {sil} |\n" for key, ours, sil in KEYS_WITH_TWO_READINGS)
    assert TWO_READINGS_INTRO + "\n\n" + header + rows in page


@pytest.mark.parametrize(("key", "ours", "sil"), KEYS_WITH_TWO_READINGS)
def test_to_unicode_gives_the_first_reading_for_each_key_in_the_table(key: str, ours: str, sil: str) -> None:
    typed = TYPED[key]
    expected = typed if ours == "unchanged" else ours.strip("`")
    if key == "`ö`":
        expected = " ।"
    assert akruti(typed) == expected
    assert sil != expected


def test_the_keys_in_the_table_are_the_ones_the_review_names() -> None:
    assert [key for key, _, _ in KEYS_WITH_TWO_READINGS] == list(TYPED)
    assert len(KEYS_WITH_TWO_READINGS) == 19


FONT_NAMES = {
    "docs/llms.txt": (
        "converting ORTTSarala and AkrutiOriSarala legacy 8-bit font text to Unicode",
        '`font="AkrutiOriSarala"` converts AkrutiOriSarala keystrokes the same way.',
    ),
    "AGENTS.md": ("converting ORTTSarala and AkrutiOriSarala legacy 8-bit font text to Unicode",),
}


@pytest.mark.parametrize(("page", "sentence"), [(page, one) for page, sentences in FONT_NAMES.items() for one in sentences])
def test_the_agent_pages_name_the_akruti_font(page: str, sentence: str) -> None:
    assert sentence in _page(page)


def test_the_catalog_link_is_in_each_rules_page() -> None:
    for page in RULE_PAGES:
        assert CATALOG in _page(page)
