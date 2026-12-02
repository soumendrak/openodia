import json
import random
import re
import time
import unicodedata
from pathlib import Path

import pytest

from openodia import cli, pii
from openodia.pii import _detect


def amounts(text: str) -> list[str]:
    return [entity.text for entity in pii.detect(text) if entity.type == "MONEY"]


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("ଦାମ ₹500 ।", ["₹500"]),
        ("ଦାମ ₹ 500 ।", ["₹ 500"]),
        ("ଦାମ ₹\u00a0500 ।", ["₹\u00a0500"]),
        ("₹1,50,000.50 paid", ["₹1,50,000.50"]),
        ("Rs 500.", ["Rs 500"]),
        ("Rs. 500, Rs.20 and Rs7", ["Rs. 500", "Rs.20", "Rs7"]),
        ("Rs 2.5 lakh", ["Rs 2.5"]),
        ("୫୦୦ ଟଙ୍କା ଦିଅ", ["୫୦୦ ଟଙ୍କା"]),
        ("୧,୨୦୦ଟଙ୍କାରେ", ["୧,୨୦୦ଟଙ୍କା"]),
        ("2.50\u00a0ଟଙ୍କା", ["2.50\u00a0ଟଙ୍କା"]),
        ("₹500 ଟଙ୍କା", ["₹500"]),
    ],
)
def test_an_amount_after_a_rupee_sign_or_before_taka_is_money(text: str, found: list[str]) -> None:
    assert amounts(text) == found


@pytest.mark.parametrize(
    "text",
    [
        "500",
        "xRs 500",
        "rs 500",
        "Rs  500",
        "₹  500",
        "500  ଟଙ୍କା",
        "Rs\t500",
        "₹,500",
        "ଟଙ୍କା 500",
        "Rs one hundred",
    ],
)
def test_text_without_a_marker_next_to_the_amount_is_not_money(text: str) -> None:
    assert amounts(text) == []


@pytest.mark.parametrize(
    "text", ["1" * 50_000, "1," * 25_000, "11," * 17_000, "1." * 25_000], ids=["digits", "commas", "pairs", "dots"]
)
def test_a_long_number_without_a_marker_is_scanned_in_linear_time(text: str) -> None:
    started = time.perf_counter()
    assert amounts(text) == []
    assert time.perf_counter() - started < 2


def test_money_has_its_own_confidence_and_tag() -> None:
    assert pii.detect("₹500") == [pii.PIIEntity("MONEY", "₹500", 0, 4, 0.9)]
    assert pii.mask("ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି") == "ମୁଁ <MONEY> ଦେଲି"
    assert pii.mask("ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି", min_confidence=0.95) == "ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି"


def test_a_phone_number_after_a_rupee_sign_is_a_phone_and_not_money() -> None:
    assert pii.detect("Rs 9876543210") == [pii.PIIEntity("PHONE", "9876543210", 3, 13, 0.9)]
    assert pii.mask("Rs 9876543210") == "Rs <PHONE>"


def test_types_can_leave_money_out() -> None:
    assert pii.detect("₹500", types=["PHONE"]) == []
    assert pii.mask("₹500 ଓ 9876543210", types=["MONEY"]) == "<MONEY> ଓ 9876543210"


def test_money_ties_after_pincode_and_before_date() -> None:
    assert list(_detect._RANK) == ["EMAIL", "URL", "AADHAAR", "PAN", "PHONE", "PINCODE", "MONEY", "DATE"]


def test_the_cli_accepts_money_as_a_type(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["pii", "--type", "MONEY", "--json", "Rs 500 ଓ 9876543210"]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "entities": [{"type": "MONEY", "text": "Rs 500", "start": 0, "end": 6, "confidence": 0.9}]
    }


ROOT = Path(__file__).resolve().parents[1]


def flat(page: str) -> str:
    return " ".join((ROOT / page).read_text(encoding="utf-8").split())


