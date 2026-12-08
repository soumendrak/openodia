import math
import re
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from openodia import subword

from .subword_support import (
    ODIA_BLOCK,
    ZERO_WIDTH_JOINERS,
    ascii_texts,
    cut_inside_an_akshara,
    has_an_allowed_cut,
    random_texts,
    splits_an_akshara,
)

pytest.importorskip("tokenizers")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def test_chunks_of_ascii_text(byte_model: Path) -> None:
    assert subword.chunk("abcdef", 2) == ["ab", "cd", "ef"]
    assert subword.chunk("abcdef", 4) == ["abcd", "ef"]
    assert subword.chunk("abcdef", 5) == ["abcde", "f"]
    assert subword.chunk("abcdef", 6) == ["abcdef"]
    assert subword.chunk("abcdef", 100) == ["abcdef"]
    assert subword.chunk("abcdef", 1) == list("abcdef")


def test_empty_text_has_no_chunk(byte_model: Path) -> None:
    assert subword.chunk("", 3) == []


def test_overlap_repeats_tokens_in_the_next_chunk(byte_model: Path) -> None:
    assert subword.chunk("abcdef", 2, overlap=1) == ["ab", "bc", "cd", "de", "ef"]
    assert subword.chunk("abcdef", 4, overlap=2) == ["abcd", "cdef"]
    assert subword.chunk("abcdefg", 4, overlap=2) == ["abcd", "cdef", "efg"]
    assert subword.chunk("abcdef", 3, overlap=2) == ["abc", "bcd", "cde", "def"]
    assert subword.chunk("abcdef", 3, overlap=0) == subword.chunk("abcdef", 3)


def test_a_chunk_never_cuts_a_character(byte_model: Path) -> None:
    assert subword.chunk("ଓଡ", 2) == ["ଓ", "ଡ"]
    assert subword.chunk("ଓଡ", 3) == ["ଓ", "ଡ"]
    assert subword.chunk("ଓଡ", 5) == ["ଓ", "ଡ"]
    assert subword.chunk("ଓଡ", 6) == ["ଓଡ"]
    assert subword.chunk("aଓb", 3) == ["a", "ଓ", "b"]
    assert subword.chunk("aଓb", 4) == ["aଓ", "b"]


def test_overlap_keeps_a_whole_character(byte_model: Path) -> None:
    assert subword.chunk("ଓଡ", 4, overlap=3) == ["ଓ", "ଡ"]
    assert subword.chunk("aଓbc", 4, overlap=3) == ["aଓ", "ଓb", "bc"]


def test_chunks_cut_the_nfc_form(byte_model: Path) -> None:
    assert subword.chunk("e\u0301a", 2) == ["\u00e9", "a"]
    assert subword.chunk("\u0b5c", 6) == ["\u0b21\u0b3c"]
    assert subword.chunk("\u0b5c", 3) == ["\u0b21\u0b3c"]


def test_a_chunk_never_starts_with_a_sign_or_a_joiner(byte_model: Path) -> None:
    assert subword.chunk("ରାମ ଗଲା।ସୀତା ଆସିଲା।", 1) == ["ରା", "ମ", " ", "ଗ", "ଲା", "।", "ସୀ", "ତା", " ", "ଆ", "ସି", "ଲା", "।"]
    assert subword.chunk("କିି", 1) == ["କିି"]
    assert subword.chunk("କ\u200dା", 1) == ["କ\u200dା"]
    assert subword.chunk("କ\u200cା", 1) == ["କ\u200cା"]


def test_a_chunk_never_cuts_a_conjunct(byte_model: Path) -> None:
    assert subword.chunk("କ୍ଷମା", 1) == ["କ୍ଷ", "ମା"]
    assert subword.chunk("କ୍\u200dଷ", 1) == ["କ୍\u200dଷ"]
    assert subword.chunk("କ୍\u200cଷ", 1) == ["କ୍\u200c", "ଷ"]
    assert subword.chunk("ବିଦ୍ୟୁତ୍ ଆଲୁଅ", 3) == ["ବି", "ଦ୍ୟୁ", "ତ୍", " ", "ଆ", "ଲୁ", "ଅ"]


