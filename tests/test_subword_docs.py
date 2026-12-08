import hashlib
import tomllib
from pathlib import Path

from openodia import subword

ROOT = Path(__file__).resolve().parent.parent
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_the_extra_needs_tokenizers_and_nothing_else() -> None:
    assert PROJECT["optional-dependencies"]["subword"] == ["tokenizers>=0.21"]
    assert [dependency for dependency in PROJECT["dependencies"] if dependency.startswith("tokenizers")] == []
    assert "transformers" not in read("pyproject.toml")


def test_no_vocabulary_file_is_inside_the_package() -> None:
    files = [path for path in (ROOT / "openodia").rglob("*") if path.is_file()]
    assert [path for path in files if path.name == "tokenizer.json"] == []
    assert [path for path in files if hashlib.sha256(path.read_bytes()).hexdigest() == subword._SHA256] == []