@pytest.mark.parametrize(
    "text",
    ["ଅRs 500", "éRs 500", "ମୁଁRs 500", "ARs 500", "zRs 500", "ÅRs 500", "aRs. 500", "e\u0301Rs 500"],
)
def test_rs_after_a_letter_of_any_script_is_not_money(text: str) -> None:
    assert amounts(text) == []


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("5Rs500", ["Rs500"]),
        ("_Rs 500", ["Rs 500"]),
        (".Rs 500", ["Rs 500"]),
        ("-Rs 500", ["Rs 500"]),
        ("(Rs 500)", ["Rs 500"]),
    ],
)
def test_rs_after_a_digit_or_a_sign_is_money(text: str, found: list[str]) -> None:
    assert amounts(text) == found


@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("500-600 ଟଙ୍କା", "<MONEY>"),
        ("500\u2013600 ଟଙ୍କା", "<MONEY>"),
        ("500\u2014600 ଟଙ୍କା", "<MONEY>"),
        ("500 - 600 ଟଙ୍କା", "<MONEY>"),
        ("500 -600 ଟଙ୍କା", "<MONEY>"),
        ("500- 600 ଟଙ୍କା", "<MONEY>"),
        ("500\u00a0-\u00a0600 ଟଙ୍କା", "<MONEY>"),
        ("₹500-600", "<MONEY>"),
        ("Rs 500 - 600", "<MONEY>"),
        ("₹5.5.5", "<MONEY>"),
        ("₹1,,2", "<MONEY>"),
        ("5a00 ଟଙ୍କା", "<MONEY>"),
        ("5ab00 ଟଙ୍କା", "<MONEY>"),
        ("5abc00 ଟଙ୍କା", "<MONEY>"),
        ("5ଅ00 ଟଙ୍କା", "<MONEY>"),
        ("5\u0b3e00 ଟଙ୍କା", "<MONEY>"),
        ("₹5\u200d00", "<MONEY>"),
        ("₹5\u200c00", "<MONEY>"),
        ("1.2.3 ଟଙ୍କା", "<MONEY>"),
        ("1..5 ଟଙ୍କା", "<MONEY>"),
        ("2024-01-15 ଟଙ୍କା", "<MONEY>"),
        ("₹500-₹600", "<MONEY>-<MONEY>"),
        ("₹500 - ₹600", "<MONEY> - <MONEY>"),
    ],
)
def test_an_amount_with_joined_digit_runs_is_masked_in_full(text: str, masked: str) -> None:
    assert pii.mask(text) == masked


ODIA_SIGNS = [char for char in map(chr, range(0x0B00, 0x0B80)) if unicodedata.category(char) in {"Mn", "Mc"}]


@pytest.mark.parametrize("sign", [*ODIA_SIGNS, "\u0301"])
def test_a_sign_between_digits_joins_them(sign: str) -> None:
    assert len(ODIA_SIGNS) == 21
    assert pii.mask(f"5{sign}00 ଟଙ୍କା") == "<MONEY>"
    assert pii.mask(f"₹5{sign}00") == "<MONEY>"
    assert amounts(f"ଅ{sign}Rs 500") == []


@pytest.mark.parametrize("text", ["୫୦୦ ଟଙ୍କ", "500 ଟଙ୍", "500 ଟ", "500 ଟଙ୍କ ।"])
def test_the_word_taka_must_be_whole(text: str) -> None:
    assert amounts(text) == []


@pytest.mark.parametrize(
    ("text", "masked"),
    [("5abcd00 ଟଙ୍କା", "5abcd<MONEY>"), ("₹5abcd00", "<MONEY>abcd00"), ("₹1....2", "<MONEY>....2"), ("₹1-,.-2", "<MONEY>-,.-2")],
)
def test_digit_runs_with_more_than_three_characters_between_them_are_two_numbers(text: str, masked: str) -> None:
    assert pii.mask(text) == masked


