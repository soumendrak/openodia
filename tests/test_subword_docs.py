import hashlib
import tomllib
from pathlib import Path

import pytest

from openodia import subword

ROOT = Path(__file__).resolve().parent.parent
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_extra_needs_tokenizers_and_nothing_else() -> None:
    assert PROJECT["optional-dependencies"]["subword"] == ["tokenizers>=0.21"]
    assert [dependency for dependency in PROJECT["dependencies"] if dependency.startswith("tokenizers")] == []
    assert "transformers" not in read("pyproject.toml")


def test_the_chunk_docstring_names_the_virama_rule_of_the_code() -> None:
    docstring = " ".join((subword.chunk.__doc__ or "").split())
    assert (
        "between a virama (any character with combining class 9, in any script) and a letter of Unicode category Lo"
        in docstring
    )
    assert "A cut after a virama is allowed before a space, a digit or a Latin letter" in docstring


def test_no_vocabulary_file_is_inside_the_package() -> None:
    files = [path for path in (ROOT / "openodia").rglob("*") if path.is_file()]
    assert [path for path in files if path.name == "tokenizer.json"] == []
    assert [path for path in files if hashlib.sha256(path.read_bytes()).hexdigest() == subword._SHA256] == []


def test_the_chunk_docstring_lists_the_surrogate_error(byte_model: Path) -> None:
    with pytest.raises(TypeError):
        subword.chunk("a\ud800", 2)
    assert "holds a lone surrogate" in " ".join((subword.chunk.__doc__ or "").split())
