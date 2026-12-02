import json
import os
import signal
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from openodia import pii
from openodia.pii import _pseudonymize
from openodia.pii._detect import detect as real_detect
from openodia.pii._pseudonymize import KeyStore

ROOT = Path(__file__).resolve().parents[1]
PHONE = "9876543210"
TEXT = f"{PHONE} a@b.com <PHONE_1> 9123456789"
FIRST = {"<PHONE_1>": "9000000001", "<EMAIL_2>": "x@y.com"}


def _state(store: KeyStore) -> tuple[dict[str, str], dict[str, str], dict[str, int]]:
    return dict(store._originals), dict(store._placeholders), dict(store._next_number)


SOURCE = _pseudonymize.__file__


def _stop_before_opcode(target: int, seen: list[int]) -> Callable[[Any, str, Any], Any]:
    def local(frame: Any, event: str, arg: Any) -> Any:
        if event == "opcode":
            seen[0] += 1
            if seen[0] == target:
                raise KeyboardInterrupt
        return local

    def tracer(frame: Any, event: str, arg: Any) -> Any:
        if frame.f_code.co_filename != SOURCE:
            return None
        frame.f_trace_opcodes = True
        return local

    return tracer


def _done(first: dict[str, str]) -> tuple[str, dict[str, str]]:
    store = KeyStore(first)
    masked, _ = pii.pseudonymize(TEXT, store=store)
    return masked, store.as_dict()


def _traced_call(target: int, store: KeyStore) -> tuple[int, bool]:
    seen = [0]
    old = sys.gettrace()
    sys.settrace(_stop_before_opcode(target, seen))
    try:
        pii.pseudonymize(TEXT, store=store)
    except KeyboardInterrupt:
        return seen[0], True
    finally:
        sys.settrace(old)
    return seen[0], False


def _run_traced(target: int, first: dict[str, str]) -> tuple[KeyStore, int, bool]:
    _traced_call(0, KeyStore(first))
    store = KeyStore(first)
    seen, stopped = _traced_call(target, store)
    return store, seen, stopped


@pytest.mark.parametrize("first", [{}, FIRST])
def test_an_interrupt_before_any_opcode_of_a_call_adds_none_or_all_of_its_placeholders(first: dict[str, str]) -> None:
    masked, full = _done(first)
    assert KeyStore(first).restore(masked) != KeyStore(full).restore(masked)
    total = _run_traced(0, first)[1]
    assert total > 100
    outcomes: set[str] = set()
    for target in range(1, total + 1):
        store, _, stopped = _run_traced(target, first)
        assert stopped, target
        state = store.as_dict()
        assert state in (first, full), target
        outcomes.add("none" if state == first else "all")
        assert store.restore(masked) == KeyStore(state).restore(masked), target
        again, _ = pii.pseudonymize(TEXT, store=store)
        assert again == masked, target
        assert store.as_dict() == full, target
        assert store.restore(again) == TEXT, target
    assert outcomes == {"none", "all"}


def _tracing() -> bool:
    monitoring = getattr(sys, "monitoring", None)
    return sys.gettrace() is not None or (monitoring is not None and any(monitoring.get_tool(i) is not None for i in range(6)))


def _signal_run() -> dict[str, int]:
    if _tracing():
        raise SystemExit("a tracer is set, so a signal could stop the tracer and not the call")
    masked, full = _done({})
    armed = [False]

    def handler(signum: int, frame: Any) -> None:
        if armed[0]:
            armed[0] = False
            raise KeyboardInterrupt

    previous = signal.signal(signal.SIGALRM, handler)
    counts = {"none": 0, "all": 0, "returned": 0}
    try:
        signal.setitimer(signal.ITIMER_REAL, 0.0001, 0.00007)
        for _ in range(3000):
            store = KeyStore()
            try:
                armed[0] = True
                result, _ = pii.pseudonymize(TEXT, store=store)
                armed[0] = False
            except KeyboardInterrupt:
                state = store.as_dict()
                assert state in ({}, full)
                counts["none" if state == {} else "all"] += 1
            else:
                assert result == masked
                counts["returned"] += 1
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    return counts


@pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="needs signal.setitimer")
def test_a_real_signal_during_a_call_never_leaves_a_part_of_its_placeholders() -> None:
    clean = {key: value for key, value in os.environ.items() if not key.startswith(("COV_CORE", "COVERAGE"))}
    done = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "signal"],
        env=clean,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    counts = json.loads(done.stdout)
    assert counts["none"] > 0
    assert sum(counts.values()) == 3000