@pytest.mark.parametrize(
    ("text", "masked"), [("x1 ଟଙ୍କା", "x<MONEY>"), ("ମୁଁ୫୦୦ଟଙ୍କା", "ମୁଁ<MONEY>"), ("a5 ଟଙ୍କା", "a<MONEY>"), ("୫ ଟଙ୍କା", "<MONEY>")]
)
def test_letters_before_a_number_stay_outside_the_amount(text: str, masked: str) -> None:
    assert pii.mask(text) == masked


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("₹1,5", ["₹1,5"]),
        ("₹1.234", ["₹1.234"]),
        ("₹1.2345", ["₹1.2345"]),
        ("₹1,23,456.7890", ["₹1,23,456.7890"]),
        ("₹" + "1" * 20, ["₹" + "1" * 20]),
        ("1" * 20 + " ଟଙ୍କା", ["1" * 20 + " ଟଙ୍କା"]),
        ("₹1234567890", ["₹1234567890"]),
        ("1234567890 ଟଙ୍କା", ["1234567890 ଟଙ୍କା"]),
    ],
)
def test_the_size_and_grouping_of_an_amount_has_no_limit(text: str, found: list[str]) -> None:
    assert amounts(text) == found
    assert [entity.type for entity in pii.detect(text)] == ["MONEY"]


@pytest.mark.parametrize(
    "text",
    [
        "a1" * 25_000,
        "1a" * 25_000,
        "aaaa1" * 15_000,
        "aaa1" * 15_000,
        "aa1" * 15_000,
        "1 -" * 20_000,
        "1- " * 20_000,
        "ଅ1" * 25_000,
        "1-" * 25_000,
        "1 - " * 20_000,
        "1\u2013" * 25_000,
        "1.a" * 20_000,
    ],
    ids=[
        "letter-first",
        "letter-last",
        "four-letters",
        "three-letters",
        "two-letters",
        "space-dash",
        "dash-space",
        "odia-letter",
        "dashes",
        "spaced-dashes",
        "en-dashes",
        "dot-letter",
    ],
)
def test_digits_joined_by_letters_and_dashes_are_scanned_in_linear_time(text: str) -> None:
    started = time.perf_counter()
    assert amounts(text) == []
    assert time.perf_counter() - started < 2


NO_MONEY = [name for name in pii.PII_TYPES if name != "MONEY"]


@pytest.mark.parametrize(
    ("text", "kinds"),
    [
        ("Rs 9876543210", ["PHONE"]),
        ("₹9876543210", ["PHONE"]),
        ("9876543210 ଟଙ୍କା", ["PHONE"]),
        ("234567890124ଟଙ୍କା", ["AADHAAR"]),
        ("PIN 751001 ଟଙ୍କା", ["PINCODE"]),
        ("15-01-2024 ଟଙ୍କା", ["DATE"]),
        ("₹15-01-2024", ["DATE"]),
        ("a@b.in.Rs 9876543210", ["EMAIL", "PHONE"]),
        ("www.x.in/Rs 9876543210", ["URL", "PHONE"]),
        ("www.x.in/ABCPE1234F", ["URL"]),
        ("www.x.in/a@b.in/₹500", ["URL"]),
        ("ABCPE1234F5 ଟଙ୍କା", ["PAN"]),
        ("PAN ABCPE1234F-5 ଟଙ୍କା", ["PAN"]),
        ("ABCPE1234F5ଟଙ୍କା", ["PAN"]),
        ("ABCPE1234F234567890124 ଟଙ୍କା", ["PAN", "AADHAAR"]),
        ("ABCPE1234F9876543210 ଟଙ୍କା", ["PAN", "PHONE"]),
        ("ABCPE1234F751001 ଟଙ୍କା PIN 751001 ଟଙ୍କା", ["PAN", "PINCODE"]),
        ("a@b.inABCPE1234F ଟଙ୍କା", ["EMAIL"]),
        ("9876543210 ₹5@ABCPE1234F.in", ["PHONE", "EMAIL"]),
    ],
)
def test_money_never_changes_the_span_or_type_of_another_match(text: str, kinds: list[str]) -> None:
    found = pii.detect(text)
    assert found == pii.detect(text, types=NO_MONEY)
    assert [entity.type for entity in found] == kinds


