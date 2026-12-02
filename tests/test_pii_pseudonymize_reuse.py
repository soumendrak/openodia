import copy
import doctest
import pickle
import random
import re
from pathlib import Path
from typing import Any

import pytest

import openodia.pii
from openodia import pii
from openodia.pii._detect import detect as real_detect

ROOT = Path(__file__).resolve().parents[1]
NOT_STR_VALUE: dict[str, Any] = {"<PHONE_1>": 5}
NOT_STR_KEY: dict[Any, str] = {1: "x"}


def test_a_reused_store_never_puts_a_stored_value_into_a_text_that_did_not_hold_it() -> None:
    store = pii.KeyStore()
    first, _ = pii.pseudonymize("9876543210", store=store)
    second, _ = pii.pseudonymize("<PHONE_1> wrote 9123456789", store=store)
    assert first == "<PHONE_1>"
    assert second == "<PHONE\\_1> wrote <PHONE_2>"
    assert store.restore(first) == "9876543210"
    assert store.restore(second) == "<PHONE_1> wrote 9123456789"


@pytest.mark.parametrize(
    "text",
    [
        "<PHONE_1>",
        "<PHONE\\_1>",
        "<PHONE\\\\_1>",
        "\\<PHONE_1>",
        "\\9876543210",
        "<PHONE_9876543210>",
        "http://x.org/<PHONE_1>",
        "a<EMAIL_2>b@c.com",
        "<NOPE_3> <PHONE_1> <PHONE_01> <phone_1> <PHONE_>",
        "ABCPE1234F<PAN_1>https://example.org<PAN\\_1>",
        "?୯୮୭୬୫୪୩୨୧୦www.x.orgHTTPS:///",
    ],
)
def test_text_shaped_like_a_placeholder_restores_to_itself_on_a_used_store(text: str) -> None:
    store = pii.KeyStore()
    pii.pseudonymize("9876543210 a@b.com ABCPE1234F https://example.org", store=store)
    masked, _ = pii.pseudonymize(text, store=store)
    assert store.restore(masked) == text
    fresh, fresh_store = pii.pseudonymize(text)
    assert fresh_store.restore(fresh) == text


PIECES = (
    "9876543210",
    "9123456789",
    "a@b.com",
    "https://example.org/x",
    "ABCPE1234F",
    "PIN 751001",
    "<PHONE_1>",
    "<PHONE_2>",
    "<EMAIL_1>",
    "<PAN_1>",
    "<PHONE\\_1>",
    "<PHONE\\\\_2>",
    "\\",
    "<",
    ">",
    "_1>",
    "<PHONE",
    "<PHONE_",
    "www.x.org",
    "HTTPS://",
    "?",
    "/",
    "98765",
    "43210>",
    "\ue000",
    "\ue001<PHONE_1>",
    "ABCPE1234F",
    " ",
    "ଓ",
    "e\u0301",
)


def test_any_call_order_on_one_store_restores_every_text() -> None:
    rng = random.Random(312)
    for _ in range(3000):
        store = pii.KeyStore()
        texts = ["".join(rng.choice(PIECES) for _ in range(rng.randint(0, 7))) for _ in range(rng.randint(1, 5))]
        outputs = [pii.pseudonymize(text, store=store)[0] for text in texts]
        for text, masked in zip(texts, outputs, strict=True):
            assert store.restore(masked) == text, (texts, outputs)


def test_a_placeholder_number_that_has_the_shape_of_a_value_is_not_searched_again() -> None:
    store = pii.KeyStore({"<PHONE_9876543210>": "9123456789"})
    masked, _ = pii.pseudonymize("9123456789 and 9876543210", store=store)
    assert masked == "<PHONE_9876543210> and <PHONE_1>"
    assert store.restore(masked) == "9123456789 and 9876543210"
    assert store.as_dict() == {"<PHONE_9876543210>": "9123456789", "<PHONE_1>": "9876543210"}


def test_any_call_order_on_a_store_with_value_shaped_numbers_restores_every_text() -> None:
    rng = random.Random(14)
    numbers = ["9876543210", "9123456789", "751001", "1234"]
    for _ in range(1000):
        originals = {f"<PHONE_{number}>": rng.choice(PIECES[:4]) for number in rng.sample(numbers, rng.randint(1, 4))}
        store = pii.KeyStore(dict(originals))
        texts = ["".join(rng.choice(PIECES) for _ in range(rng.randint(0, 7))) for _ in range(rng.randint(1, 4))]
        outputs = [pii.pseudonymize(text, store=store)[0] for text in texts]
        for text, masked in zip(texts, outputs, strict=True):
            assert store.restore(masked) == text, (originals, texts, outputs)


