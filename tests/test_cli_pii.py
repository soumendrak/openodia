import json
from dataclasses import asdict
from pathlib import Path

import pytest

from openodia import cli, pii

TEXT = "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ଓ a@b.com"
PHONE = {"type": "PHONE", "text": "୯୮୭୬୫୪୩୨୧୦", "start": 7, "end": 17, "confidence": 0.9}
EMAIL = {"type": "EMAIL", "text": "a@b.com", "start": 20, "end": 27, "confidence": 0.95}


def run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> str:
    capsys.readouterr()
    assert cli.main(["pii", *argv]) == 0
    return capsys.readouterr().out


def test_json_lists_entities(capsys: pytest.CaptureFixture[str]) -> None:
    assert json.loads(run([TEXT, "--json"], capsys)) == {"entities": [PHONE, EMAIL]}


def test_json_with_nothing_found(capsys: pytest.CaptureFixture[str]) -> None:
    assert json.loads(run(["ରାମ ସୀତା", "--json"], capsys)) == {"entities": []}


def test_text_output_is_tab_separated(capsys: pytest.CaptureFixture[str]) -> None:
    assert run([TEXT], capsys) == "PHONE\t7\t17\t୯୮୭୬୫୪୩୨୧୦\nEMAIL\t20\t27\ta@b.com\n"


def test_mask_prints_masked_text(capsys: pytest.CaptureFixture[str]) -> None:
    assert run([TEXT, "--mask"], capsys) == "ମୋ ଫୋନ <PHONE> ଓ <EMAIL>\n"


def test_mask_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert json.loads(run([TEXT, "--mask", "--json"], capsys)) == {"text": "ମୋ ଫୋନ <PHONE> ଓ <EMAIL>"}


def test_type_option_repeats(capsys: pytest.CaptureFixture[str]) -> None:
    only_email = json.loads(run([TEXT, "--type", "EMAIL", "--json"], capsys))
    assert only_email == {"entities": [EMAIL]}
    both = json.loads(run([TEXT, "--type", "EMAIL", "--type", "PHONE", "--json"], capsys))
    assert both == {"entities": [PHONE, EMAIL]}


def test_min_confidence(capsys: pytest.CaptureFixture[str]) -> None:
    assert json.loads(run([TEXT, "--min-confidence", "0.92", "--json"], capsys)) == {"entities": [EMAIL]}


def test_unknown_type_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as exc:
        cli.main(["pii", TEXT, "--type", "NAME"])
    assert exc.value.code == 2


def test_reads_stdin(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("a@b.com"))
    assert run(["-", "--mask"], capsys) == "<EMAIL>\n"


def test_file_offsets_index_the_text_after_the_bom_is_dropped_and_crlf_becomes_lf(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "in.txt"
    path.write_bytes("\ufeffଲାଇନ\r\na@b.com\r\n".encode())
    [entity] = json.loads(run([str(path), "--file", "--json"], capsys))["entities"]
    assert (entity["start"], entity["end"]) == (5, 12)
    assert "ଲାଇନ\na@b.com\n"[entity["start"] : entity["end"]] == "a@b.com"


def test_stdin_offsets_keep_the_carriage_return_that_file_input_drops(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import io

    monkeypatch.setattr("sys.stdin", io.StringIO("\ufeffx\r\na@b.com\r\n"))
    [entity] = json.loads(run(["-", "--json"], capsys))["entities"]
    assert (entity["start"], entity["end"]) == (3, 10)
    assert "x\r\na@b.com\r\n"[entity["start"] : entity["end"]] == "a@b.com"


MONEY_ROW = "MONEY\t0\t6\tRs 500\n"


def test_default_output_does_not_look_for_money(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["Rs 500"], capsys) == ""
    assert json.loads(run(["Rs 500", "--json"], capsys)) == {"entities": []}
    assert run(["Rs 500", "--mask"], capsys) == "Rs 500\n"
    assert run(["ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି", "--mask"], capsys) == "ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି\n"


def test_default_masking_of_a_phone_number_after_rs_is_unchanged(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["Rs 9876543210", "--mask"], capsys) == "Rs <PHONE>\n"
    assert run(["Rs 9876543210"], capsys) == "PHONE\t3\t13\t9876543210\n"


def test_type_money_finds_the_amount(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["Rs 500", "--type", "MONEY"], capsys) == MONEY_ROW
    assert run(["Rs 9876543210", "--type", "MONEY", "--mask"], capsys) == "<MONEY>\n"
    assert run(["Rs 500 ଓ 9876543210", "--type", "MONEY", "--type", "PHONE", "--mask"], capsys) == "<MONEY> ଓ <PHONE>\n"


def test_default_output_is_every_type_but_money(capsys: pytest.CaptureFixture[str]) -> None:
    text = "Rs 500 ଓ 9876543210 ଓ a@b.com ଓ 15-01-2024 ଟଙ୍କା"
    others = [name for name in pii.PII_TYPES if name != "MONEY"]
    expected = [asdict(entity) for entity in pii.detect(text, types=others)]
    assert json.loads(run([text, "--json"], capsys)) == {"entities": expected}
    assert {entity["type"] for entity in expected} == {"PHONE", "EMAIL", "DATE"}


def test_default_output_looks_for_every_type_but_money(capsys: pytest.CaptureFixture[str]) -> None:
    text = "9876543210 a@b.com www.x.in 234567890124 ABCPE1234F PIN 751001 15-01-2024 Rs 500"
    found = json.loads(run([text, "--json"], capsys))["entities"]
    assert [entity["type"] for entity in found] == ["PHONE", "EMAIL", "URL", "AADHAAR", "PAN", "PINCODE", "DATE"]


def test_mask_applies_min_confidence_with_and_without_money(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["234567890125", "--mask"], capsys) == "<AADHAAR>\n"
    assert run(["234567890125", "--mask", "--min-confidence", "0.9"], capsys) == "234567890125\n"
    assert run(["Rs 500", "--type", "MONEY", "--mask", "--min-confidence", "0.95"], capsys) == "Rs 500\n"
    assert run(["Rs 500", "--type", "MONEY", "--min-confidence", "0.95"], capsys) == ""


def test_the_pii_help_says_that_money_needs_type_money(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert "money with --type MONEY" in " ".join(capsys.readouterr().out.split())