@pytest.mark.parametrize(
    ("text", "masked"),
    [("ABCPE1234F5 ଟଙ୍କା", "<PAN><MONEY>"), ("PAN ABCPE1234F-5 ଟଙ୍କା", "PAN <PAN>-<MONEY>"), ("ABCPE1234F5ଟଙ୍କା", "<PAN><MONEY>")],
)
def test_mask_hides_the_amount_that_a_pan_leaves_behind_on_its_second_pass(text: str, masked: str) -> None:
    assert [entity.type for entity in pii.detect(text)] == ["PAN"]
    assert pii.mask(text) == masked


def test_an_amount_found_only_in_the_text_before_normalisation_is_kept() -> None:
    text = "9876543210\u0b47\u0b3eab00 ଟଙ୍କା"
    assert [(entity.type, entity.text) for entity in pii.detect(text)] == [("PHONE", "9876543210"), ("MONEY", "00 ଟଙ୍କା")]
    assert pii.mask(text) == "<PHONE>\u0b47\u0b3eab<MONEY>"


def test_an_amount_that_starts_one_character_before_an_email_does_not_take_its_first_character() -> None:
    found = pii.detect("9876543210 ₹5@ABCPE1234F.in")
    assert [(entity.type, entity.text, entity.start) for entity in found] == [
        ("PHONE", "9876543210", 0),
        ("EMAIL", "5@ABCPE1234F.in", 12),
    ]
    assert pii.mask("9876543210 ₹5@ABCPE1234F.in") == "<PHONE> ₹<EMAIL>"


def test_an_amount_that_touches_another_match_is_kept_next_to_it() -> None:
    assert [(e.type, e.text) for e in pii.detect("9876543210₹500")] == [("PHONE", "9876543210"), ("MONEY", "₹500")]
    assert [(e.type, e.text) for e in pii.detect("500 ଟଙ୍କା9876543210")] == [("MONEY", "500 ଟଙ୍କା"), ("PHONE", "9876543210")]
    assert [(e.type, e.text) for e in pii.detect("ABCPE1234F 5 ଟଙ୍କା")] == [("PAN", "ABCPE1234F"), ("MONEY", "5 ଟଙ୍କା")]


def test_a_match_counts_against_an_amount_only_when_it_is_asked_for_and_reaches_the_confidence() -> None:
    assert pii.detect("Rs 9876543210", types=["MONEY"]) == [pii.PIIEntity("MONEY", "Rs 9876543210", 0, 13, 0.9)]
    assert [entity.type for entity in pii.detect("234567890125 ଟଙ୍କା")] == ["AADHAAR"]
    assert [entity.type for entity in pii.detect("234567890125 ଟଙ୍କା", min_confidence=0.9)] == ["MONEY"]
    assert [entity.type for entity in pii.detect("234567890125 ଟଙ୍କା", types=["MONEY", "PAN"])] == ["MONEY"]


PIECES = [
    "₹",
    "Rs ",
    "Rs.",
    " ଟଙ୍କା",
    "ଟଙ୍କା",
    " ",
    "5",
    "500",
    "୫୦୦",
    "-",
    "\u2013",
    ",",
    ".",
    "a",
    "ଅ",
    "\u200d",
    "1,50,000",
    "9876543210",
    "234567890124",
    "234567890125",
    "ABCPE1234F",
    "PIN ",
    "751001",
    "15-01-2024",
    "a@b.in",
    "www.x.in/",
    "https://x.in/",
    "\u0301",
]


def test_money_never_changes_another_match_in_random_text() -> None:
    chooser = random.Random(311)
    for _ in range(4_000):
        text = "".join(chooser.choice(PIECES) for _ in range(chooser.randint(2, 9)))
        found = pii.detect(text)
        assert [entity for entity in found if entity.type != "MONEY"] == pii.detect(text, types=NO_MONEY), text
        assert all(left.end <= right.start for left, right in zip(found, found[1:])), text


