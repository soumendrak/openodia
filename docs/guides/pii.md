# Find and mask personal identifiers

`pii` finds Indian mobile numbers, email addresses, URLs, Aadhaar numbers, PAN codes, PIN codes, calendar dates, and money amounts. It reads Odia digits and ASCII digits, and it runs offline. It does not find names, street addresses, or amounts without `₹`, `Rs`, or `ଟଙ୍କା`, so masked text can still identify a person.

`pii` needs a release newer than 0.1.14. On PyPI 0.1.14, `import openodia.pii` fails and `openodia pii` exits with code 2. `DATE` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["DATE"])` raises `ValueError` and `openodia pii --type DATE` exits 2. `MONEY` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["MONEY"])` raises `ValueError` and `openodia pii --type MONEY` exits 2. From a source checkout, `uv run python` can import it.

Every example on this page is run by the test suite.

## Find matches

`detect` returns one `PIIEntity` per match, in order. `start` and `end` are character offsets into the text you passed. Text that is not in NFC is also searched in its NFC form, and each match is mapped back to offsets in the text you passed, so a PAN followed by a decomposed accented letter is found. In text that is not in NFC, a match found in the NFC form whose last letter carries 32 or more combining marks also covers those marks.

```pycon
>>> from openodia import pii
>>> pii.detect("ରାମ ସୀତା ଘରକୁ ଯାଏ ।")
[]
>>> text = "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ଓ a@b.com"
>>> pii.detect(text)
[PIIEntity(type='PHONE', text='୯୮୭୬୫୪୩୨୧୦', start=7, end=17, confidence=0.9), PIIEntity(type='EMAIL', text='a@b.com', start=20, end=27, confidence=0.95)]
>>> pii.detect("ABCPE1234Fe\u0301")
[PIIEntity(type='PAN', text='ABCPE1234F', start=0, end=10, confidence=0.95)]
```

A 10-digit number that starts with 6, 7, 8, or 9 is a `PHONE`, including an order number that happens to have that shape. A PIN code is reported only after `PIN`, `Pincode`, or `ପିନ`.

```pycon
>>> pii.detect("PIN 751001")
[PIIEntity(type='PINCODE', text='751001', start=4, end=10, confidence=0.8)]
>>> pii.detect("751001")
[]
```

## Find dates

A `DATE` is a real calendar day from 1900 to 2099, day before month. A date with a month name in English or Odia has confidence 0.85. A date written only in digits, separated by `/`, `-` or `.`, has confidence 0.7, so `min_confidence=0.8` keeps only named dates. `31/02/2024`, a month of 13 and a date split by a line break are not found.

```pycon
>>> [entity.text for entity in pii.detect("ଜନ୍ମ ୧୫ ଜାନୁଆରୀ ୨୦୨୪, born May 4, 2024")]
['୧୫ ଜାନୁଆରୀ ୨୦୨୪', 'May 4, 2024']
>>> pii.mask("15/01/2024 ଓ 15 January 2024", min_confidence=0.8)
'15/01/2024 ଓ <DATE>'
>>> pii.detect("31/02/2024")
[]
```

## Find amounts

A `MONEY` amount is a number directly after `₹`, `Rs` or `Rs.`, or directly before `ଟଙ୍କା`. One space or no-break space can come between the amount and the sign or word. A number is digits. Two digit runs join into one number when up to three letters, `.`, `,`, hyphens, en dashes, em dashes or zero-width joiners sit between them, or when a dash with a space on one side or both sits between them. So `500-600 ଟଙ୍କା`, `₹5.5.5`, `₹1,,2` and `5a00 ଟଙ୍କା` are each one `MONEY` match. Digit runs with more than three such characters between them are two numbers: `5abcd00 ଟଙ୍କା` gives `5abcd<MONEY>`, and `₹5abcd00` gives `<MONEY>abcd00`. `Rs` is case-sensitive and must not follow a letter of any script or an Odia sign, so `ଅRs 500` and `éRs 500` hold no `MONEY`. A digit, `_` or `.` before `Rs` is allowed. A `MONEY` match has confidence 0.9. A word such as `lakh` after the digits is not part of the match. Letters before the number stay outside the match, so `x1 ଟଙ୍କା` gives `x<MONEY>`.

