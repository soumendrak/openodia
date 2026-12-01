"""Money amounts: a number after ``₹`` or ``Rs``, or before ``ଟଙ୍କା``."""

import re

_AMOUNT = r"[0-9]+(?:,[0-9]+)*(?:\.[0-9]+)?"
_NUMBER_START = r"(?<![0-9])(?<![0-9][,.])"

MONEY = re.compile(rf"(?:₹|(?<![A-Za-z])Rs\.?)[ \u00a0]?{_AMOUNT}|{_NUMBER_START}{_AMOUNT}[ \u00a0]?ଟଙ୍କା")
