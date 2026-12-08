"""Count, split and chunk text with the BrahmicTokenizer-131K subword vocabulary.

This module needs a release newer than 0.2.0: ``import openodia.subword`` fails on 0.2.0.
It needs the ``tokenizers`` package: ``pip install "openodia[subword]"``.

The vocabulary is a byte-level BPE tokenizer with 131,072 tokens. Its authors released
it under the Apache License 2.0. The first call downloads ``tokenizer.json`` (about
8 MB) from Hugging Face at a pinned revision, checks its SHA-256 and keeps it in
``$XDG_CACHE_HOME/openodia/subword``. When ``XDG_CACHE_HOME`` is not set or is not an
absolute path, the folder is ``~/.cache/openodia/subword``. Set ``OPENODIA_SUBWORD_FILE``
to a local copy of the same file to work offline. The module uses the value of
``XDG_CACHE_HOME`` and of ``OPENODIA_SUBWORD_FILE`` as written. It does not strip spaces,
and it does not expand ``~``, ``$HOME`` or ``${HOME}``. A file with another SHA-256 raises
``ValueError``.

Every function first converts its text to NFC, so ଡ଼ written as U+0B5C or as
U+0B21 U+0B3C gives the same tokens, and ``decode(encode(text))`` gives the NFC form
of ``text``. A literal ``<|end_of_text|>`` in the text is plain text, not a special token.

Token counts match only models that use this tokenizer. For GPT or Claude models they
are estimates.

Examples:
    >>> from openodia import subword
    >>> subword.count_tokens("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।")
    15
    >>> subword.tokenize("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।")[:3]
    ['ମୁଁ', ' ଓ', 'ଡ଼ି']
    >>> subword.decode(subword.encode("ଓଡ଼ିଆ"))
    'ଓଡ଼ିଆ'
    >>> subword.chunk("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।", 8)
    ['ମୁଁ ଓଡ଼ିଆ ଭାଷା', 'କୁ ଭଲ ପାଏ।']
"""

from __future__ import annotations

import hashlib
import os
import unicodedata
from bisect import bisect_left, bisect_right
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Literal, overload

if TYPE_CHECKING:
    from tokenizers import Encoding, Tokenizer

FILE_ENV = "OPENODIA_SUBWORD_FILE"
_REVISION = "93df154cbc9dbf038a222c010d9b43906a8a72c3"
_URL = f"https://huggingface.co/theschoolofai/BrahmicTokenizer-131K/resolve/{_REVISION}/tokenizer.json"
_SHA256 = "01d968a7970b029c071b29f060abf6104b66168dedf2ff3b1a0290a545739fff"
_TIMEOUT_SECONDS = 60
_INSTALL = 'pip install "openodia[subword]"'
_ZWJ = "\u200d"
_JOINERS = "\u200c\u200d"
_VIRAMA_CLASS = 9

__all__ = ["FILE_ENV", "chunk", "count_tokens", "decode", "encode", "tokenize"]


def _cache_file() -> Path:
    configured = Path(os.environ.get("XDG_CACHE_HOME", ""))
    root = configured if configured.is_absolute() else Path.home() / ".cache"
    return root / "openodia" / "subword" / _REVISION / "tokenizer.json"


def _verified(data: bytes, source: str) -> bytes:
    actual = hashlib.sha256(data).hexdigest()
    if actual != _SHA256:
        raise ValueError(f"{source} has SHA-256 {actual}; expected {_SHA256}")
    return data


def _download(path: Path) -> None:
    import tempfile
    from http.client import HTTPException
    from urllib.request import urlopen

    try:
        with urlopen(_URL, timeout=_TIMEOUT_SECONDS) as response:
            data = response.read()
    except (OSError, HTTPException) as error:
        raise OSError(f"cannot download {_URL}: {error}. Set {FILE_ENV} to a local copy of tokenizer.json.") from error
    _verified(data, _URL)
    path.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(os.path.realpath(path.parent))
    descriptor, name = tempfile.mkstemp(dir=folder, suffix=".part")
    partial = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
        os.replace(partial, folder / path.name)
    finally:
        partial.unlink(missing_ok=True)


def _model_path() -> Path:
    override = os.environ.get(FILE_ENV)
    if override:
        return Path(override)
    path = _cache_file()
    if not path.exists():
        _download(path)
    return path


@cache
def _load(tokenizer_class: type[Tokenizer], path: Path) -> Tokenizer:
    data = _verified(path.read_bytes(), str(path))
    tokenizer = tokenizer_class.from_str(data.decode("utf-8"))
    tokenizer.encode_special_tokens = True
    return tokenizer


def _tokenizer() -> Tokenizer:
    try:
        from tokenizers import Tokenizer
    except ImportError as error:
        raise ImportError(f"openodia.subword needs the tokenizers package. Install it with: {_INSTALL}") from error
    return _load(Tokenizer, _model_path())


def _encode(text: str) -> tuple[str, Encoding]:
    normalized = unicodedata.normalize("NFC", text)
    return normalized, _tokenizer().encode(normalized, add_special_tokens=False)


def encode(text: str) -> list[int]:
    """Return the token ids of the NFC form of ``text``.

    Raises:
        TypeError: ``text`` is not a str, or holds a lone surrogate.
        ImportError: the ``tokenizers`` package is not installed.
        OSError: the vocabulary file cannot be read or downloaded.
        ValueError: the vocabulary file has the wrong SHA-256.
    """
    return _encode(text)[1].ids


