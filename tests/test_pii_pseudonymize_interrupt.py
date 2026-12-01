import copy
import pickle
import sys
import threading
from pathlib import Path
from collections.abc import Callable
from typing import Any

import pytest

from openodia import pii
from openodia.pii._detect import detect as real_detect
from openodia.pii._pseudonymize import KeyStore

ROOT = Path(__file__).resolve().parents[1]
WAIT = 0.3
PHONE = "9876543210"


def _state(store: KeyStore) -> tuple[dict[str, str], dict[str, str], dict[str, int]]:
    return dict(store._originals), dict(store._placeholders), dict(store._next_number)


def _interrupt_at(line: int, fired: list[int]) -> Callable[[Any, str, Any], Any]:
    def local(frame: Any, event: str, arg: Any) -> Any:
        if event == "line" and frame.f_lineno == line and not fired:
            fired.append(line)
            raise KeyboardInterrupt
        return local

    def tracer(frame: Any, event: str, arg: Any) -> Any:
        return local if frame.f_code is KeyStore._assign.__code__ else None

    return tracer


@pytest.mark.parametrize("first", [{}, {"<PHONE_1>": "9000000001", "<EMAIL_2>": "x@y.com"}])
def test_an_interrupt_on_any_line_of_assign_leaves_the_store_as_it_was(first: dict[str, str]) -> None:
    lines = sorted({line for _, _, line in KeyStore._assign.__code__.co_lines() if line})
    hit: list[int] = []
    for line in lines:
        store = KeyStore(first)
        before = _state(store)
        fired: list[int] = []
        old = sys.gettrace()
        sys.settrace(_interrupt_at(line, fired))
        try:
            pii.pseudonymize(f"{PHONE} a@b.com", store=store)
        except KeyboardInterrupt:
            hit.append(line)
            sys.settrace(old)
            assert _state(store) == before, line
            masked, _ = pii.pseudonymize(PHONE, store=store)
            assert store.restore(masked) == PHONE
        finally:
            sys.settrace(old)
    assert len(hit) >= 9


@pytest.mark.parametrize("stop", [KeyboardInterrupt, SystemExit])
def test_an_exception_that_is_not_an_exception_class_leaves_the_store_as_it_was(
    monkeypatch: pytest.MonkeyPatch, stop: type[BaseException]
) -> None:
    store = KeyStore({"<PHONE_1>": "9000000001"})
    before = _state(store)
    calls: list[int] = []

    def failing_detect(text: str, types: Any, min_confidence: float) -> list[pii.PIIEntity]:
        calls.append(1)
        if len(calls) == 2:
            raise stop
        return real_detect(text, types, min_confidence)

    monkeypatch.setattr("openodia.pii._pseudonymize.detect", failing_detect)
    with pytest.raises(stop):
        pii.pseudonymize(f"{PHONE} a@b.com", store=store)
    assert len(calls) == 2
    assert _state(store) == before


def test_an_interrupt_after_the_last_pass_leaves_the_store_as_it_was(monkeypatch: pytest.MonkeyPatch) -> None:
    store = KeyStore({"<PHONE_1>": "9000000001"})
    before = _state(store)

    def stop(text: str, issued: bytearray) -> str:
        raise KeyboardInterrupt

    monkeypatch.setattr("openodia.pii._pseudonymize._keep_literals_apart", stop)
    with pytest.raises(KeyboardInterrupt):
        pii.pseudonymize(f"{PHONE} a@b.com", store=store)
    assert _state(store) == before


@pytest.mark.parametrize(("bad", "kind"), [(None, "NoneType"), (5, "int"), (["a"], "list")])
def test_text_that_is_not_a_string_raises_before_anything_else(bad: Any, kind: str) -> None:
    store = KeyStore()
    with pytest.raises(TypeError, match=f"^text must be str, got {kind}$"):
        pii.pseudonymize(bad, store=store)
    assert _state(store) == ({}, {}, {})


