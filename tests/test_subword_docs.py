import ast
import hashlib
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

from openodia import subword

ROOT = Path(__file__).resolve().parent.parent
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
PAGES = ["AGENTS.md", "README.md", "CHANGELOG.md", "docs/llms.txt", "docs/index.md", "docs/api/subword.md"]
NOTE = "`import openodia.subword` fails on 0.2.0"
GATE = "`openodia.subword` needs a release newer than 0.2.0"
INSTALL = 'pip install "openodia[subword]"'
CARD_QUOTE = (
    "Apache License 2.0. This work is a derivative of OpenAI's o200k_base tokenizer, released through the "
    "MIT-licensed [tiktoken](https://github.com/openai/tiktoken) repository; Apache 2.0 is compatible with "
    "incorporating MIT-licensed material."
)
EXAMPLE = re.compile(r"^(?P<code>.+?)  # (?P<value>.+)$")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def pages_that_name_subword() -> list[str]:
    pages = ["AGENTS.md", "README.md", "CHANGELOG.md", "skills/openodia/SKILL.md"]
    pages += [path.relative_to(ROOT).as_posix() for path in (ROOT / "docs").rglob("*.md")] + ["docs/llms.txt"]
    return [page for page in pages if "openodia.subword" in read(page) or "import subword" in read(page)]


def test_every_page_that_names_subword_gives_the_version_gate() -> None:
    named = pages_that_name_subword()
    assert set(PAGES) <= set(named)
    for page in named:
        text = read(page)
        assert GATE in text, page
        assert NOTE in text, page


def test_the_extra_needs_tokenizers_and_nothing_else() -> None:
    assert PROJECT["optional-dependencies"]["subword"] == ["tokenizers>=0.21"]
    assert [dependency for dependency in PROJECT["dependencies"] if dependency.startswith("tokenizers")] == []
    assert "transformers" not in read("pyproject.toml")


def test_every_page_that_names_the_cache_gives_the_xdg_rule() -> None:
    pages = [page for page in pages_that_name_subword() if "cache/openodia/subword" in read(page)]
    assert set(pages) == {"CHANGELOG.md", "docs/index.md", "docs/api/subword.md"}
    for page in pages:
        text = read(page)
        assert "`$XDG_CACHE_HOME/openodia/subword" in text, page
        assert "When `XDG_CACHE_HOME` is not set or is not an absolute path" in text, page
    docstring = " ".join((subword.__doc__ or "").split())
    assert "When ``XDG_CACHE_HOME`` is not set or is not an absolute path" in docstring


def test_every_page_that_names_the_cache_says_that_a_tilde_is_not_expanded() -> None:
    rule = "uses the value of `XDG_CACHE_HOME` and of `OPENODIA_SUBWORD_FILE` as written. It does not strip spaces, and it does not expand `~`, `$HOME` or `${HOME}`."
    for page in ("CHANGELOG.md", "docs/index.md"):
        assert rule in " ".join(read(page).split()), page
    assert "does not strip spaces, and it does not expand `~`, `$HOME` or `${HOME}`" in " ".join(
        read("docs/api/subword.md").split()
    )
    docstring = " ".join((subword.__doc__ or "").split())
    assert rule.replace("`", "``") in docstring


def test_the_chunk_docstring_names_the_virama_rule_of_the_code() -> None:
    docstring = " ".join((subword.chunk.__doc__ or "").split())
    assert (
        "between a virama (any character with combining class 9, in any script) and a letter of Unicode category Lo"
        in docstring
    )
    assert "A cut after a virama is allowed before a space, a digit or a Latin letter" in docstring


def test_the_subword_section_is_a_feature_and_not_a_known_issue() -> None:
    headings = [line for line in read("docs/index.md").splitlines() if line.startswith("#")]
    subword_at = headings.index("### :material-set-split: Subword tokens")
    assert headings[subword_at - 1] == "### :material-format-font: Legacy fonts"
    assert headings[subword_at + 1] == "## :bug: Known Issues"


def test_the_pages_give_the_install_command() -> None:
    for page in ("README.md", "docs/index.md", "docs/api/subword.md", "AGENTS.md", "docs/llms.txt"):
        assert INSTALL in read(page), page
    assert INSTALL in (subword.__doc__ or "")


