"""Detect and mask Indian PII in Odia text: phone, email, URL, Aadhaar, PAN, PIN code, date and money amount.

Rule-based and offline: patterns, the Verhoeff checksum for Aadhaar and a calendar check for dates.
Person names, street addresses and amounts without ₹, Rs or ଟଙ୍କା are not detected, so masking
is not anonymisation.

Examples:
    >>> from openodia import pii
    >>> pii.mask("ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ।")
    'ମୋ ଫୋନ <PHONE> ।'
    >>> masked, store = pii.pseudonymize("ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ।")
    >>> masked
    'ମୋ ଫୋନ <PHONE_1> ।'
    >>> store.restore(masked)
    'ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ।'
"""

from openodia.pii._detect import detect
from openodia.pii._entity import PII_TYPES, PIIEntity, PIIType
from openodia.pii._mask import mask
from openodia.pii._pseudonymize import KeyStore, pseudonymize

__all__ = ["PII_TYPES", "KeyStore", "PIIEntity", "PIIType", "detect", "mask", "pseudonymize"]