@pytest.mark.parametrize(("types", "message"), [("PHONE", "single string"), (5, "not iterable")])
def test_types_that_is_not_a_list_of_names_raises_a_type_error_and_keeps_the_store(types: Any, message: str) -> None:
    store = KeyStore({"<PHONE_1>": "9000000001"})
    before = _state(store)
    with pytest.raises(TypeError, match=message):
        pii.pseudonymize(PHONE, types=types, store=store)
    assert _state(store) == before


class _Pause:
    """Stop the first call to ``detect`` in one thread, after it has issued a placeholder."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, stop: bool) -> None:
        self.issued = threading.Event()
        self.release = threading.Event()
        self.thread: threading.Thread | None = None
        self.calls = 0
        self.stop = stop
        monkeypatch.setattr("openodia.pii._pseudonymize.detect", self.detect)

    def detect(self, text: str, types: Any, min_confidence: float) -> list[pii.PIIEntity]:
        if threading.current_thread() is self.thread:
            self.calls += 1
            if self.calls == 2:
                self.issued.set()
                assert self.release.wait(10)
                if self.stop:
                    raise KeyboardInterrupt
        return real_detect(text, types, min_confidence)


def _start(target: Callable[[], None]) -> tuple[threading.Thread, threading.Event]:
    done = threading.Event()

    def run() -> None:
        try:
            target()
        finally:
            done.set()

    thread = threading.Thread(target=run)
    return thread, done


def test_a_second_call_on_one_store_waits_and_keeps_the_value_of_an_interrupted_first_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = KeyStore()
    pause = _Pause(monkeypatch, stop=True)
    outcome: dict[str, Any] = {}

    def first() -> None:
        try:
            pii.pseudonymize(PHONE, store=store)
        except KeyboardInterrupt:
            outcome["first"] = "interrupted"

    def second() -> None:
        outcome["second"] = pii.pseudonymize(f"call B: {PHONE}", store=store)[0]

    one, _ = _start(first)
    two, two_done = _start(second)
    pause.thread = one
    one.start()
    assert pause.issued.wait(10)
    two.start()
    assert not two_done.wait(WAIT)
    assert store._originals == {"<PHONE_1>": PHONE}
    pause.release.set()
    one.join(10)
    two.join(10)
    assert outcome["first"] == "interrupted"
    assert outcome["second"] == "call B: <PHONE_1>"
    assert store.restore(outcome["second"]) == f"call B: {PHONE}"
    assert store.as_dict() == {"<PHONE_1>": PHONE}


@pytest.mark.parametrize("call", ["as_dict", "restore"])
def test_as_dict_and_restore_wait_for_a_running_call_and_see_it_done(monkeypatch: pytest.MonkeyPatch, call: str) -> None:
    store = KeyStore()
    pause = _Pause(monkeypatch, stop=False)
    outcome: dict[str, Any] = {}

    def first() -> None:
        outcome["first"] = pii.pseudonymize(PHONE, store=store)[0]

    def reader() -> None:
        outcome["read"] = store.as_dict() if call == "as_dict" else store.restore("<PHONE_1>")

    one, _ = _start(first)
    two, two_done = _start(reader)
    pause.thread = one
    one.start()
    assert pause.issued.wait(10)
    two.start()
    assert not two_done.wait(WAIT)
    pause.release.set()
    one.join(10)
    two.join(10)
    assert outcome["first"] == "<PHONE_1>"
    assert outcome["read"] == ({"<PHONE_1>": PHONE} if call == "as_dict" else PHONE)


def test_a_copy_of_a_store_has_its_own_lock_and_the_same_values() -> None:
    store = KeyStore()
    pii.pseudonymize(f"{PHONE} a@b.com", store=store)
    for clone in (copy.copy(store), copy.deepcopy(store), pickle.loads(pickle.dumps(store))):
        assert clone is not store
        assert clone._lock is not store._lock
        assert clone.as_dict() == store.as_dict()
        assert pii.pseudonymize("9123456789", store=clone)[0] == "<PHONE_2>"
    assert store.as_dict() == {"<PHONE_1>": PHONE, "<EMAIL_1>": "a@b.com"}


def test_a_store_lock_is_free_after_a_call_that_raises() -> None:
    store = KeyStore()
    with pytest.raises(ValueError):
        pii.pseudonymize(PHONE, types=["BAD"], store=store)
    assert not store._lock.locked()
    assert pii.pseudonymize(PHONE, store=store)[0] == "<PHONE_1>"
    assert not store._lock.locked()


PSEUDONYMIZE_DOC = "Replace each detected value with a placeholder such as ``<PHONE_1>`` and return the store. ``detect`` finds the values, with the same ``types``, ``min_confidence`` and pass limit as ``mask``. A value seen before gets the same placeholder again. A new value gets the lowest free number of its type. A number is free when ``store`` has no placeholder with it. Pass ``store`` to continue the numbers of an earlier call. A string of ``text`` that has the shape of a placeholder, such as ``<PHONE_1>``, gets one backslash after its type name (``<PHONE\\_1>``), so it is never taken for a placeholder that ``store`` issued. ``store.restore(result)`` removes that backslash and gives back ``text``, for any texts in any order on one store. A call that raises leaves ``store`` as it was, also when the exception is ``KeyboardInterrupt``. A store serves one call at a time. A second call on the same ``store`` from another thread waits until the first call ends, so it cannot reuse a placeholder that the first call may still undo. Raises: TypeError: ``text`` is not a ``str``, or ``types`` is a single string or is not iterable. ValueError: ``types`` holds an unknown type, or ``min_confidence`` is not from 0 to 1."
KEYSTORE_DOC = "Map each placeholder that ``pseudonymize`` wrote to the value it replaced. ``KeyStore(store.as_dict())`` rebuilds a store, for example from saved JSON. A store serves one call at a time. A call of ``pseudonymize``, ``restore`` or ``as_dict`` on a store that another thread is using waits until that call ends, so it never sees a call that is half done. A copy of a store, made with ``copy`` or ``pickle``, has its own lock. Raises: TypeError: a key or a value of ``originals`` is not a ``str``. ValueError: a key of ``originals`` is not a placeholder such as ``<PHONE_1>``, or its type is not one of ``PII_TYPES``."
RESTORE_DOC = "Put the original value back for each placeholder in ``text`` that this store issued. A string such as ``<PHONE\\_1>`` that ``pseudonymize`` wrote for a ``<PHONE_1>`` in its input loses one backslash. Other text, and placeholders this store did not issue, stay as written."


@pytest.mark.parametrize(
    ("doc", "expected"),
    [
        (pii.pseudonymize.__doc__, PSEUDONYMIZE_DOC),
        (pii.KeyStore.__doc__, KEYSTORE_DOC),
        (pii.KeyStore.restore.__doc__, RESTORE_DOC),
    ],
)
def test_each_docstring_of_pseudonymize_has_the_text_that_the_behaviour_tests_check(doc: str | None, expected: str) -> None:
    assert doc is not None
    assert " ".join(doc.split()) == expected


def test_restore_loses_one_backslash_of_a_string_that_pseudonymize_wrote() -> None:
    masked, store = pii.pseudonymize("<PHONE_1> and <PHONE\\_1>")
    assert masked == "<PHONE\\_1> and <PHONE\\\\_1>"
    assert store.restore(masked) == "<PHONE_1> and <PHONE\\_1>"
    assert KeyStore().restore("<PHONE\\_1>") == "<PHONE_1>"


ONE_CALL = "A store serves one call at a time: a call from another thread on the same store waits until the running call ends."


@pytest.mark.parametrize("page", ["docs/guides/pii.md", "CHANGELOG.md"])
def test_the_guide_and_the_changelog_say_that_a_store_serves_one_call_at_a_time(page: str) -> None:
    text = (ROOT / page).read_text(encoding="utf-8")
    assert text.count(ONE_CALL) == 1
