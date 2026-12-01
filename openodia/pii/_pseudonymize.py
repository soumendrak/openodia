"""Replace detected PII with numbered placeholders that a key store can reverse."""

from __future__ import annotations

import re
import threading
from collections.abc import Iterable, Mapping

from openodia.pii._detect import detect, validated_types
from openodia.pii._entity import PII_TYPES, PIIEntity
from openodia.pii._mask import _MAX_PASSES

_PLACEHOLDER = re.compile(r"<([A-Z]+)_([1-9][0-9]*)>")
_TOKEN = re.compile(r"<([A-Z]+)(\\*)_([1-9][0-9]*)>")


def _keep_literals_apart(text: str, issued: bytearray) -> str:
    def settle(found: re.Match[str]) -> str:
        if issued[found.start()]:
            return found[0]
        return f"<{found[1]}\\{found[2]}_{found[3]}>"

    return _TOKEN.sub(settle, text)


class KeyStore:
    """Map each placeholder that ``pseudonymize`` wrote to the value it replaced.

    ``KeyStore(store.as_dict())`` rebuilds a store, for example from saved JSON.

    A store serves one call at a time. A call of ``pseudonymize``, ``restore`` or ``as_dict`` on a
    store that another thread is using waits until that call ends, so it never sees a call that is
    half done. A copy of a store, made with ``copy`` or ``pickle``, has its own lock.

    Raises:
        TypeError: a key or a value of ``originals`` is not a ``str``.
        ValueError: a key of ``originals`` is not a placeholder such as ``<PHONE_1>``, or its type
            is not one of ``PII_TYPES``.
    """

    def __init__(self, originals: Mapping[str, str] | None = None) -> None:
        self._originals = dict(originals or {})
        for key, value in self._originals.items():
            if not isinstance(key, str):
                raise TypeError(f"key must be str, got {type(key).__name__}")
            found = _PLACEHOLDER.fullmatch(key)
            if not found:
                raise ValueError(f"{key!r} is not a placeholder such as '<PHONE_1>'")
            if found[1] not in PII_TYPES:
                raise ValueError(f"{found[1]!r} is not a PII type; use one of {', '.join(PII_TYPES)}")
            if not isinstance(value, str):
                raise TypeError(f"value of {key!r} must be str, got {type(value).__name__}")
        self._placeholders = {value: key for key, value in self._originals.items()}
        self._next_number: dict[str, int] = {}
        self._lock = threading.Lock()

    def __reduce__(self) -> tuple[type[KeyStore], tuple[dict[str, str]]]:
        return KeyStore, (self.as_dict(),)

    def as_dict(self) -> dict[str, str]:
        """Return a copy of the placeholder to original value mapping."""
        with self._lock:
            return dict(self._originals)

    def restore(self, text: str) -> str:
        """Put the original value back for each placeholder in ``text`` that this store issued.

        A string such as ``<PHONE\\_1>`` that ``pseudonymize`` wrote for a ``<PHONE_1>`` in its input
        loses one backslash. Other text, and placeholders this store did not issue, stay as written.
        """
        with self._lock:
            return _TOKEN.sub(self._restore_token, text)

    def _restore_token(self, found: re.Match[str]) -> str:
        if found[2]:
            return f"<{found[1]}{found[2][1:]}_{found[3]}>"
        return self._originals.get(found[0], found[0])

    def _assign(self, entity: PIIEntity, issued: list[tuple[str, str]]) -> str:
        value = entity.text
        if value not in self._placeholders:
            number = self._next_number.get(entity.type, 1)
            while (candidate := f"<{entity.type}_{number}>") in self._originals:
                number += 1
            self._next_number[entity.type] = number + 1
            issued.append((candidate, value))
            self._placeholders[value] = candidate
            self._originals[candidate] = value
        return self._placeholders[value]

    def _undo(self, issued: list[tuple[str, str]], next_number: dict[str, int]) -> None:
        for placeholder, value in issued:
            self._originals.pop(placeholder, None)
            self._placeholders.pop(value, None)
        self._next_number = next_number

    def _replace(self, text: str, wanted: Iterable[str], min_confidence: float) -> str:
        with self._lock:
            next_number = dict(self._next_number)
            issued: list[tuple[str, str]] = []
            current, is_issued = text, bytearray(len(text))
            try:
                for _ in range(_MAX_PASSES):
                    pieces: list[str] = []
                    flags = bytearray()
                    cursor = 0
                    for entity in detect(current, wanted, min_confidence):
                        token = self._assign(entity, issued)
                        pieces += [current[cursor : entity.start], token]
                        flags += is_issued[cursor : entity.start] + b"\1" * len(token)
                        cursor = entity.end
                    pieces.append(current[cursor:])
                    flags += is_issued[cursor:]
                    replaced = "".join(pieces)
                    if replaced == current:
                        break
                    current, is_issued = replaced, flags
                return _keep_literals_apart(current, is_issued)
            except BaseException:
                self._undo(issued, next_number)
                raise


def pseudonymize(
    text: str,
    types: Iterable[str] | None = None,
    min_confidence: float = 0.0,
    store: KeyStore | None = None,
) -> tuple[str, KeyStore]:
    """Replace each detected value with a placeholder such as ``<PHONE_1>`` and return the store.

    ``detect`` finds the values, with the same ``types``, ``min_confidence`` and pass limit as
    ``mask``. A value seen before gets the same placeholder again. A new value gets the lowest free
    number of its type. A number is free when ``store`` has no placeholder with it. Pass ``store``
    to continue the numbers of an earlier call.

    A string of ``text`` that has the shape of a placeholder, such as ``<PHONE_1>``, gets one
    backslash after its type name (``<PHONE\\_1>``), so it is never taken for a placeholder that
    ``store`` issued. ``store.restore(result)`` removes that backslash and gives back ``text``, for
    any texts in any order on one store. A call that raises leaves ``store`` as it was, also when
    the exception is ``KeyboardInterrupt``.

    A store serves one call at a time. A second call on the same ``store`` from another thread
    waits until the first call ends, so it cannot reuse a placeholder that the first call may
    still undo.

    Raises:
        TypeError: ``text`` is not a ``str``, or ``types`` is a single string or is not iterable.
        ValueError: ``types`` holds an unknown type, or ``min_confidence`` is not from 0 to 1.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    keys = KeyStore() if store is None else store
    wanted = validated_types(types)
    return keys._replace(text, wanted, min_confidence), keys