def tokenize(text: str) -> list[str]:
    """Return the text of each token of the NFC form of ``text``, one str per token.

    A token that holds only part of a character shows as ``\\ufffd``. Use ``encode``
    and ``decode`` when you need exact text.

    Raises:
        TypeError: ``text`` is not a str, or holds a lone surrogate.
        ImportError: the ``tokenizers`` package is not installed.
        OSError: the vocabulary file cannot be read or downloaded.
        ValueError: the vocabulary file has the wrong SHA-256.
    """
    return _tokenizer().decode_batch([[token] for token in encode(text)])


def decode(ids: Iterable[int]) -> str:
    """Return the text of the token ids, with the text of any special token id kept.

    Raises:
        TypeError: ``ids`` is not iterable, or an id is not an int.
        ValueError: an id is below 0 or not below the vocabulary size, or the vocabulary
            file has the wrong SHA-256.
        ImportError: the ``tokenizers`` package is not installed.
        OSError: the vocabulary file cannot be read or downloaded.
    """
    tokenizer = _tokenizer()
    size = tokenizer.get_vocab_size()
    values = list(ids)
    for value in values:
        if not 0 <= value < size:
            raise ValueError(f"token ids must be from 0 to {size - 1}; got {value}")
    return tokenizer.decode(values, skip_special_tokens=False)


@overload
def count_tokens(text: str | list[str], *, per_word: Literal[False] = False) -> int: ...
@overload
def count_tokens(text: str | list[str], *, per_word: Literal[True]) -> float: ...
@overload
def count_tokens(text: str | list[str], *, per_word: bool) -> int | float: ...
def count_tokens(text: str | list[str], *, per_word: bool = False) -> int | float:
    """Return how many tokens ``text`` has, or the tokens for each word with ``per_word=True``.

    A list gives the sum of its items, each counted alone. A word is a run of characters
    between whitespace, as ``str.split`` reads it, so ``ପାଏ।`` is one word. With
    ``per_word=True`` the result is the token count divided by the word count, or
    ``0.0`` when there is no word.

    Raises:
        TypeError: an item is not a str, or holds a lone surrogate.
        ImportError: the ``tokenizers`` package is not installed.
        OSError: the vocabulary file cannot be read or downloaded.
        ValueError: the vocabulary file has the wrong SHA-256.
    """
    items = [text] if isinstance(text, str) else list(text)
    tokens = sum(len(encode(item)) for item in items)
    if not per_word:
        return tokens
    words = sum(len(item.split()) for item in items)
    return tokens / words if words else 0.0


def _starts_an_akshara(text: str, index: int) -> bool:
    previous, current = text[index - 1], text[index]
    if unicodedata.category(current).startswith("M") or current in _JOINERS:
        return False
    return previous != _ZWJ and not (
        unicodedata.combining(previous) == _VIRAMA_CLASS and unicodedata.category(current) == "Lo"
    )


def _whole_number(name: str, value: int) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an int; got {value!r}")


def chunk(text: str, max_tokens: int, *, overlap: int = 0) -> list[str]:
    """Split the NFC form of ``text`` into chunks of at most ``max_tokens`` tokens.

    Chunks are cut between tokens of the encoding of the whole text, never inside an
    akshara. No chunk after the first starts with a combining mark, ZWJ or ZWNJ. No cut
    falls after a ZWJ, or between a virama (any character with combining class 9, in any
    script) and a letter of Unicode category Lo. A cut after a virama is allowed before a
    space, a digit or a Latin letter. A chunk can hold more than ``max_tokens`` tokens
    only when no such cut falls within ``max_tokens`` tokens of its start. Neighbouring
    chunks share up to ``overlap`` tokens. With ``overlap=0``, joining the chunks gives
    back the NFC form of ``text``. Token counts come from the encoding of the whole text.
    A chunk is not encoded again.

    Raises:
        TypeError: ``max_tokens`` or ``overlap`` is not an int, or ``text`` is not a str,
            or ``text`` holds a lone surrogate.
        ValueError: ``max_tokens`` is below 1, or ``overlap`` is below 0 or not below
            ``max_tokens``, or the vocabulary file has the wrong SHA-256.
        ImportError: the ``tokenizers`` package is not installed.
        OSError: the vocabulary file cannot be read or downloaded.
    """
    _whole_number("max_tokens", max_tokens)
    _whole_number("overlap", overlap)
    if max_tokens < 1:
        raise ValueError(f"max_tokens must be at least 1; got {max_tokens}")
    if not 0 <= overlap < max_tokens:
        raise ValueError(f"overlap must be from 0 to {max_tokens - 1}; got {overlap}")
    normalized, encoding = _encode(text)
    spans = encoding.offsets
    cuts = [
        *(i for i in range(1, len(spans)) if spans[i - 1][1] <= spans[i][0] and _starts_an_akshara(normalized, spans[i][0])),
        len(spans),
    ]
    chunks: list[str] = []
    start = 0
    while start < len(spans):
        after_start = bisect_right(cuts, start)
        end = cuts[max(bisect_right(cuts, start + max_tokens) - 1, after_start)]
        chunks.append(normalized[spans[start][0] : spans[end - 1][1]])
        start = cuts[max(bisect_left(cuts, end - overlap), after_start)] if end < len(spans) else end
    return chunks
