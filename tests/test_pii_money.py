import json
import time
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


@pytest.mark.parametrize(("text", "found"), [("1..5 ଟଙ୍କା", ["5 ଟଙ୍କା"]), ("1.2.3 ଟଙ୍କା", [])])
def test_an_amount_before_taka_starts_where_its_number_starts(text: str, found: list[str]) -> None:
    assert amounts(text) == found


def test_the_guide_states_where_an_amount_before_taka_starts() -> None:
    guide = (Path(__file__).resolve().parents[1] / "docs/guides/pii.md").read_text(encoding="utf-8")
    assert "The amount before `ଟଙ୍କା` starts where its number starts, so `1.2.3 ଟଙ୍କା` holds no `MONEY`." in guide


def test_money_has_its_own_confidence_and_tag() -> None:
    assert pii.detect("₹500") == [pii.PIIEntity("MONEY", "₹500", 0, 4, 0.9)]
    assert pii.mask("ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି") == "ମୁଁ <MONEY> ଦେଲି"
    assert pii.mask("ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି", min_confidence=0.95) == "ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି"


def test_a_phone_number_after_a_rupee_sign_is_one_money_span() -> None:
    assert pii.detect("Rs 9876543210") == [pii.PIIEntity("MONEY", "Rs 9876543210", 0, 13, 0.9)]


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