def test_a_virama_blocks_a_cut_only_before_a_letter_of_category_lo(byte_model: Path) -> None:
    assert subword.chunk("କ୍a", 1) == ["କ୍", "a"]
    assert subword.chunk("କ୍1", 1) == ["କ୍", "1"]
    assert subword.chunk("କ୍ ", 1) == ["କ୍", " "]
    assert subword.chunk("କ୍ଅ", 1) == ["କ୍ଅ"]
    assert subword.chunk("କ୍ଷ", 1) == ["କ୍ଷ"]


def test_a_virama_of_any_script_blocks_a_cut_before_an_odia_letter(byte_model: Path) -> None:
    viramas = [chr(code) for code in range(0x110000) if unicodedata.combining(chr(code)) == 9]
    assert {"\u094d", "\u09cd", "\u0b4d"} <= set(viramas)
    for virama in viramas:
        text = "ଓ" + virama + "ଅ"
        assert subword.chunk(text, 1) == [nfc(text)], hex(ord(virama))


@pytest.mark.parametrize("character", ["\u200b", "\u2060", "\ufeff", "\u00ad"])
def test_a_format_character_outside_the_joiners_allows_a_cut(byte_model: Path, character: str) -> None:
    assert subword.chunk(f"a{character}b", 1) == ["a", character, "b"]


def test_zwj_blocks_a_cut_on_both_sides_and_zwnj_only_before_it(byte_model: Path) -> None:
    assert subword.chunk("a\u200db", 1) == ["a\u200db"]
    assert subword.chunk("a\u200cb", 1) == ["a\u200c", "b"]


CATEGORY_CHARACTERS = {
    "Lu": "A",
    "Ll": "a",
    "Lt": "\u01c5",
    "Lm": "\u02b0",
    "Lo": "\u0b05",
    "Mn": "\u0300",
    "Mc": "\u0903",
    "Me": "\u0488",
    "Nd": "1",
    "Nl": "\u2160",
    "No": "\u00b2",
    "Pc": "_",
    "Pd": "-",
    "Ps": "(",
    "Pe": ")",
    "Pi": "\u00ab",
    "Pf": "\u00bb",
    "Po": "\u0964",
    "Sm": "+",
    "Sc": "$",
    "Sk": "^",
    "So": "\u00a9",
    "Zs": " ",
    "Zl": "\u2028",
    "Zp": "\u2029",
    "Cc": "\x01",
    "Cf": "\u2060",
    "Co": "\ue000",
    "Cn": "\u0378",
}
MARKS = ("Mn", "Mc", "Me")


@pytest.mark.parametrize(("category", "character"), list(CATEGORY_CHARACTERS.items()))
def test_a_cut_after_a_virama_is_blocked_only_before_lo_or_a_mark(byte_model: Path, category: str, character: str) -> None:
    assert unicodedata.category(character) == category
    text = "\u0b15\u0b4d" + character
    assert nfc(text) == text
    chunks = subword.chunk(text, 1)
    if category == "Lo" or category in MARKS:
        assert chunks == [text]
    else:
        assert chunks == ["\u0b15\u0b4d", character]


def test_the_category_table_names_every_category_except_the_surrogates() -> None:
    assigned = {unicodedata.category(chr(code)) for code in range(0x110000)}
    assert assigned - set(CATEGORY_CHARACTERS) == {"Cs"}


def test_no_pair_of_odia_code_points_is_cut_inside_an_akshara(byte_model: Path) -> None:
    letters = [*ODIA_BLOCK, *ZERO_WIDTH_JOINERS, "a", " "]
    for first in letters:
        for second in letters:
            for size in (1, 3):
                text = first + second
                chunks = subword.chunk(text, size)
                assert "".join(chunks) == nfc(text)
                assert cut_inside_an_akshara(chunks) == [], text


def test_no_random_text_is_cut_inside_an_akshara(any_model: Path) -> None:
    for text in random_texts():
        for size in (1, 2, 3, 5):
            assert cut_inside_an_akshara(subword.chunk(text, size)) == [], text
        for size, overlap in ((2, 1), (4, 2), (9, 3)):
            pieces = subword.chunk(text, size, overlap=overlap)
            assert [piece for piece in pieces[1:] if splits_an_akshara(" ", piece)] == [], text


