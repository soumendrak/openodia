import unicodedata
from pathlib import Path

import pytest

from openodia import subword

from .subword_support import SPECIAL, gold_lines

pytest.importorskip("tokenizers")

pytestmark = pytest.mark.network

SENTENCE = "ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।"
SENTENCE_PIECES = ["ମୁଁ", " ଓ", "ଡ଼ି", "ଆ", " ଭ", "ା", "ଷ", "ା", "କୁ", " ଭ", "ଲ", " ପ", "ା", "ଏ", "।"]


def test_the_sentence_has_fifteen_tokens(real_model: Path) -> None:
    assert subword.count_tokens(SENTENCE) == 15
    assert len(subword.encode(SENTENCE)) == 15
    assert subword.tokenize(SENTENCE) == SENTENCE_PIECES
    assert "".join(subword.tokenize(SENTENCE)) == SENTENCE


def test_the_gold_lines_round_trip(real_model: Path) -> None:
    lines = gold_lines()
    assert len(lines) == 72
    assert all(unicodedata.is_normalized("NFC", line) for line in lines)
    for line in lines:
        assert subword.decode(subword.encode(line)) == line


def test_the_gold_lines_token_counts(real_model: Path) -> None:
    lines = gold_lines()
    assert sum(len(line.split()) for line in lines) == 246
    assert subword.count_tokens(lines) == 680
    assert sum(subword.count_tokens(line) for line in lines) == 680
    assert round(subword.count_tokens(lines, per_word=True), 2) == 2.76
    assert subword.count_tokens(lines, per_word=True) == 680 / 246


def test_both_nukta_forms_give_the_same_tokens(real_model: Path) -> None:
    from tokenizers import Tokenizer

    pair = "ଓ\u0b21\u0b3cିଆ"
    precomposed = "ଓ\u0b5cିଆ"
    assert pair != precomposed
    assert subword.encode(pair) == subword.encode(precomposed)
    assert subword.count_tokens(pair) == subword.count_tokens(precomposed) == 1
    assert subword.decode(subword.encode(precomposed)) == pair
    raw = Tokenizer.from_file(str(real_model))
    assert len(raw.encode(pair, add_special_tokens=False).ids) == 1
    assert len(raw.encode(precomposed, add_special_tokens=False).ids) == 3


@pytest.mark.parametrize("special", [SPECIAL, "<|begin_of_text|>", "<|pad|>"])
def test_a_literal_special_token_survives_a_round_trip(real_model: Path, special: str) -> None:
    text = f"ମୁଁ {special} ଓଡ଼ିଆ"
    ids = subword.encode(text)
    assert subword.decode(ids) == text
    assert "".join(subword.tokenize(text)) == text
    assert subword.count_tokens(text) == len(ids) > subword.count_tokens("ମୁଁ  ଓଡ଼ିଆ") + 1


def test_the_special_token_id_decodes_to_its_text(real_model: Path) -> None:
    assert subword.decode([36]) == SPECIAL
    assert 36 not in subword.encode(SPECIAL)


def test_a_letter_split_between_two_tokens(real_model: Path) -> None:
    text = "ବାଃ! ବହୁତ"
    assert subword.tokenize(text) == ["ବା", "ଃ", "!", " \ufffd", "\ufffd\ufffd", "ହ", "ୁ", "ତ"]
    assert subword.count_tokens(text) == 8
    assert subword.chunk(text, 1) == ["ବାଃ", "!", " ବ", "ହୁ", "ତ"]
    assert subword.decode(subword.encode(text)) == text