if __name__ == "__main__" and sys.argv[1:] == ["signal"]:
    sys.stdout.write(json.dumps(_signal_run()))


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


@pytest.mark.parametrize("read", ["as_dict", "restore"])
def test_a_read_in_the_middle_of_a_call_sees_the_store_as_it_was_and_does_not_wait(
    monkeypatch: pytest.MonkeyPatch, read: str
) -> None:
    store = KeyStore({"<EMAIL_1>": "x@y.com"})
    seen: list[object] = []
    calls: list[int] = []

    def reading_detect(text: str, types: Any, min_confidence: float) -> list[pii.PIIEntity]:
        calls.append(1)
        if len(calls) == 2:
            seen.append(store.as_dict() if read == "as_dict" else store.restore("<PHONE_1> <EMAIL_1>"))
        return real_detect(text, types, min_confidence)

    monkeypatch.setattr("openodia.pii._pseudonymize.detect", reading_detect)
    outcome: list[str] = []
    worker = threading.Thread(target=lambda: outcome.append(pii.pseudonymize(f"{PHONE} a@b.com", store=store)[0]), daemon=True)
    worker.start()
    worker.join(10)
    assert not worker.is_alive()
    assert outcome == ["<PHONE_1> <EMAIL_2>"]
    assert seen == [{"<EMAIL_1>": "x@y.com"} if read == "as_dict" else "<PHONE_1> x@y.com"]
    assert store.as_dict() == {"<EMAIL_1>": "x@y.com", "<PHONE_1>": PHONE, "<EMAIL_2>": "a@b.com"}


PSEUDONYMIZE_DOC = "Replace each detected value with a placeholder such as ``<PHONE_1>`` and return the store. ``detect`` finds the values, with the same ``types``, ``min_confidence`` and pass limit as ``mask``. A value seen before gets the same placeholder again. A new value gets the lowest free number of its type. A number is free when ``store`` has no placeholder with it. Pass ``store`` to continue the numbers of an earlier call. A string of ``text`` that has the shape of a placeholder, such as ``<PHONE_1>``, gets one backslash after its type name (``<PHONE\\_1>``), so it is never taken for a placeholder that ``store`` issued. ``store.restore(result)`` removes that backslash and gives back ``text``, for any texts in any order on one store. Each pass after the first searches only the text outside the placeholders that the call wrote, so a value cannot match part of a placeholder. A call changes ``store`` in one last step, after its result is complete. So a call that raises, also with ``KeyboardInterrupt``, adds none or all of its new placeholders to ``store``. A store is not safe for two calls at the same time: see ``KeyStore``. Raises: TypeError: ``text`` is not a ``str``, or ``types`` is a single string or is not iterable. ValueError: ``types`` holds an unknown type, or ``min_confidence`` is not from 0 to 1."
KEYSTORE_DOC = "Map each placeholder that ``pseudonymize`` wrote to the value it replaced. ``KeyStore(store.as_dict())`` rebuilds a store, for example from saved JSON. A store is not safe for two ``pseudonymize`` calls at the same time. Do not share one store between threads, and do not call ``pseudonymize`` on a store from a signal handler that can run during a call on that store. During a call, ``restore`` and ``as_dict`` see the store as it was before the call, until the call adds all its new entries in one step at its end. After that step they see all of them. ``copy.copy(store)``, ``copy.deepcopy(store)`` and a pickle round trip each give a store that does not share entries with the first. Raises: TypeError: a key or a value of ``originals`` is not a ``str``. ValueError: a key of ``originals`` is not a placeholder such as ``<PHONE_1>``, or its type is not one of ``PII_TYPES``."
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


ONE_CALL = (
    "A call that raises adds none or all of its new placeholders to the store. A store is not safe for two calls at the "
    "same time: do not share one store between threads, and do not call `pseudonymize` on a store from a signal handler "
    "that can run during a call on that store."
)


@pytest.mark.parametrize("page", ["docs/guides/pii.md", "CHANGELOG.md"])
def test_the_guide_and_the_changelog_say_how_a_store_changes_and_that_it_is_for_one_call(page: str) -> None:
    text = (ROOT / page).read_text(encoding="utf-8")
    assert text.count(ONE_CALL) == 1