MONEY_PARAGRAPH = (
    "A `MONEY` amount is a number directly after `₹`, `Rs` or `Rs.`, or directly before `ଟଙ୍କା`. One space or no-break "
    "space can come between the amount and the sign or word. A number is digits. Two digit runs join into one number "
    "when up to three letters, `.`, `,`, hyphens, en dashes, em dashes or zero-width joiners sit between them, or when a "
    "dash with a space on one side or both sits between them. So `500-600 ଟଙ୍କା`, `₹5.5.5`, `₹1,,2` and `5a00 ଟଙ୍କା` are "
    "each one `MONEY` match. Digit runs with more than three such characters between them are two numbers: "
    "`5abcd00 ଟଙ୍କା` gives `5abcd<MONEY>`, and `₹5abcd00` gives `<MONEY>abcd00`. `Rs` is case-sensitive and must not "
    "follow a letter of any script or an Odia sign, so `ଅRs 500` and `éRs 500` hold no `MONEY`. A digit, `_` or `.` "
    "before `Rs` is allowed. A `MONEY` match has confidence 0.9. A word such as `lakh` after the digits is not part of "
    "the match. Letters before the number stay outside the match, so `x1 ଟଙ୍କା` gives `x<MONEY>`."
)
GUIDE_EXAMPLES = (
    "`Rs 9876543210`, `234567890124ଟଙ୍କା`, `PIN 751001 ଟଙ୍କା`, `15-01-2024 ଟଙ୍କା`, `a@b.in.Rs 9876543210`, "
    "`www.x.in/Rs 9876543210` and `ABCPE1234F234567890124 ଟଙ୍କା`"
)
MONEY_RULE = (
    "A `MONEY` match that overlaps a match of another type is dropped, so `MONEY` never changes the span or the type of "
    "another match. Only the types in `types` and the matches that reach `min_confidence` count."
)
CLI_RULE = (
    "`openodia pii` does not look for `MONEY` unless you pass `--type MONEY`; repeat `--type` to search for other types too."
)
TIE_ORDER = "`EMAIL`, `URL`, `AADHAAR`, `PAN`, `PHONE`, `PINCODE`, `MONEY`, `DATE`"


def test_the_guide_states_the_amount_rules() -> None:
    assert MONEY_PARAGRAPH in flat("docs/guides/pii.md")
    assert (
        f"{MONEY_RULE} For example, {GUIDE_EXAMPLES} give no `MONEY` span: they give what they gave before `MONEY` existed."
        in flat("docs/guides/pii.md")
    )
    assert f"On the command line, {CLI_RULE}" in flat("docs/guides/pii.md")
    assert "take over" not in flat("docs/guides/pii.md")
    assert "the earlier of `EMAIL`, `URL`, `AADHAAR`, `PAN`, `PHONE`, `PINCODE`, `MONEY`, and `DATE` wins" in flat(
        "docs/guides/pii.md"
    )


def test_the_index_states_the_amount_rules() -> None:
    page = flat("docs/index.md")
    row = (
        "| `MONEY` | A number directly after `₹`, `Rs` or `Rs.` (`₹1,50,000.50`, `Rs. 500`), or directly before `ଟଙ୍କା` "
        "(`୫୦୦ ଟଙ୍କା`, `500-600 ଟଙ୍କା`). Digit runs join into one number across up to three letters, `.`, `,`, dashes or "
        "zero-width joiners. One space or no-break space can come between the number and the sign or word. `Rs` is "
        "case-sensitive and must not follow a letter of any script or an Odia sign | 0.9 |"
    )
    assert row in page
    assert f"A tie goes to the earlier of {TIE_ORDER}. {MONEY_RULE}" in page
    assert f"- {CLI_RULE}" in page
    assert "take over" not in page