```pycon
>>> [entity.text for entity in pii.detect("₹1,50,000.50, Rs. 500 ଓ ୫୦୦ ଟଙ୍କା")]
['₹1,50,000.50', 'Rs. 500', '୫୦୦ ଟଙ୍କା']
>>> pii.mask("ମୁଁ ୫୦୦ ଟଙ୍କା ଦେଲି")
'ମୁଁ <MONEY> ଦେଲି'
>>> pii.detect("rs 500")
[]
```

## Mask matches

`mask` replaces each match with `<TYPE>`. With those tags, masking the result again changes nothing, unless the input chains more than 10 values that were glued together.

```pycon
>>> pii.mask(text)
'ମୋ ଫୋନ <PHONE> ଓ <EMAIL>'
>>> pii.mask(pii.mask(text))
'ମୋ ଫୋନ <PHONE> ଓ <EMAIL>'
>>> pii.mask(text, types=["EMAIL"])
'ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦ ଓ <EMAIL>'
```

`types` is a list of `PHONE`, `EMAIL`, `URL`, `AADHAAR`, `PAN`, `PINCODE`, `DATE`, and `MONEY`. A bare string raises `TypeError`.

```pycon
>>> pii.detect(text, types="EMAIL")
Traceback (most recent call last):
  ...
TypeError: types must be a list of PII type names, not a single string; wrap it in a list
```

## Drop a weak Aadhaar match

An Aadhaar-shaped number that passes the Verhoeff checksum has confidence 0.95. One that fails has confidence 0.5. `min_confidence` drops weaker matches before overlapping matches are merged.

```pycon
>>> pii.detect("234567890124")[0].confidence
0.95
>>> pii.detect("234567890125")[0].confidence
0.5
>>> pii.mask("234567890125", min_confidence=0.9)
'234567890125'
```

## Limits

Overlapping matches become one span. The type is the longest match. When the lengths are equal, the earlier of `EMAIL`, `URL`, `AADHAAR`, `PAN`, `PHONE`, `PINCODE`, `MONEY`, and `DATE` wins, so `mask` does not leave part of a detected value visible.

A `MONEY` match that overlaps a match of another type is dropped, so `MONEY` never changes the span or the type of another match. Only the types in `types` and the matches that reach `min_confidence` count. For example, `Rs 9876543210`, `234567890124ଟଙ୍କା`, `PIN 751001 ଟଙ୍କା`, `15-01-2024 ଟଙ୍କା`, `a@b.in.Rs 9876543210`, `www.x.in/Rs 9876543210` and `ABCPE1234F234567890124 ଟଙ୍କା` give no `MONEY` span: they give what they gave before `MONEY` existed.

`mask` repeats until the text stops changing, and it stops after 10 passes. After more than 10 glued values, the text it returns can still contain a raw value.

An email local part longer than 64 characters is not found. When that local part contains punctuation, only its last 64 characters may be masked. A local part that starts with Odia letters is masked from the first ASCII character, so the Odia letters stay visible.

`detect` and `mask` raise `ValueError` for an unknown type, or for a `min_confidence` outside 0 to 1.

On the command line, `openodia pii` does not look for `MONEY` unless you pass `--type MONEY`; repeat `--type` to search for other types too.

The pattern for each type is in [PII detection and masking](../index.md#pii-detection-and-masking). The command is in [Command line](cli.md). `openodia pii --json` includes the raw matched text. Use `--mask` when the output should hold only the masked text.

## Next

- [API reference](../api/pii.md) for the signatures.
- [Applications](../application.md) for name masking, which `pii` does not do.
