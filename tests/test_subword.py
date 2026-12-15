import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from openodia import subword

from .subword_support import SPECIAL, random_texts

pytest.importorskip("tokenizers")

NUKTA_PAIR = "\u0b21\u0b3c"
PRECOMPOSED = "\u0b5c"


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def special_id(model: Path) -> int:
    added = json.loads(model.read_text(encoding="utf-8"))["added_tokens"]
    return next(token["id"] for token in added if token["content"] == SPECIAL)


@pytest.mark.parametrize("text", ["", "ab", "ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।", "x 🫠 y", "tab\there\r\nnext", "ଓ𠀀ଡ"])
def test_encode_then_decode_gives_the_text_back(any_model: Path, text: str) -> None:
    assert subword.decode(subword.encode(text)) == text


def test_random_texts_come_back_in_nfc(any_model: Path) -> None:
    texts = random_texts()
    assert len(texts) == 300
    for text in texts:
        assert subword.decode(subword.encode(text)) == nfc(text)


def test_a_literal_special_token_is_plain_text(byte_model: Path) -> None:
    text = f"ଓ {SPECIAL} ଡ"
    ids = subword.encode(text)
    assert special_id(byte_model) not in ids
    assert len(ids) == len(text.encode("utf-8"))
    assert subword.decode(ids) == text
    assert SPECIAL in "".join(subword.tokenize(text))


def test_decode_keeps_a_special_token_id(byte_model: Path) -> None:
    assert subword.decode([special_id(byte_model)]) == SPECIAL


def test_both_nukta_forms_give_the_same_ids(byte_model: Path) -> None:
    assert subword.encode(PRECOMPOSED) == subword.encode(NUKTA_PAIR)
    assert len(subword.encode(NUKTA_PAIR)) == 6
    assert subword.decode(subword.encode(PRECOMPOSED)) == NUKTA_PAIR


def test_nfd_text_gives_the_ids_of_its_nfc_form(byte_model: Path) -> None:
    assert subword.encode("e\u0301") == subword.encode("\u00e9")
    assert subword.decode(subword.encode("e\u0301")) == "\u00e9"


def test_tokenize_normalizes_to_nfc(byte_model: Path) -> None:
    assert subword.tokenize("e\u0301") == ["\ufffd", "\ufffd"]
    assert subword.tokenize("\u00e9") == ["\ufffd", "\ufffd"]


def test_count_tokens_normalizes_to_nfc(byte_model: Path) -> None:
    assert subword.count_tokens("e\u0301") == 2
    assert subword.count_tokens(PRECOMPOSED) == 6


def test_tokenize_gives_one_piece_for_each_token(any_model: Path) -> None:
    for text in ["ab cd", "ମୁଁ ଓଡ଼ିଆ", "x 🫠"]:
        assert len(subword.tokenize(text)) == len(subword.encode(text)) == subword.count_tokens(text)


def test_tokenize_pieces_of_ascii_text(byte_model: Path) -> None:
    assert subword.tokenize("a b") == ["a", " ", "b"]
    assert subword.tokenize("") == []


def test_tokenize_shows_part_of_a_character_as_a_replacement_mark(byte_model: Path) -> None:
    assert subword.tokenize("ଓ") == ["\ufffd", "\ufffd", "\ufffd"]


def test_decode_takes_any_sequence_of_ids(byte_model: Path) -> None:
    ids = subword.encode("ab")
    assert subword.decode(tuple(ids)) == "ab"
    assert subword.decode(iter(ids)) == "ab"
    assert subword.decode([]) == ""


def test_decode_refuses_an_id_outside_the_vocabulary(byte_model: Path) -> None:
    size = 257
    assert subword.decode([size - 1]) == SPECIAL
    for bad in (size, -1, 10**9):
        with pytest.raises(ValueError, match=re.escape(f"token ids must be from 0 to {size - 1}; got {bad}")):
            subword.decode([0, bad])


def test_decode_refuses_an_id_that_is_not_an_int(byte_model: Path) -> None:
    bad: Any = ["a"]
    with pytest.raises(TypeError):
        subword.decode(bad)


@pytest.mark.parametrize("call", [subword.encode, subword.tokenize, subword.count_tokens, lambda t: subword.chunk(t, 2)])
def test_text_must_be_a_str(byte_model: Path, call: Any) -> None:
    for bad in (5, None, b"ab"):
        with pytest.raises(TypeError):
            call(bad)
    with pytest.raises(TypeError):
        call("\ud800")


def test_count_tokens_of_a_str_and_of_a_list(byte_model: Path) -> None:
    assert subword.count_tokens("") == 0
    assert subword.count_tokens([]) == 0
    assert subword.count_tokens("ab") == 2
    assert subword.count_tokens(["ab", "ଓ", ""]) == 5


def test_count_tokens_of_a_list_counts_each_item_alone(byte_model: Path) -> None:
    assert subword.count_tokens(["e", "\u0301"]) == 3
    assert subword.count_tokens("e\u0301") == 2


def test_tokens_per_word(byte_model: Path) -> None:
    assert subword.count_tokens("ab cd", per_word=True) == 2.5
    assert subword.count_tokens("ab, cd", per_word=True) == 3.0
    assert subword.count_tokens("ab,cd", per_word=True) == 5.0
    assert subword.count_tokens("!?", per_word=True) == 2.0
    assert subword.count_tokens("ab\u00a0cd", per_word=True) == 3.0
    assert subword.count_tokens(["ab cd", "ef"], per_word=True) == pytest.approx(7 / 3)
    assert subword.count_tokens("ଓ ଡ", per_word=True) == pytest.approx(7 / 2)


def test_tokens_per_word_is_zero_when_there_is_no_word(byte_model: Path) -> None:
    for text in ("", "   ", "\n\t\u00a0", []):
        assert subword.count_tokens(text, per_word=True) == 0.0


def test_per_word_false_gives_an_int(byte_model: Path) -> None:
    assert type(subword.count_tokens("ab cd")) is int
    assert type(subword.count_tokens("ab cd", per_word=True)) is float
    assert type(subword.count_tokens("", per_word=True)) is float


def test_per_word_is_keyword_only(byte_model: Path) -> None:
    count: Any = subword.count_tokens
    with pytest.raises(TypeError):
        count("ab", True)


def test_a_post_processor_never_adds_special_tokens(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from .subword_support import byte_model_json, install_model

    model = install_model(monkeypatch, tmp_path, byte_model_json(merges=False, wrapped=True))
    assert json.loads(model.read_text(encoding="utf-8"))["post_processor"]["type"] == "TemplateProcessing"
    assert len(subword.encode("ab")) == 2
    assert special_id(model) not in subword.encode("ab")
    assert subword.tokenize("ab") == ["a", "b"]
    assert subword.count_tokens("ab") == 2
    assert subword.chunk("ab", 1) == ["a", "b"]


def test_nfc_leaves_compatibility_characters_alone(byte_model: Path) -> None:
    text = "\ufb01 \u00b2 \u2460"
    assert subword.decode(subword.encode(text)) == text


def test_the_public_names() -> None:
    assert subword.__all__ == ["FILE_ENV", "chunk", "count_tokens", "decode", "encode", "tokenize"]
    for name in subword.__all__:
        assert hasattr(subword, name)
