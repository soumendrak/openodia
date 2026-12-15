import doctest
import hashlib
import unicodedata
from pathlib import Path

import pytest

from openodia import subword

from .subword_support import SPECIAL, cut_inside_an_akshara, gold_lines

pytest.importorskip("tokenizers")

pytestmark = pytest.mark.network

SENTENCE = "ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।"
SENTENCE_PIECES = ["ମୁଁ", " ଓ", "ଡ଼ି", "ଆ", " ଭ", "ା", "ଷ", "ା", "କୁ", " ଭ", "ଲ", " ପ", "ା", "ଏ", "।"]


def test_the_kept_file_has_the_pinned_hash(real_model: Path) -> None:
    assert hashlib.sha256(real_model.read_bytes()).hexdigest() == subword._SHA256
    assert real_model.stat().st_size == 8033541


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


def test_the_vocabulary_has_131072_ids(real_model: Path) -> None:
    assert subword.decode([131071]) == "<|reserved_249|>"
    with pytest.raises(ValueError, match="token ids must be from 0 to 131071; got 131072"):
        subword.decode([131072])


def test_chunks_of_the_sentence(real_model: Path) -> None:
    assert subword.chunk(SENTENCE, 8) == ["ମୁଁ ଓଡ଼ିଆ ଭାଷା", "କୁ ଭଲ ପାଏ।"]
    assert subword.chunk(SENTENCE, 8, overlap=2) == ["ମୁଁ ଓଡ଼ିଆ ଭାଷା", "ଷାକୁ ଭଲ ପାଏ", "ଏ।"]
    assert subword.chunk(SENTENCE, 15) == [SENTENCE]
    assert subword.chunk(SENTENCE, 1) == ["ମୁଁ", " ଓ", "ଡ଼ି", "ଆ", " ଭା", "ଷା", "କୁ", " ଭ", "ଲ", " ପା", "ଏ", "।"]


def test_a_vowel_sign_stays_with_its_consonant(real_model: Path) -> None:
    assert subword.chunk("ରାମ ଗଲା।ସୀତା ଆସିଲା।", 8) == ["ରାମ ଗଲା।ସୀତା ଆ", "ସିଲା।"]


def test_no_gold_line_is_cut_inside_an_akshara(real_model: Path) -> None:
    lines = gold_lines()
    assert len(lines) == 72
    for line in lines:
        for size in range(1, 9):
            chunks = subword.chunk(line, size)
            assert "".join(chunks) == line
            assert cut_inside_an_akshara(chunks) == [], (line, size)


def test_chunks_of_every_gold_line_join_back(real_model: Path) -> None:
    for line in gold_lines():
        for size in (1, 2, 5, 16):
            chunks = subword.chunk(line, size)
            assert "".join(chunks) == line


def test_chunk_size_counts_tokens_of_the_whole_text(real_model: Path) -> None:
    assert [len(subword.chunk(SENTENCE, size)) for size in (1, 2, 3, 7)] == [12, 8, 6, 3]


def test_a_rare_character_stays_whole_in_a_chunk(real_model: Path) -> None:
    text = "ଓ 🫠 𠀀"
    assert subword.count_tokens("🫠") > 1
    assert subword.chunk(text, 1) == ["ଓ", " 🫠", " ", "𠀀"]
    assert subword.chunk(text, 2) == ["ଓ", " 🫠", " ", "𠀀"]


def test_module_examples_run(real_model: Path) -> None:
    result = doctest.testmod(subword)
    assert result == doctest.TestResults(failed=0, attempted=5)


def test_a_letter_split_between_two_tokens(real_model: Path) -> None:
    text = "ବାଃ! ବହୁତ"
    assert subword.tokenize(text) == ["ବା", "ଃ", "!", " \ufffd", "\ufffd\ufffd", "ହ", "ୁ", "ତ"]
    assert subword.count_tokens(text) == 8
    assert subword.chunk(text, 1) == ["ବାଃ", "!", " ବ", "ହୁ", "ତ"]
    assert subword.decode(subword.encode(text)) == text
