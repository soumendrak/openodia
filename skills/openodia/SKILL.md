---
name: openodia
description: Process Odia (ଓଡ଼ିଆ) text with the openodia command-line tool. Use when a task needs to tokenize, normalize, clean, translate, detect the language of, summarize, remove stopwords from, count words or n-grams in, generate names from, spell-check, or find and mask phone, email, URL, Aadhaar, PAN, PIN code, calendar dates and money amounts in, or stem and lemmatize Odia text, and you want machine-readable output.
---

# openodia

Run it without installing: `uvx openodia <subcommand> ...`, or `pip install openodia` and run `openodia`. Python 3.11+.

Subcommands: `tokenize`, `normalize`, `clean`, `translate`, `detect-language`, `name`, `summarize`, `remove-stopwords`, `ngrams`, `freq`, `spell`, `pii`.

Rules:

- Text is a literal argument, `-` for stdin, or a path with `--file`. Input is UTF-8.
- Add `--json` and parse stdout as one JSON document. Errors go to stderr and stdout stays empty. `--json` on every subcommand needs a release newer than 0.1.14; PyPI 0.1.14 has it on `detect-language` only.
- Exit codes: 0 success, 1 runtime error (`openodia: error: ...` on stderr), 2 usage error.
- `spell` is an offline dictionary check. `spell --json` corrects text (`{"text": string}`); `--suggest` returns `{"suggestions": [string]}` for one word; `--check` returns `{"correct": boolean}`. `--check` drops one trailing LF or CRLF from stdin or `--file`. It needs a release newer than 0.2.0: `openodia spell` exits 2 on 0.2.0, and `import openodia.spell` fails on 0.2.0.
- `pii` is rule-based and finds only phone, email, URL, Aadhaar, PAN, PIN code, calendar dates and money amounts after `₹` or `Rs` or before `ଟଙ୍କା`; it does not find names or addresses. `openodia pii` does not look for `MONEY` unless you pass `--type MONEY`; repeat `--type` to search for other types too. `pii` needs a release newer than 0.1.14: `openodia pii` exits 2 on 0.1.14 and `import openodia.pii` fails there. `DATE` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["DATE"])` raises `ValueError` and `openodia pii --type DATE` exits 2. `MONEY` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["MONEY"])` raises `ValueError` and `openodia pii --type MONEY` exits 2. Each entity's `text` is the raw value, so use `pii --mask --json` when the output must not contain PII.
- `translate` works offline only for English to Odia dictionary hits; other pairs need the network and can be rate limited.
- Stemming and lemmatization are not subcommands. `from openodia import morph`, then `morph.stem(word)` for the noun stem or verb root and `morph.lemma(word)` for the citation form, part of speech, and features. `openodia.morph` needs a release newer than 0.2.0: `from openodia import morph` fails on 0.2.0.

```console
$ openodia tokenize --json 'ରାମ ସୀତା ଘରକୁ ଯାଏ ।'
{"tokens": ["ରାମ", "ସୀତା", "ଘରକୁ", "ଯାଏ", "।"]}
$ printf 'ରାମ ସୀତା ଘରକୁ ଯାଏ ।' | openodia tokenize - --json
{"tokens": ["ରାମ", "ସୀତା", "ଘରକୁ", "ଯାଏ", "।"]}
$ printf 'ରାମ ସୀତା ଘରକୁ ଯାଏ ।\n' > input.txt
$ openodia detect-language --file input.txt --json
{"language": "odia", "confidence_score": 0.88}
$ openodia clean --odia-to-latin --json 'ଓଡ଼ିଶା  ୧୨୩'
{"text": "ଓଡ଼ିଶା 123"}
$ openodia translate --json 'good morning'
{"text": "ଶୁଭ ସକାଳ"}
$ openodia ngrams -n 2 --json 'ରାମ ସୀତା ଘରକୁ'
{"ngrams": [["ରାମ", "ସୀତା"], ["ସୀତା", "ଘରକୁ"]]}
$ openodia freq --top 2 --json 'ରାମ ସୀତା ରାମ'
{"counts": [{"token": "ରାମ", "count": 2}, {"token": "ସୀତା", "count": 1}]}
$ openodia spell --json 'ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତ'
{"text": "ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତି"}
```

JSON keys by subcommand: `tokenize` and `remove-stopwords` give `tokens` (`text` with `remove-stopwords --get-str`); `normalize`, `clean` and `translate` give `text`; `detect-language` gives `language` and `confidence_score` (`{}` for empty input); `name` gives `names`; `summarize` gives `summary`; `ngrams` gives `ngrams`; `freq` gives `counts`; `spell` gives `text` (`suggestions` with `--suggest`, `correct` with `--check`); `pii` gives `entities` (`text` with `--mask`). Full reference with every subcommand's example: [AGENTS.md](https://github.com/soumendrak/openodia/blob/main/AGENTS.md).
