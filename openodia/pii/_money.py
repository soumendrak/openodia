"""Money amounts: a number after ``₹`` or ``Rs``, or before ``ଟଙ୍କା``."""

import re

_LETTER = r"[^\W\d_]|[\u0300-\u036f\u0b01-\u0b03\u0b3c\u0b3e-\u0b44\u0b47\u0b48\u0b4b-\u0b4d\u0b55-\u0b57\u0b62\u0b63]"
_GLUE = rf"(?:{_LETTER}|[.,\u200c\u200d\-\u2013\u2014])"
_SPACED_DASH = r"(?:[ \u00a0][\-\u2013\u2014][ \u00a0]?|[\-\u2013\u2014][ \u00a0])"
_AMOUNT = rf"[0-9]+(?:(?:{_GLUE}{{1,3}}|{_SPACED_DASH})[0-9]+)*"
_NUMBER_START = (
    r"(?<![0-9])"
    rf"(?<![0-9]{_GLUE})(?<![0-9]{_GLUE}{_GLUE})(?<![0-9]{_GLUE}{_GLUE}{_GLUE})"
    r"(?<![0-9][ \u00a0][\-\u2013\u2014])(?<![0-9][\-\u2013\u2014][ \u00a0])(?<![0-9][ \u00a0][\-\u2013\u2014][ \u00a0])"
)
_NOT_AFTER_LETTER = rf"(?<!{_LETTER})"

MONEY = re.compile(rf"(?:₹|{_NOT_AFTER_LETTER}Rs\.?)[ \u00a0]?{_AMOUNT}|{_NUMBER_START}{_AMOUNT}[ \u00a0]?ଟଙ୍କା")