def test_the_changelog_states_the_amount_rules_and_confidence() -> None:
    entry = next(line for line in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines() if "as `MONEY` at" in line)
    assert "as `MONEY` at confidence 0.9: a number directly after `₹`, `Rs` or `Rs.`" in entry
    assert "(`୫୦୦ ଟଙ୍କା`, `500-600 ଟଙ୍କା`)" in entry
    assert "Digit runs join into one number across up to three letters, `.`, `,`, dashes or zero-width joiners." in entry
    assert "`Rs` must not follow a letter of any script." in entry
    assert f"{MONEY_RULE} {CLI_RULE}" in entry
    assert "take over" not in entry


def test_the_detect_docstring_states_the_tie_order_and_the_money_rule() -> None:
    doc = " ".join((pii.detect.__doc__ or "").split())
    assert "on a tie the earlier of EMAIL, URL, AADHAAR, PAN, PHONE, PINCODE, MONEY, DATE wins." in doc
    assert (
        "A MONEY match that overlaps a match of another type is dropped, so MONEY never changes the span or the type of "
        "another match. Only the types in ``types`` and the matches that reach ``min_confidence`` count." in doc
    )
    assert "take over" not in doc


MONEY_RELEASE = (
    '`MONEY` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["MONEY"])` raises '
    "`ValueError` and `openodia pii --type MONEY` exits 2."
)
GATED_PAGES = ("AGENTS.md", "CHANGELOG.md", "docs/index.md", "docs/guides/pii.md", "skills/openodia/SKILL.md")


@pytest.mark.parametrize("page", GATED_PAGES)
def test_each_page_that_names_money_says_which_release_has_it(page: str) -> None:
    text = (Path(__file__).resolve().parents[1] / page).read_text(encoding="utf-8")
    assert "MONEY" in text
    assert MONEY_RELEASE in text


AGENTS_RULE = MONEY_PARAGRAPH


def test_agents_md_states_the_amount_rules_that_the_guide_states() -> None:
    assert AGENTS_RULE in flat("AGENTS.md")
    assert f"{MONEY_RULE} {CLI_RULE} `--type` (repeatable) limits the types:" in flat("AGENTS.md")
    assert f"(a tie goes to the earlier of {TIE_ORDER})" in flat("AGENTS.md")
    assert "take over" not in flat("AGENTS.md")
    assert "A `MONEY` amount is digits, with optional" not in flat("AGENTS.md")


def test_a_pan_and_an_amount_that_do_not_overlap_are_two_entities() -> None:
    assert [(e.type, e.text) for e in pii.detect("ABCPE1234F 5 ଟଙ୍କା")] == [("PAN", "ABCPE1234F"), ("MONEY", "5 ଟଙ୍କା")]


@pytest.mark.parametrize("dash", ["\u2013", "\u2014"])
@pytest.mark.parametrize("gap", ["\u0020", "\u00a0"])
@pytest.mark.parametrize(
    "shape",
    ["500{g}{d}{g}600 ଟଙ୍କା", "500{g}{d}600 ଟଙ୍କା", "500{d}{g}600 ଟଙ୍କା", "₹500{g}{d}{g}600", "Rs 500{g}{d}600", "Rs 500{d}{g}600"],
)
def test_a_spaced_en_dash_or_em_dash_joins_two_digit_runs_into_one_amount(shape: str, gap: str, dash: str) -> None:
    text = shape.format(g=gap, d=dash)
    assert pii.mask(text) == "<MONEY>"
    assert amounts(text) == [text]


@pytest.mark.parametrize("page", ["skills/openodia/SKILL.md", "docs/guides/cli.md"])
def test_the_command_pages_say_that_the_cli_needs_type_money(page: str) -> None:
    assert CLI_RULE in flat(page)


def test_each_example_in_the_guide_gives_no_money_span() -> None:
    texts = re.findall(r"`([^`]+)`", GUIDE_EXAMPLES)
    assert len(texts) == 7
    for text in texts:
        assert "MONEY" not in [entity.type for entity in pii.detect(text)]
        assert pii.detect(text) == pii.detect(text, types=NO_MONEY)