def test_a_literal_special_token_is_chunked_as_text(byte_model: Path) -> None:
    assert subword.chunk("<|end_of_text|>", 5) == ["<|end", "_of_t", "ext|>"]


def test_chunks_join_to_the_nfc_text_for_every_model(any_model: Path) -> None:
    texts = random_texts()
    assert len(texts) == 300
    for text in texts:
        for size in (1, 2, 3, 5, 9):
            chunks = subword.chunk(text, size)
            assert "".join(chunks) == nfc(text)
            assert all(chunks)


def test_chunks_with_overlap_start_and_end_the_text(any_model: Path) -> None:
    for text in random_texts():
        normalized = nfc(text)
        for size, overlap in ((2, 1), (4, 2), (5, 4), (9, 3)):
            chunks = subword.chunk(text, size, overlap=overlap)
            assert bool(chunks) == bool(normalized)
            if chunks:
                assert normalized.startswith(chunks[0])
                assert normalized.endswith(chunks[-1])
                assert all(piece in normalized for piece in chunks)


def test_a_chunk_has_at_most_max_tokens_unless_it_has_no_allowed_cut(byte_model: Path) -> None:
    for text in random_texts():
        for size in (1, 2, 3, 4, 7):
            for piece in subword.chunk(text, size):
                assert subword.count_tokens(piece) <= size or not has_an_allowed_cut(piece)


def test_ascii_chunk_count_and_overlap_follow_the_window_arithmetic(byte_model: Path) -> None:
    texts = ascii_texts()
    assert len(texts) == 120
    for text in texts:
        for size in (2, 3, 5, 8):
            for overlap in range(size):
                chunks = subword.chunk(text, size, overlap=overlap)
                tokens = len(text)
                expected = 1 if tokens <= size else math.ceil((tokens - size) / (size - overlap)) + 1
                assert len(chunks) == expected
                assert all(len(piece) <= size for piece in chunks)
                assert all(len(piece) == size for piece in chunks[:-1])
                for before, after in zip(chunks, chunks[1:], strict=False):
                    assert before[len(before) - overlap :] == after[:overlap]


@pytest.mark.parametrize(
    ("max_tokens", "overlap", "message"),
    [
        (0, 0, "max_tokens must be at least 1; got 0"),
        (-3, 0, "max_tokens must be at least 1; got -3"),
        (3, 3, "overlap must be from 0 to 2; got 3"),
        (3, 9, "overlap must be from 0 to 2; got 9"),
        (3, -1, "overlap must be from 0 to 2; got -1"),
        (1, 1, "overlap must be from 0 to 0; got 1"),
        (0, 5, "max_tokens must be at least 1; got 0"),
    ],
)
def test_bad_sizes_are_refused_before_the_model_is_read(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, max_tokens: int, overlap: int, message: str
) -> None:
    monkeypatch.setenv(subword.FILE_ENV, str(tmp_path / "missing.json"))
    with pytest.raises(ValueError, match=re.escape(message) + "$"):
        subword.chunk("ab", max_tokens, overlap=overlap)


@pytest.mark.parametrize("bad", [2.0, "3", None, True, False])
def test_sizes_must_be_ints(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, bad: Any) -> None:
    monkeypatch.setenv(subword.FILE_ENV, str(tmp_path / "missing.json"))
    with pytest.raises(TypeError, match=re.escape(f"max_tokens must be an int; got {bad!r}")):
        subword.chunk("ab", bad)
    with pytest.raises(TypeError, match=re.escape(f"overlap must be an int; got {bad!r}")):
        subword.chunk("ab", 3, overlap=bad)


def test_the_size_is_checked_before_the_overlap(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(subword.FILE_ENV, str(tmp_path / "missing.json"))
    bad: Any = "x"
    with pytest.raises(TypeError, match="max_tokens must be an int"):
        subword.chunk("ab", bad, overlap=bad)


def test_overlap_is_keyword_only(byte_model: Path) -> None:
    chunk: Any = subword.chunk
    with pytest.raises(TypeError):
        chunk("abc", 2, 1)


def test_the_boundary_sizes_work(byte_model: Path) -> None:
    assert subword.chunk("ab", 1) == ["a", "b"]
    assert subword.chunk("ab", 2, overlap=1) == ["ab"]
    assert subword.chunk("abc", 2, overlap=1) == ["ab", "bc"]