def test_the_api_page_pins_the_model_file() -> None:
    text = read("docs/api/subword.md")
    assert f"revision `{subword._REVISION}`" in text
    assert f"SHA-256 must be `{subword._SHA256}`" in text
    assert "https://huggingface.co/theschoolofai/BrahmicTokenizer-131K" in text
    assert "https://arxiv.org/abs/2605.29379" in text
    assert "OPENODIA_SUBWORD_FILE" in text
    assert "The wheel does not contain the file." in text


def test_the_api_page_quotes_the_model_card_license() -> None:
    quote = "> " + CARD_QUOTE
    assert quote in read("docs/api/subword.md")
    assert "Apache License 2.0" in read("docs/api/subword.md")
    assert "Apache License 2.0" in read("README.md")
    assert "Apache License 2.0" in read("docs/llms.txt").replace("(Apache 2.0)", "Apache License 2.0")


def test_the_pages_say_counts_match_only_this_tokenizer() -> None:
    api = read("docs/api/subword.md")
    assert (
        "A token count is exact only for a model that uses this tokenizer. A count for a GPT or Claude model is an estimate."
        in api
    )
    assert "A count for a GPT or Claude model is an estimate." in read("docs/index.md")
    assert "exact only for a model that uses this tokenizer" in read("README.md")
    assert "exact only for a model that uses this tokenizer" in read("AGENTS.md")
    assert "Counts match only models that use this tokenizer" in read("docs/llms.txt")
    assert "Token counts match only models that use this tokenizer" in (subword.__doc__ or "").replace("\n", " ")


def test_the_llms_file_links_the_api_page() -> None:
    assert "https://openodia.soumendrak.com/api/subword/" in read("docs/llms.txt")


def test_no_vocabulary_file_is_inside_the_package() -> None:
    files = [path for path in (ROOT / "openodia").rglob("*") if path.is_file()]
    assert [path for path in files if path.name == "tokenizer.json"] == []
    assert [path for path in files if hashlib.sha256(path.read_bytes()).hexdigest() == subword._SHA256] == []


@pytest.mark.network
@pytest.mark.parametrize("page", ["docs/index.md", "README.md"])
def test_the_page_examples_print_what_the_page_shows(real_model: Path, page: str) -> None:
    block = next(re.finditer(r"```python\n(from openodia import subword\n.*?)```", read(page), re.DOTALL)).group(1)
    shown = [match for line in block.splitlines() if (match := EXAMPLE.match(line))]
    assert len(shown) == {"docs/index.md": 5, "README.md": 1}[page]
    for match in shown:
        assert eval(match["code"], {"subword": subword}) == ast.literal_eval(match["value"])


@pytest.mark.parametrize(
    ("name", "call"),
    [
        ("encode", lambda: subword.encode("ab")),
        ("tokenize", lambda: subword.tokenize("ab")),
        ("decode", lambda: subword.decode([1])),
        ("count_tokens", lambda: subword.count_tokens("ab")),
        ("chunk", lambda: subword.chunk("ab", 1)),
    ],
)
def test_each_docstring_lists_the_hash_error_that_the_function_raises(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, name: str, call: Any
) -> None:
    pytest.importorskip("tokenizers")
    from .subword_support import forget_loaded_models

    damaged = tmp_path / "tokenizer.json"
    damaged.write_bytes(b"damaged")
    monkeypatch.setenv(subword.FILE_ENV, str(damaged))
    forget_loaded_models()
    with pytest.raises(ValueError, match="has SHA-256"):
        call()
    assert "the vocabulary file has the wrong SHA-256" in " ".join((getattr(subword, name).__doc__ or "").split())


def test_the_chunk_docstring_lists_the_surrogate_error(byte_model: Path) -> None:
    with pytest.raises(TypeError):
        subword.chunk("a\ud800", 2)
    assert "holds a lone surrogate" in " ".join((subword.chunk.__doc__ or "").split())


def test_the_decode_docstring_lists_the_type_errors(byte_model: Path) -> None:
    bad: Any = None
    with pytest.raises(TypeError):
        subword.decode(bad)
    with pytest.raises(TypeError):
        subword.decode(["x"])
    assert "``ids`` is not iterable, or an id is not an int" in " ".join((subword.decode.__doc__ or "").split())
