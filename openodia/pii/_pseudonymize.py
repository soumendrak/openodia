"""Replace detected PII with numbered placeholders that a key store can reverse."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from openodia.pii._entity import PIIEntity
from openodia.pii._mask import mask

_PLACEHOLDER = re.compile(r"<[A-Z]+_[1-9][0-9]*>")


class KeyStore:
    """Map each placeholder that ``pseudonymize`` wrote to the value it replaced.

    ``KeyStore(store.as_dict())`` rebuilds a store, for example from saved JSON.

    Raises:
        ValueError: a key of ``originals`` is not a placeholder such as ``<PHONE_1>``.
    """

    def __init__(self, originals: Mapping[str, str] | None = None) -> None:
        self._originals = dict(originals or {})
        for key in self._originals:
            if not _PLACEHOLDER.fullmatch(key):
                raise ValueError(f"{key!r} is not a placeholder such as '<PHONE_1>'")
        self._placeholders = {value: key for key, value in self._originals.items()}
        self._next_number: dict[str, int] = {}

    def as_dict(self) -> dict[str, str]:
        """Return a copy of the placeholder to original value mapping."""
        return dict(self._originals)

    def restore(self, text: str) -> str:
        """Put the original value back for each placeholder in ``text`` that this store issued.

        Other text, and placeholders this store did not issue, stay as written.
        """
        return _PLACEHOLDER.sub(lambda found: self._originals.get(found[0], found[0]), text)

    def _reserve(self, text: str) -> None:
        for placeholder in _PLACEHOLDER.findall(text):
            if placeholder not in self._originals:
                self._originals[placeholder] = placeholder

    def _assign(self, entity: PIIEntity) -> str:
        if entity.text not in self._placeholders:
            number = self._next_number.get(entity.type, 1)
            while (candidate := f"<{entity.type}_{number}>") in self._originals:
                number += 1
            self._next_number[entity.type] = number + 1
            self._originals[candidate] = entity.text
            self._placeholders[entity.text] = candidate
        return self._placeholders[entity.text]


def pseudonymize(
    text: str,
    types: Iterable[str] | None = None,
    min_confidence: float = 0.0,
    store: KeyStore | None = None,
) -> tuple[str, KeyStore]:
    """Replace each detected value with a placeholder such as ``<PHONE_1>`` and return the store.

    ``mask`` finds the values, so ``types``, ``min_confidence`` and its limits apply. A value
    seen before gets the same placeholder again. A new value gets the lowest free number of its
    type. A number is not free when its placeholder is already in ``text`` or in ``store``. A
    placeholder in ``text`` that ``store`` did not issue goes into ``store`` mapped to itself, so
    later calls do not reuse its number. Pass ``store`` to continue the numbers of an earlier call.

    ``store.restore(result)`` gives back ``text`` when ``text`` holds no placeholder that
    ``store`` issued before this call.

    Raises:
        TypeError: ``text`` is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be str, got {type(text).__name__}")
    keys = KeyStore() if store is None else store
    keys._reserve(text)
    return mask(text, types, min_confidence, keys._assign), keys
