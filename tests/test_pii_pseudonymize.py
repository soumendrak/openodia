import random
import re
import time

import pytest

from openodia import pii

TEXT = "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ଓ a@b.com"
NOT_TEXT = b"9876543210"


def test_each_value_gets_a_numbered_placeholder_that_restore_reverses() -> None:
    masked, store = pii.pseudonymize(TEXT)
    assert masked == "ମୋ ଫୋନ <PHONE_1> ଓ <EMAIL_1>"
    assert store.restore(masked) == TEXT
    assert store.as_dict() == {"<PHONE_1>": "୯୮୭୬୫୪୩୨୧୦", "<EMAIL_1>": "a@b.com"}


def test_a_repeated_value_keeps_its_placeholder_and_a_new_value_gets_the_next_number() -> None:
    text = "9876543210, 9123456789, 9876543210"
    masked, store = pii.pseudonymize(text)
    assert masked == "<PHONE_1>, <PHONE_2>, <PHONE_1>"
    assert store.restore(masked) == text


def test_a_placeholder_already_in_the_text_gets_a_backslash_and_the_numbers_start_at_one() -> None:
    text = "<PHONE_1> <PHONE_3> 9876543210 9123456789 9000000001"
    masked, store = pii.pseudonymize(text)
    assert masked == "<PHONE\\_1> <PHONE\\_3> <PHONE_1> <PHONE_2> <PHONE_3>"
    assert store.restore(masked) == text


def test_many_distinct_values_are_numbered_in_linear_time() -> None:
    text = ", ".join(f"9{number:09d}" for number in range(20_000))
    started = time.perf_counter()
    masked, store = pii.pseudonymize(text)
    assert time.perf_counter() - started < 5
    assert masked.endswith("<PHONE_20000>")
    assert store.restore(masked) == text


def test_a_store_passed_back_in_keeps_its_placeholders() -> None:
    first, store = pii.pseudonymize("9876543210")
    second, same = pii.pseudonymize("9123456789 9876543210", store=store)
    assert same is store
    assert (first, second) == ("<PHONE_1>", "<PHONE_2> <PHONE_1>")
    assert store.restore(first + " " + second) == "9876543210 9123456789 9876543210"


def test_a_store_rebuilt_from_as_dict_restores_and_continues_the_numbers() -> None:
    masked, store = pii.pseudonymize("9876543210 a@b.com")
    rebuilt = pii.KeyStore(store.as_dict())
    assert rebuilt.restore(masked) == "9876543210 a@b.com"
    again, _ = pii.pseudonymize("a@b.com 9123456789 9876543210", store=rebuilt)
    assert again == "<EMAIL_1> <PHONE_2> <PHONE_1>"


def test_as_dict_is_a_copy() -> None:
    _, store = pii.pseudonymize("9876543210")
    store.as_dict().clear()
    assert store.restore("<PHONE_1>") == "9876543210"


def test_restore_leaves_unknown_placeholders_and_other_text() -> None:
    _, store = pii.pseudonymize("9876543210")
    assert store.restore("<PHONE_2> <PHONE_1> <PHONE> <phone_1> <PHONE_01> PHONE_1") == (
        "<PHONE_2> 9876543210 <PHONE> <phone_1> <PHONE_01> PHONE_1"
    )


def test_types_and_min_confidence_limit_what_is_replaced() -> None:
    text = "a@b.com 234567890125 9876543210"
    masked, store = pii.pseudonymize(text, types=["EMAIL", "AADHAAR"], min_confidence=0.9)
    assert masked == "<EMAIL_1> 234567890125 9876543210"
    assert store.as_dict() == {"<EMAIL_1>": "a@b.com"}


def test_glued_values_found_on_a_later_pass_also_restore() -> None:
    text = "ABCPE1234Fhttps://example.org"
    assert pii.mask(text) == "<PAN><URL>"
    masked, store = pii.pseudonymize(text)
    assert masked == "<PAN_1><URL_1>"
    assert store.restore(masked) == text


def test_text_that_is_not_nfc_restores_to_the_same_code_points() -> None:
    text = "ABCPE1234Fe\u0301"
    masked, store = pii.pseudonymize(text)
    assert masked == "<PAN_1>e\u0301"
    assert store.restore(masked) == text


def test_pseudonymizing_the_output_again_keeps_its_placeholders_apart_from_new_ones() -> None:
    masked, store = pii.pseudonymize(TEXT)
    again, same = pii.pseudonymize(masked, store=store)
    assert again == "ମୋ ଫୋନ <PHONE\\_1> ଓ <EMAIL\\_1>"
    assert same is store
    assert store.restore(again) == masked
    assert len(store.as_dict()) == 2


def test_text_must_be_a_string() -> None:
    with pytest.raises(TypeError, match="text must be str, got bytes"):
        pii.pseudonymize(NOT_TEXT)


@pytest.mark.parametrize("key", ["PHONE_1", "<PHONE>", "<PHONE_0>", "<phone_1>", "<PHONE_1> ", "x<PHONE_1>"])
def test_a_store_rejects_a_key_that_is_not_a_placeholder(key: str) -> None:
    with pytest.raises(ValueError, match="is not a placeholder such as '<PHONE_1>'"):
        pii.KeyStore({key: "9876543210"})


def test_a_new_value_takes_the_lowest_free_number() -> None:
    store = pii.KeyStore({"<PHONE_2>": "9123456789"})
    masked, _ = pii.pseudonymize("9000000001 9123456789 9000000002", store=store)
    assert masked == "<PHONE_1> <PHONE_2> <PHONE_3>"


PIECES = (
    "9876543210",
    "୯୧୨୩୪୫୬୭୮୯",
    "a@b.com",
    "https://example.org/x",
    "234567890124",
    "ABCPE1234F",
    "PIN 751001",
    "15 January 2024",
    "<PHONE_1>",
    "<EMAIL_2>",
    "<URL>",
    " ",
    ", ",
    "ଓ",
    "e\u0301",
    "x",
)


def test_random_texts_restore_and_match_mask_without_numbers() -> None:
    rng = random.Random(204)
    for _ in range(2000):
        text = "".join(rng.choice(PIECES) for _ in range(rng.randint(0, 8)))
        masked, store = pii.pseudonymize(text)
        assert store.restore(masked) == text, text
        if not re.search(r"<[A-Z]+_[1-9][0-9]*>", text):
            assert re.sub(r"_[0-9]+>", ">", masked) == pii.mask(text), text


def test_a_store_does_not_change_the_mapping_it_was_built_from() -> None:
    saved = {"<PHONE_1>": "9876543210"}
    store = pii.KeyStore(saved)
    pii.pseudonymize("9123456789", store=store)
    assert saved == {"<PHONE_1>": "9876543210"}
    assert store.as_dict() == {"<PHONE_1>": "9876543210", "<PHONE_2>": "9123456789"}