def test_a_literal_token_is_kept_once_in_the_output_with_one_backslash_more() -> None:
    masked, store = pii.pseudonymize("<PHONE_1> <PHONE\\_1> \\9876543210")
    assert masked == "<PHONE\\_1> <PHONE\\\\_1> \\<PHONE_1>"
    assert store.as_dict() == {"<PHONE_1>": "9876543210"}


def test_restore_keeps_an_escaped_token_without_one_backslash_and_unknown_tokens() -> None:
    store = pii.KeyStore({"<PHONE_1>": "9876543210"})
    assert store.restore("<PHONE\\_1> <PHONE\\\\_1> <PHONE_1> <PHONE_2>") == "<PHONE_1> <PHONE\\_1> 9876543210 <PHONE_2>"


@pytest.mark.parametrize("bad", [{"types": ["BAD"]}, {"min_confidence": 2}])
def test_a_call_that_raises_leaves_the_store_as_it_was(bad: dict[str, Any]) -> None:
    store = pii.KeyStore()
    with pytest.raises(ValueError):
        pii.pseudonymize("<PHONE_1> 9876543210", store=store, **bad)
    assert store.as_dict() == {}
    masked, _ = pii.pseudonymize("9876543210", store=store)
    assert masked == "<PHONE_1>"


def test_a_call_that_fails_after_it_issued_placeholders_leaves_the_store_as_it_was(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = pii.KeyStore({"<PHONE_1>": "9876543210"})
    calls: list[int] = []

    def failing_detect(text: str, types: Any, min_confidence: float) -> list[pii.PIIEntity]:
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("stop")
        return real_detect(text, types, min_confidence)

    monkeypatch.setattr("openodia.pii._pseudonymize.detect", failing_detect)
    with pytest.raises(RuntimeError):
        pii.pseudonymize("9123456789 a@b.com 9000000001", store=store)
    assert len(calls) == 2
    monkeypatch.undo()
    assert store.as_dict() == {"<PHONE_1>": "9876543210"}
    masked, _ = pii.pseudonymize("9123456789 a@b.com", store=store)
    assert masked == "<PHONE_2> <EMAIL_1>"
    assert store.as_dict() == {"<PHONE_1>": "9876543210", "<PHONE_2>": "9123456789", "<EMAIL_1>": "a@b.com"}
    assert store.restore(masked) == "9123456789 a@b.com"


def test_a_store_rejects_a_value_that_is_not_a_string() -> None:
    with pytest.raises(TypeError, match="value of '<PHONE_1>' must be str, got int"):
        pii.KeyStore(NOT_STR_VALUE)


def test_a_store_rejects_a_key_that_is_not_a_string() -> None:
    with pytest.raises(TypeError, match="key must be str, got int"):
        pii.KeyStore(NOT_STR_KEY)


def test_a_store_rejects_a_placeholder_of_an_unknown_kind() -> None:
    with pytest.raises(ValueError, match="'FOO' is not a PII type"):
        pii.KeyStore({"<FOO_1>": "x"})
    for kind in pii.PII_TYPES:
        assert pii.KeyStore({f"<{kind}_1>": "x"}).as_dict() == {f"<{kind}_1>": "x"}


PAGES = (
    "AGENTS.md",
    "CHANGELOG.md",
    "docs/application.md",
    "docs/guides/pii.md",
    "docs/index.md",
    "docs/llms.txt",
)
RELEASE = "`pii.pseudonymize` and `pii.KeyStore` need a release newer than 0.2.0: they raise `AttributeError` on 0.2.0."


def test_every_page_that_names_pseudonymize_is_pinned_and_says_which_release_has_it() -> None:
    named = {
        path.relative_to(ROOT).as_posix()
        for path in [
            ROOT / "AGENTS.md",
            ROOT / "CHANGELOG.md",
            ROOT / "README.md",
            *ROOT.glob("docs/**/*.md"),
            ROOT / "docs/llms.txt",
            *ROOT.glob("skills/**/*.md"),
        ]
        if "pseudonymize" in path.read_text(encoding="utf-8")
    }
    assert named - {"docs/api/pii.md"} == set(PAGES)
    for page in PAGES:
        assert RELEASE in (ROOT / page).read_text(encoding="utf-8"), page


def test_the_module_docstring_examples_print_what_the_docstring_shows() -> None:
    result = doctest.testmod(openodia.pii)
    assert result == doctest.TestResults(failed=0, attempted=5)


def test_the_index_example_shows_what_pseudonymize_and_restore_give() -> None:
    page = (ROOT / "docs/index.md").read_text(encoding="utf-8")
    block = re.search(r"masked, store = pii\.pseudonymize\(text\)\n# (.*)\nstore\.restore\(masked\) == text\n# (.*)\n", page)
    assert block
    text = "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦, ମେଲ a@b.com, ଆଧାର ୨୩୪୫ ୬୭୮୯ ୦୧୨୪, PIN ୭୫୧୦୦୧"
    masked, store = pii.pseudonymize(text)
    assert block[1] == repr(masked)
    assert block[2] == repr(store.restore(masked) == text)


def test_the_application_page_shows_the_tag_that_pseudonymize_writes() -> None:
    page = (ROOT / "docs/application.md").read_text(encoding="utf-8")
    sentence = re.search(r"`openodia\.pii\.pseudonymize\(text\)` writes numbered tags such as `([^`]*)` instead", page)
    assert sentence
    assert sentence[1] == pii.pseudonymize("9876543210")[0]


class CountingDict(dict[str, str]):
    probes = 0

    def __contains__(self, key: object) -> bool:
        self.probes += 1
        return super().__contains__(key)


@pytest.mark.parametrize("rebuilt", [False, True])
def test_separate_calls_on_a_large_store_start_at_the_saved_number_and_do_not_search_from_one(rebuilt: bool) -> None:
    size, calls = 1000, 30
    built = pii.pseudonymize(", ".join(f"9{number:09d}" for number in range(size)))[1]
    store = pii.KeyStore(built.as_dict()) if rebuilt else built
    store._originals = counting = CountingDict(store._originals)
    pii.pseudonymize("9111111111", store=store)
    counting.probes = 0
    for number in range(calls):
        masked, _ = pii.pseudonymize(f"9{number + 500_000_000:09d}", store=store)
        assert masked == f"<PHONE_{size + 2 + number}>"
    assert counting.probes <= 3 * calls
    assert len(store.as_dict()) == size + 1 + calls


@pytest.mark.parametrize("copier", [copy.copy, copy.deepcopy, lambda store: pickle.loads(pickle.dumps(store))])
def test_a_copy_of_a_store_is_independent_and_continues_the_numbers(copier: Any) -> None:
    store = pii.pseudonymize("9876543210")[1]
    twin = copier(store)
    assert twin.as_dict() == store.as_dict()
    assert pii.pseudonymize("a@b.com 9123456789", store=twin)[0] == "<EMAIL_1> <PHONE_2>"
    assert store.as_dict() == {"<PHONE_1>": "9876543210"}
    assert pii.pseudonymize("9000000001", store=store)[0] == "<PHONE_2>"
    assert twin.as_dict() == {"<PHONE_1>": "9876543210", "<EMAIL_1>": "a@b.com", "<PHONE_2>": "9123456789"}


def test_the_guide_says_that_a_copy_of_a_store_is_independent() -> None:
    guide = (ROOT / "docs/guides/pii.md").read_text(encoding="utf-8")
    assert (
        "`copy.copy(store)`, `copy.deepcopy(store)` and a pickle round trip each give a store that does not share entries with the first."
        in guide
    )
    assert (
        "A call adds all its new entries in one step at its end, before it returns. Until that step, `restore` and `as_dict` see the store as it was before the call. After that step they see all of them."
        in guide
    )


def test_pseudonymize_replaces_a_money_amount_and_the_guide_says_so() -> None:
    masked, store = pii.pseudonymize("₹500 and 9876543210 and ୫୦୦ ଟଙ୍କା")
    assert masked == "<MONEY_1> and <PHONE_1> and <MONEY_2>"
    assert store.as_dict() == {"<MONEY_1>": "₹500", "<PHONE_1>": "9876543210", "<MONEY_2>": "୫୦୦ ଟଙ୍କା"}
    assert pii.pseudonymize("₹500", types=["PHONE"])[0] == "₹500"
    guide = (ROOT / "docs/guides/pii.md").read_text(encoding="utf-8")
    assert "so a money amount becomes a placeholder such as `<MONEY_1>`." in guide
    assert "does not apply, because the command line has no `pseudonymize` command." in guide


def test_the_guide_says_that_a_new_value_gets_the_lowest_free_number() -> None:
    guide = (ROOT / "docs/guides/pii.md").read_text(encoding="utf-8")
    assert "A new value gets the lowest free number of its type." in guide
    assert "A number is free when the store has no placeholder with it." in guide
    masked, _ = pii.pseudonymize("9000000001 9123456789", store=pii.KeyStore({"<PHONE_2>": "9123456789"}))
    assert masked == "<PHONE_1> <PHONE_2>"


def test_the_guide_and_the_changelog_state_the_backslash_rule_the_code_follows() -> None:
    guide = (ROOT / "docs/guides/pii.md").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert (
        "`pseudonymize` adds one backslash after the type name, so `<PHONE_1>` becomes `<PHONE\\_1>`, "
        "and `restore` removes it." in guide
    )
    assert "A call that raises adds none or all of its new placeholders to the store." in guide
    assert "A string in the text that has the shape of a placeholder gets one backslash" in changelog
    assert pii.pseudonymize("<PHONE_1>")[0] == "<PHONE\\_1>"
