"""Replace detected PII with numbered placeholders that a key store can reverse."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from openodia.pii._detect import detect, validated_types
from openodia.pii._entity import PII_TYPES, PIIEntity
from openodia.pii._mask import _MAX_PASSES

_PLACEHOLDER = re.compile(r"<([A-Z]+)_([1-9][0-9]*)>")
_TOKEN = re.compile(r"<([A-Z]+)(\\*)_([1-9][0-9]*)>")
_RUN = re.compile(rb"\x00+|\x01+")


def _keep_literals_apart(text: str, issued: bytearray) -> str:
    def settle(found: re.Match[str]) -> str:
        if issued[found.start()]:
            return found[0]
        return f"<{found[1]}\\{found[2]}_{found[3]}>"

    return _TOKEN.sub(settle, text)


class KeyStore:
    """Map each placeholder that ``pseudonymize`` wrote to the value it replaced.

    ``KeyStore(store.as_dict())`` rebuilds a store, for example from saved JSON.

    A store is not safe for two ``pseudonymize`` calls at the same time. Do not share one store
    between threads, and do not call ``pseudonymize`` on a store from a signal handler that can
    run during a call on that store. During a call, ``restore`` and ``as_dict`` see the store as
    it was before the call, until the call adds all its new entries in one step at its end. After
    that step they see all of them.

    ``copy.copy(store)``, ``copy.deepcopy(store)`` and a pickle round trip each give a store that
    does not share entries with the first.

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

    def __copy__(self) -> KeyStore:
        return KeyStore(self._originals)

    def as_dict(self) -> dict[str, str]:
        """Return a copy of the placeholder to original value mapping."""
        return dict(self._originals)

    def restore(self, text: str) -> str:
        """Put the original value back for each placeholder in ``text`` that this store issued.

        A string such as ``<PHONE\\_1>`` that ``pseudonymize`` wrote for a ``<PHONE_1>`` in its input
        loses one backslash. Other text, and placeholders this store did not issue, stay as written.
        """
        return _TOKEN.sub(self._restore_token, text)

    def _restore_token(self, found: re.Match[str]) -> str:
        if found[2]:
            return f"<{found[1]}{found[2][1:]}_{found[3]}>"
        return self._originals.get(found[0], found[0])

    def _issued(self, value: str) -> str | None:
        placeholder = self._placeholders.get(value)
        return placeholder if placeholder is not None and self._originals.get(placeholder) == value else None

    def _replace(self, text: str, wanted: Iterable[str], min_confidence: float) -> str:
        added: dict[str, str] = {}
        given: dict[str, str] = {}
        numbers = dict(self._next_number)

        def assign(entity: PIIEntity) -> str:
            placeholder = given.get(entity.text) or self._issued(entity.text)
            if placeholder is None:
                number = numbers.get(entity.type, 1)
                while f"<{entity.type}_{number}>" in self._originals:
                    number += 1
                placeholder = f"<{entity.type}_{number}>"
                numbers[entity.type] = number + 1
                added[placeholder] = entity.text
                given[entity.text] = placeholder
            return placeholder

        current, issued = text, bytearray(len(text))
        for _ in range(_MAX_PASSES):
            pieces: list[str] = []
            flags = bytearray()
            for run in _RUN.finditer(issued):
                segment = current[run.start() : run.end()]
                if run[0][0]:
                    pieces.append(segment)
                    flags += run[0]
                    continue
                cursor = 0
                for entity in detect(segment, wanted, min_confidence):
                    token = assign(entity)
                    pieces += [segment[cursor : entity.start], token]
                    flags += bytes(entity.start - cursor) + b"\1" * len(token)
                    cursor = entity.end
                pieces.append(segment[cursor:])
                flags += bytes(len(segment) - cursor)
            replaced = "".join(pieces)
            if replaced == current:
                break
            current, issued = replaced, flags
        result = _keep_literals_apart(current, issued)
        self._placeholders.update(given)
        self._originals.update(added)
        self._next_number = numbers
        return result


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
    any texts in any order on one store. Each pass after the first searches only the text outside
    the placeholders that the call wrote, so a value cannot match part of a placeholder.

    A call changes ``store`` in one last step, after its result is complete. So a call that
    raises, also with ``KeyboardInterrupt``, adds none or all of its new placeholders to
    ``store``. A store is not safe for two calls at the same time: see ``KeyStore``.

    Raises:
        TypeError: ``text`` is not a ``str``, or ``types`` is a single string or is not iterable.
        ValueError: ``types`` holds an unknown type, or ``min_confidence`` is not from 0 to 1.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    keys = KeyStore() if store is None else store
    wanted = validated_types(types)
    return keys._replace(text, wanted, min_confidence), keys
