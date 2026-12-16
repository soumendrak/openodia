![image](cover-pic.png)

<h4 align="center">
  <a href="https://img.shields.io/badge/Python-3.11+-blue"><img alt="python 3.11+" src="https://img.shields.io/badge/Python-3.11+-blue"></a>
  <a href="https://github.com/soumendrak/openodia/actions/workflows/codecov.yml"><img alt="Code coverage" src="https://github.com/soumendrak/openodia/actions/workflows/codecov.yml/badge.svg"></a>
  <a href="https://github.com/soumendrak/openodia/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
  <a href="https://codecov.io/gh/soumendrak/openodia"><img alt="code coverage" src="https://codecov.io/gh/soumendrak/openodia/branch/main/graph/badge.svg?token=1TOQIKGDQ2"/></a>
  <a href="https://pepy.tech/project/openodia" alt="downloads"><img src="https://static.pepy.tech/personalized-badge/openodia?period=total&units=none&left_color=black&right_color=orange&left_text=Downloads"/></a>
</h4>

## About

- This documentation is about an open source Python programming language package built for Odia language.
- `openodia` is a Python package which contains various tools on Odia language.
- The short term goal of this package is to not make state-of-the-art methods, but to make tools which work.
- The documentation has been written to help you easily copy the code snippets and try out in your Python IDLE or iPython or Jupyter Notebook.

## Installation

- Set up the library from PyPI using the following command in your terminal or command prompt.
- Requires **Python 3.11 or higher**.
- The library is tested on Python 3.11, 3.12, 3.13, 3.14, and 3.15.
    
    ??? hint "Python Installation instruction"
        You can download Python from [Python official website](https://www.python.org/downloads/) and install on your system. 

### Using pip

```sh
pip install openodia
```

### Using uv (recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package installer and resolver.

```sh
# Install uv if you haven't already
pip install uv

# Install openodia
uv pip install openodia

# Or add to your project
uv add openodia
```

### From source

If you want to install from the source with latest changes:

```sh
git clone https://github.com/soumendrak/openodia.git
cd openodia
uv sync  # or: pip install -e .
```

## Features

The tools are available in Odia language. [Getting started](getting-started.md) is the short path. The [guides](guides/text-processing.md) are one task each, and the [API reference](api/text.md) is generated from the docstrings.

- [x] [Odia Alphabets](#odia-alphabets)
- [x] [Generate random Odia names](#odia-names)
- [x] [Detect Odia Language](#detect-odia-language)
- [x] [Word Tokenizer](#word-tokenizer)
- [x] [Remove stopwords](#remove-stopwords)
- [x] [Google Translate](#translation)
- [x] [Automatic extractive text summarization](#automatic-extractive-text-summarization)
- [x] [Add Dictionary corpus](#offline-dictionary)
- [x] [Unicode normalization & clean](#unicode-normalization)
- [x] [Corpus statistics](#corpus-statistics)
- [x] [Syllabifier (akshara)](#syllabifier)
- [x] [Phonetic matching](#phonetic-matching)
- [x] [Sandhi and compounds](#sandhi-and-compounds)
- [x] [Indic-to-Indic transliteration](#indic-transliteration)
- [x] [Romanisation](#romanisation)
- [x] [Phonetic typing](#phonetic-typing)
- [x] [Command-line interface](#command-line-interface)
- [x] [Translation cache configuration](#translation-cache)
- [x] [Numbers, dates, and currency in words](#numbers-and-words)
- [x] [Sentence segmenter](#sentence-segmenter)
- [x] [Odia spell checker](#odia-spell-checker)
- [x] [PII detection and masking](#pii-detection-and-masking)
- [x] [Legacy font conversion](#legacy-fonts)
- [x] [Subword tokens](#subword-tokens)
- [x] [Stemmer and lemmatizer](#stemmer-and-lemmatizer)


### :material-broom: Unicode normalization

- The same visible Odia string can be encoded in many byte sequences (e.g. precomposed vs decomposed nukta `ଡ଼`, stray ZWJ/ZWNJ from copy-paste, Latin digits mixed in with Odia).
- Normalize text before tokenizing, indexing, hashing, or comparing.

```python
from openodia import normalize, clean

# Pure Unicode normalization (NFC / NFD / NFKC / NFKD)
normalize("ଡ" + "଼")           # "ଡ଼"  (composed)
normalize("ଡ଼", form="NFD")    # "ଡ" + "଼"  (decomposed)

# Opinionated cleanup: NFC + strip ZWJ/ZWNJ + collapse whitespace
clean("  ନମ‌ସ୍କାର   ଓଡ଼ିଆ  ")
# "ନମସ୍କାର ଓଡ଼ିଆ"

# Optional digit conversion (off by default)
from openodia.text import CleanOptions
clean("ଆଜି 123 ବର୍ଷ", options=CleanOptions(latin_to_odia_digits=True))
# "ଆଜି ୧୨୩ ବର୍ଷ"

clean("ଆଜି ୧୨୩ ବର୍ଷ", options=CleanOptions(odia_to_latin_digits=True))
# "ଆଜି 123 ବର୍ଷ"
```

??? hint "`clean()` is idempotent"
    `clean(clean(x)) == clean(x)` always holds, so it is safe to apply repeatedly
    or sprinkle through a pipeline without compounding side-effects.


### :material-chart-bar: Corpus statistics

- N-grams, frequency distribution, collocations, and co-occurrence — pure-stdlib utilities for corpus exploration.
- All functions accept either a pre-tokenised `list[str]` or a raw string (auto-tokenised via `ud.word_tokenizer`).

```python
from openodia import FreqDist, ngrams, collocations, cooccurrence

tokens = "ରାମ ସୀତା ରାମ ଲକ୍ଷ୍ମଣ".split()

# N-grams (generator)
list(ngrams(tokens, 2))
# [('ରାମ', 'ସୀତା'), ('ସୀତା', 'ରାମ'), ('ରାମ', 'ଲକ୍ଷ୍ମଣ')]

# Frequency distribution — a Counter subclass with hapaxes / entropy / TTR.
fd = FreqDist(tokens)
fd.most_common(2)        # [('ରାମ', 2), ('ସୀତା', 1)]
fd.hapaxes()             # ['ସୀତା', 'ଲକ୍ଷ୍ମଣ']
fd.entropy()             # Shannon entropy (bits)
fd.ttr                   # type-token ratio

# PMI-scored bigram collocations.
collocations(tokens, top_k=5, min_count=1)
# [(('ରାମ', 'ଲକ୍ଷ୍ମଣ'), 1.0), ...]

# Co-occurrence within a window (symmetric by default).
cooccurrence(tokens, window=2)
# Counter({('ରାମ', 'ସୀତା'): 2, ...})
```

??? note "v1 scope"
    - `collocations` ships PMI scoring only. Log-likelihood and chi-square are easy follow-ups.
    - Plot helpers are intentionally out of scope to keep the base install free of matplotlib.

### :material-format-text-variant: Syllabifier

- Splits a word into **aksharas** (orthographic syllables) using the Odia Unicode block rules: independent vowels, consonant clusters joined by halant (`୍`), matras, modifiers, and nukta.
- Useful for TTS frontends, hyphenation/typography, character-level ML, and readability scoring.

```python
from openodia import syllable

syllable.split("ନମସ୍କାର")        # ['ନ', 'ମ', 'ସ୍କା', 'ର']
syllable.split("ଓଡ଼ିଆ")            # ['ଓ', 'ଡ଼ି', 'ଆ']
syllable.split("ବିଦ୍ୟାଳୟ")        # ['ବି', 'ଦ୍ୟା', 'ଳ', 'ୟ']

syllable.count("ବିଦ୍ୟାଳୟ")        # 4

syllable.hyphenate("ବିଦ୍ୟାଳୟ")    # 'ବି-ଦ୍ୟା-ଳ-ୟ'
syllable.hyphenate("ନମସ୍କାର ଓଡ଼ିଆ", separator="·")
# 'ନ·ମ·ସ୍କା·ର ଓ·ଡ଼ି·ଆ'
```

??? note "Round-trip property"
    `"".join(syllable.split(word)) == word` for any input — the splitter
    is a strict tokeniser, never modifying or normalising characters.

### :material-music-note: Phonetic matching

These are Odia-adapted variants, not classic Soundex or Metaphone.
Soundex preserves the first Odia letter, including a leading vowel, and
pads or truncates to four characters. Both encoders normalize NFC.
Vowels and matras reset duplicate suppression; halant, nukta and zero-width
joiners do not. For example, `ପାପା` gives Soundex `ପ600` and Metaphone `ପପ`.
Nonempty input with no Odia letters raises `ValueError`, including Latin-only
input, and `soundex()`/`metaphone()` raise `TypeError` for a non-str such as
`None`. In mixed input, non-Odia characters emit nothing but reset duplicate
suppression, like vowels. Empty input produces empty keys. `similarity()`
does not raise for non-Odia input: it returns 0.0 when either side is `None`
or has no Odia letters (Latin or whitespace-only), and `similarity("", "")`
is 0.0. Any other type (`int`, `bytes`, `list`) raises `TypeError`. It
assigns 0.5 to Soundex equality and 0.5 to normalized Metaphone edit
similarity.

- Two encoders for finding spelling variants of the same name / word:
  - **Soundex** — fixed 4-character code based on place-of-articulation groups.
  - **Metaphone** — variable-length consonant skeleton, aspirated/voiced pairs collapsed.
- A `similarity()` score that combines both into a single `[0, 1]` value.

```python
from openodia import phonetic

phonetic.soundex("ସୋମେନ୍ଦ୍ର")             # 'ସ657'  (4 chars)
phonetic.soundex("ସୋମେନ୍ଦ୍ର") == phonetic.soundex("ସୌମେନ୍ଦ୍ର")  # True

phonetic.metaphone("ସୋମେନ୍ଦ୍ର")           # 'ସପତର'

phonetic.similarity("ସୋମେନ୍ଦ୍ର", "ସୌମେନ୍ଦ୍ର")   # 1.0
phonetic.similarity("ସୀତା", "ବିଜୟ")             # ~ 0.0
```

??? note "When to use which"
    Soundex maximises recall (more collisions, broader match). Metaphone
    is finer-grained. `similarity()` averages them so the score behaves
    well as a sortable threshold for fuzzy-match queries.

### :material-alphabetical: Stemmer and lemmatizer

`stem` is the fast suffix stripper for search. `lemma` returns the dictionary
form and the grammatical features of that reading. A verb stem is the root;
the lemma form is the infinitive. `openodia.morph` needs a release newer than 0.2.0: `from openodia import morph` fails on 0.2.0.
Pass one token. The cited ending list is
`morph.suffixes()`.

```python
from openodia import morph

morph.stem("ଘରଗୁଡ଼ିକର")  # ଘର
morph.stem("ଆସୁଥିଲେ")      # ଆସ
got = morph.lemma("ଆସୁଥିଲେ")
got.form                 # ଆସିବା
got.pos                  # VERB
got.features.tense       # past
```

### :material-call-split: Sandhi and compounds

- Splits a compound into the words sandhi joined, and joins those parts back.
- A known lemma, or a word that does not split into two known words, is returned unchanged.
- `openodia.sandhi` needs a release newer than 0.1.14: `import openodia.sandhi` fails on 0.1.14.
- `split` and `join` NFC-normalize. For a compound the splitter accepts, `join(split(word))` equals the NFC form of the word.

```python
from openodia import sandhi

sandhi.split("ବିଦ୍ୟାଳୟ")        # ["ବିଦ୍ୟା", "ଆଳୟ"]
sandhi.split("ସୂର୍ଯ୍ୟୋଦୟ")      # ["ସୂର୍ଯ୍ୟ", "ଉଦୟ"]
sandhi.split("ରାଜ୍ୟପାଳ")        # ["ରାଜ୍ୟ", "ପାଳ"]
sandhi.split("ରାମ")             # ["ରାମ"]
sandhi.join(["ବିଦ୍ୟା", "ଆଳୟ"])   # "ବିଦ୍ୟାଳୟ"
```

### :material-translate-variant: Indic transliteration

- Script-only transliteration between Brahmic Indic scripts: **Devanagari**, **Bengali / Assamese**, **Gurmukhi**, **Gujarati**, **Odia**, **Tamil**, **Telugu**, **Kannada**, **Malayalam**.
- Deterministic, no external dependencies. Each character is mapped by its Unicode identity (e.g. `DEVANAGARI LETTER KA` → `ORIYA LETTER KA`), with short/long e/o aligned across north and south scripts. Chillus and khanda ta expand to consonant + virama. A composition-excluded nukta letter is consonant + nukta when the target has those parts, except Gurmukhi flap RRA and a target LLA, SHA, or YYA, which stay one letter. Characters with no counterpart are kept unchanged. Odia WA (`ୱ`) has no letter in the other scripts, so it stays and round-trips. Bengali has no VA and writes it as BA, so VA does not round-trip through Bengali.
- Useful for cross-script reading, ML corpus alignment, and name normalisation across regions.

```python
from openodia import indic

indic.transliterate("ଓଡ଼ିଆ", from_script="odia", to_script="devanagari")
# 'ओड़िआ'

indic.transliterate("नमस्ते", from_script="devanagari", to_script="odia")
# 'ନମସ୍ତେ'

indic.SCRIPTS  # ('devanagari', 'bengali', 'assamese', 'gurmukhi', 'gujarati', 'odia', 'tamil', 'telugu', 'kannada', 'malayalam')
```

??? note "Tamil caveat"
    Tamil's encoding has only one consonant per articulation group.
    Devanagari/Odia aspirated or voiced consonants have no Tamil letter, so
    they are kept in the source script rather than silently collapsed.
    Characters are mapped by Unicode identity, not by block offset: Malayalam
    chillus become consonant + virama, and shared marks such as the danda
    (`।`) are kept.

### :material-alphabetical-variant: Romanisation

- Three schemes — pick by use case:
  - **ISO 15919** — academic / library transliteration, reversible, uses diacritics.
  - **Hunterian** — Govt-of-India transliteration, ASCII, lossy (no diacritics).
  - **ITRANS** — ASCII spellings for every letter and sign in its tables, keyboard-friendly, reversible.

```python
from openodia import roman

roman.to_roman("ଓଡ଼ିଆ", "ISO15919")   # 'ōṛiā'
roman.to_roman("ଓଡ଼ିଆ", "Hunterian")  # 'oria'
roman.to_roman("ଓଡ଼ିଆ", "ITRANS")     # 'o.DiA'

roman.from_roman("namaskara", "Hunterian")  # 'ନମସ୍କର' (best-effort: Hunterian drops ā)
```

#### Phonetic typing

`openodia.roman` needs a release newer than 0.1.14. `roman.type_odia` needs a release newer than 0.2.0: it raises `AttributeError` on 0.2.0. `roman.type_odia` turns Roman typing into Odia, offline, without an IME.
Each ASCII word is the bundled-dictionary word with that folded Hunterian
spelling, and the more common gloss wins when several words share it.
Spaces and punctuation are left where they were. `from_roman("namaskara", "Hunterian")`
is still `ନମସ୍କର`; typing is a different call, and it is not `openodia.phonetic`.

```python
roman.type_odia("namaskara")                 # 'ନମସ୍କାର'
roman.type_odia("odisha bhasha")             # 'ଓଡ଼ିଶା ଭାଷା'
roman.type_odia("ki bhabare achanti")        # 'କି ଭାବରେ ଅଛନ୍ତି'
roman.type_odia("ki", candidates=True)       # ['କି', 'କୀ']
```

??? note "Round-trip"
    The nukta `଼` has no precomposed form after most consonants, so it gets its own
    mark: `·` (U+00B7) in ISO 15919 and `` ` `` in ITRANS (`ଖୋଜ଼` gives `khōj·a` and
    ``khoj`a``). Hunterian drops it (`khoja`). `ଡ଼` and `ଢ଼` keep their own
    letters in all three schemes: `ṛ`/`ṛh` in ISO 15919, `.D`/`.Dh` in ITRANS,
    and `r`/`rh` in Hunterian (where plain `ଡ` and `ଢ` give `d`/`dh`).
    `from_roman` reads each scheme's mark back as the nukta, so
    `reversible=True` quotes a literal `·` (ISO 15919) or `` ` `` (ITRANS).

    By default, non-Odia text comes back exactly as given
    (`to_roman("file_name ନମସ୍କାର", "ITRANS")` keeps `file_name`).
    In `ISO15919` and `ITRANS`, `from_roman(to_roman(text, scheme, reversible=True),
    scheme)` gives back `text` with each run of Odia characters (U+0B00-U+0B7F) in NFC
    and all other characters unchanged. NFC Odia therefore comes back with the same code
    points, including vowel signs, viramas and nuktas that follow no consonant or follow
    ZWJ/ZWNJ.
    In all three schemes, each run of Odia characters (U+0B00-U+0B7F) in the output of
    `from_roman` is in NFC, including Odia passed through or quoted in the input, so
    U+0B5C gives U+0B21 U+0B3C. Non-Odia characters that `from_roman` does not decode
    are left as given, except that `ISO15919` applies NFC to its input outside quotes.
    `Hunterian` is intentionally lossy; decoding is best-effort.
    Hunterian `from_roman` decodes no Roman spelling as anusvara, candrabindu or visarga: an `n` or `h` that is not part of a longer letter such as `ng` or `kh` decodes as the consonant `ନ` or `ହ`. Odia `ଂ`, `ଁ` and `ଃ` in the input pass through.
    For example, `jesan` gives `ଜେସନ୍` and `anka` gives `ଅନ୍କ`; use `ISO15919` or
    `ITRANS` to keep anusvara and visarga. Where two tokens would otherwise merge, a boundary mark is
    written (`ka:i` for `କଇ` in ISO 15919, `ka_i` in ITRANS). The same mark
    after a consonant means a halant before a vowel (`k:a` for `କ୍ଅ`).

    `Hunterian` and `ITRANS` write the Odia digits `୦`-`୯` as ASCII `0`-`9`
    (`to_roman("୨୦୨୬", "ITRANS")` gives `2026`); `from_roman` keeps ASCII
    digits as they are. `ISO15919` keeps the Odia digits, and so does `ITRANS` with
    `reversible=True`, because an ASCII digit could not be told from a literal one.
    `Hunterian` ignores `reversible` and still writes ASCII digits
    (`to_roman("୨୦୨୬", "Hunterian", reversible=True)` gives `2026`).

    For text that contains anything other than Odia, pass `reversible=True`:
    a literal `:` (ISO) or `_` (ITRANS) is doubled, and a non-Odia run that
    could be read as Roman letters (or that has a character with a nonzero
    canonical combining class, `unicodedata.combining(c) != 0`) is quoted
    and kept verbatim by `from_roman` (`roman.to_roman("କi",
    reversible=True)` gives `ka:{i:}`). A vowel sign or virama that follows no
    consonant is passed through like non-Odia text and quoted by the same rule:
    a virama has a nonzero canonical combining class, so it is quoted
    (`to_roman("ଅ୍", reversible=True)` gives `a:{୍:}`); a vowel sign has
    combining class 0 and is written as itself
    (`to_roman("ଓା", reversible=True)` gives `ōା`) unless its run is quoted
    (`to_roman("୍ା", reversible=True)` gives `:{୍ା:}`).

    The avagraha `ଽ` is written `’` in ISO 15919, `'` in Hunterian and `.a` in
    ITRANS. `from_roman` in ITRANS also reads the common spellings `aa`, `ii`,
    `uu`, `R^i`, `R^I`, `L^i` and `L^I`; `to_roman` keeps writing `A`, `I`,
    `U` and `RRi`. `from_roman` in Hunterian reads `ri` and `li` as consonant
    plus vowel sign (`oria` gives `ଓରିଅ`), not as the vocalic `ଋ` or `ଌ`.

### :material-console: Command-line interface

- Installing the package adds an `openodia` command. Each subcommand wraps a function from the library so they're scriptable from any shell.
- Add `--json` to a subcommand for one machine-readable JSON document on stdout. This needs a release newer than 0.1.14: PyPI 0.1.14 has `--json` on `detect-language` only, and other subcommands exit with code 2 there. See [AGENTS.md](https://github.com/soumendrak/openodia/blob/main/AGENTS.md) for the JSON shapes and exit codes, and [llms.txt](llms.txt) for an index aimed at AI agents.
- Pass `-` as the text argument to read from stdin. Pass `--file` to read the text argument from a UTF-8 file; without it, an argument is always literal text, even if it matches a file name.

```sh
openodia --help

# Tokenisation
openodia tokenize "ରାମ ଓ ସୀତା ଆସୁଛନ୍ତି"
openodia tokenize --file input.txt --sentences

# Normalisation / cleanup
openodia normalize --file input.txt --form NFC
openodia clean "  ନମ‌ସ୍କାର  ଓଡ଼ିଆ  " --latin-to-odia

# Translation
openodia translate "ନମସ୍କାର!ଭଲ ଲାଗୁଛି?" --from or --to en
echo "hello! feeling good?" | openodia translate - --from en --to or

# Language detection
openodia detect-language "ନମସ୍କାର" --json

# Random Odia names
openodia name --kind first --count 5

# Extractive summary
openodia summarize --file article.txt --threshold 3

# Find or mask phone, email, URL, Aadhaar, PAN, PIN code, date, money
openodia pii "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦" --mask

# Stopword removal + corpus stats
openodia remove-stopwords "ରାମ ଓ ସୀତା"
openodia ngrams "ରାମ ସୀତା ଲକ୍ଷ୍ମଣ" -n 2
openodia freq --file corpus.txt --top 20
```

### :material-database-cog: Translation cache

- Translations are memoised in an LRU. Defaults to 10,000 entries in memory.
- The cache is thread-safe, so sync and async translation can share it.
- Resize the cache, plug in a persistent disk backend, or inspect hit/miss counters.
- Environment variables `OPENODIA_CACHE_MAX_SIZE` and `OPENODIA_CACHE_DISK` set defaults at process start.

```python
from openodia import cache

cache.stats()
# {'hits': 0, 'misses': 0, 'size': 0, 'max_size': 10000, 'disk_size': 0}

# Resize the in-memory LRU.
cache.configure(max_size=50_000)

# Persist across runs (requires the [cache] extra: pip install openodia[cache]).
cache.configure(max_size=50_000, disk_path="~/.cache/openodia/translate")

cache.clear()
```

??? note "Disk persistence is opt-in"
    Disk persistence is gated behind the `[cache]` extra, which pulls in
    [`diskcache`](https://pypi.org/project/diskcache/). Calling
    `cache.configure(disk_path=...)` without the extra raises a clear
    `ImportError`. The base install has no new dependency.
### :material-numeric: Numbers and words

- Convert between integers and Odia words, in both **Indian** (lakh / crore) and **short** (million / billion / trillion) numbering scales.
- Verbalise dates, currency amounts, and ordinals.
- Bidirectional Odia ↔ ASCII digit conversion.

```python
from openodia import numbers

# Cardinal numbers
numbers.to_words(1234)
# 'ଏକ ହଜାର ଦୁଇ ଶହ ଚଉତିରିଶ'

numbers.to_words(12_34_567)            # Indian: lakh / crore
# 'ବାର ଲକ୍ଷ ଚଉତିରିଶ ହଜାର ପାଞ୍ଚ ଶହ ସତଷଠି'

numbers.to_words(1_000_000, scale="short")
# 'ଏକ ମିଲିୟନ'

numbers.to_words(-100)
# 'ଋଣାତ୍ମକ ଏକ ଶହ'

# Reverse direction
numbers.from_words("ଏକ ହଜାର ଦୁଇ ଶହ ଚଉତିରିଶ")  # 1234

# Ordinals (1..10 irregular, 11+ uses 'ତମ' suffix)
numbers.to_ordinal(3)          # 'ତୃତୀୟ'
numbers.to_ordinal(11)         # 'ଏଗାରତମ'

# Currency
numbers.to_words_currency(1500.50)
# 'ଏକ ହଜାର ପାଞ୍ଚ ଶହ ଟଙ୍କା ପଚାଶ ପଇସା'

# Date verbalisation
from datetime import date
numbers.to_words_date(date(2026, 5, 27))
# '<day ordinal> ମଇ, ଦୁଇ ହଜାର ଛବିଶ'

# Digit conversion
numbers.ascii_to_odia("2026")   # '୨୦୨୬'
numbers.odia_to_ascii("୨୦୨୬")   # '2026'
```

??? note "Number words 0..99"
    The Odia counting table below 100 lives at `openodia/numbers/_tables.py`
    as a single tuple of length 100. Native-speaker corrections land there
    and are picked up by every API in this module automatically.

### :material-call-split: Sentence segmenter

- Splits text into sentences on Odia (`।`, `॥`) and Latin (`.`, `?`, `!`, `…`) terminators.
- Decimal numbers (`୨.୫`, `2.5`) and common abbreviations (`ଡଃ`, `Dr.`, `e.g.`) do **not** trigger a split.
- Each sentence keeps its terminator by default.

```python
from openodia import sentences

sentences("ଆଜି ୨.୫ କୋଟି। ଆଗକୁ କଣ? ଭଲ ଦିନ!")
# ['ଆଜି ୨.୫ କୋଟି।', 'ଆଗକୁ କଣ?', 'ଭଲ ଦିନ!']

sentences("ଡଃ ସୁନୀତା ଆସିଲେ। ସେ କଲେଜରେ ପଢ଼ାନ୍ତି।")
# ['ଡଃ ସୁନୀତା ଆସିଲେ।', 'ସେ କଲେଜରେ ପଢ଼ାନ୍ତି।']

# Strict mode: only Odia terminators trigger splits.
sentences("Hi. ତୁମେ କେମିତି।", mode="strict")
# ['Hi. ତୁମେ କେମିତି।']

# Strip terminators
sentences("Hello. World!", keep_terminators=False)
# ['Hello', 'World']
```

??? hint "Extending the abbreviations list"
    `openodia.segment.ABBREVIATIONS` is a public tuple. Project-specific
    vocabulary (e.g. trade names, place abbreviations) can be added by
    extending it in a wrapper module.

??? note "`ud.sentence_tokenizer` and `sentences()` differ"
    `ud.sentence_tokenizer` splits on `।`, `॥`, `?` and `!` only.
    `openodia.sentences()` also splits on `.` and `…` and knows Odia
    abbreviations. `summarize` and `tokenize --sentences` use the former.

### :material-spellcheck: Odia spell checker

- `openodia.spell` checks a word, suggests dictionary corrections, and rewrites text. It is offline and adds no dependency. It needs a release newer than 0.2.0: `openodia spell` exits 2 on 0.2.0, and `import openodia.spell` fails on 0.2.0.
- A suggestion is a dictionary word within akshara edit distance 2, closest first. Among words at the same akshara distance, each letter closer counts as much as appearing about 3.2 times as often in the offline dictionary. Replacing an akshara by one that differs in more than one part (`ତା` by `ମି`) or that has a different number of consonants (`ସ` by `ସ୍ୱ`, `ସ୍ୱ` by `ଟ୍`) counts as much as appearing about 34 times less often than a one-part change (`ତା` by `ତି`). Letters are NFC code points, so a vowel sign such as `ୌ` is one letter. `correct_text` keeps whitespace, punctuation, digits and non-Odia text, and leaves a word unchanged when nothing is within distance 2.

```python
from openodia import spell

spell.is_correct("ନମସ୍କାର")
spell.suggest("ନମସ୍କର", top_k=5)
spell.correct_text("ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତ")
```

```sh
openodia spell "ସେ ଆମ ଘରକୁ ଆସୁଛନ୍ତ"
openodia spell --suggest --top 1 "ନମସ୍କର"
```

### :material-shield-account: PII detection and masking

- `openodia.pii` finds and masks personal identifiers in Odia text with patterns and one checksum. It is offline and adds no dependency. It needs a release newer than 0.1.14: `openodia pii` exits 2 on 0.1.14 and `import openodia.pii` fails there. `DATE` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["DATE"])` raises `ValueError` and `openodia pii --type DATE` exits 2. `MONEY` needs a release newer than 0.2.0: on 0.2.0, `pii.detect(text, types=["MONEY"])` raises `ValueError` and `openodia pii --type MONEY` exits 2.
- Odia digits (`୦`-`୯`) and ASCII digits are both recognised. Offsets in the result count characters of your original text. On the command line they count the text it read: `--file` drops a leading BOM and turns CRLF and a lone CR into LF. `-` (stdin) drops a leading BOM only and keeps any `\r`: a Linux or macOS pipe delivers `\r\n` unchanged, so offsets from `-` can differ from `--file` by one per line break.
- Matches that overlap merge into one span typed by the longest match, so for every detected value no part of it stays visible; see the limits below. A tie goes to the earlier of `EMAIL`, `URL`, `AADHAAR`, `PAN`, `PHONE`, `PINCODE`, `MONEY`, `DATE`. A `MONEY` match that overlaps a match of another type is dropped, so `MONEY` never changes the span or the type of another match. Only the types in `types` and the matches that reach `min_confidence` count. `min_confidence` is applied before merging.
- `openodia pii` does not look for `MONEY` unless you pass `--type MONEY`; repeat `--type` to search for other types too.
- `openodia pii --json` puts the raw matched `text` in every entity, so it contains the PII. Use `--mask --json` for output that holds only the masked text.

```python
from openodia import pii

text = "ମୋ ଫୋନ ୯୮୭୬୫୪୩୨୧୦, ମେଲ a@b.com, ଆଧାର ୨୩୪୫ ୬୭୮୯ ୦୧୨୪, PIN ୭୫୧୦୦୧"
pii.detect(text)
# [PIIEntity(type='PHONE', text='୯୮୭୬୫୪୩୨୧୦', start=7, end=17, confidence=0.9), ...]
pii.mask(text)
# 'ମୋ ଫୋନ <PHONE>, ମେଲ <EMAIL>, ଆଧାର <AADHAAR>, PIN <PINCODE>'
pii.mask(text, types=["EMAIL"], placeholder=lambda entity: "***")
pii.detect(text, min_confidence=0.9)
masked, store = pii.pseudonymize(text)
# 'ମୋ ଫୋନ <PHONE_1>, ମେଲ <EMAIL_1>, ଆଧାର <AADHAAR_1>, PIN <PINCODE_1>'
store.restore(masked) == text
# True
```

| Type | What it matches | Confidence |
| --- | --- | --- |
| `PHONE` | 10-digit Indian mobile starting 6-9, optional `+91`, `(+91)`, `0091`, `91` followed by a space or `-`, or `0`; optional space or `-` after the fifth digit | 0.9 |
| `EMAIL` | `local@domain.tld`; the local part is up to 64 characters of letters, digits and ``. _ % + - ! # $ & ' * / = ? ^ ` { | } ~`` (RFC 5322 atext), top-level domain of two or more letters. A longer local part is not found, and if it contains punctuation only its last 64 characters may be masked, so the earlier part stays visible; this is a deliberate limit left for a follow-up. A domain label over 63 characters is not matched: if it is the first label the whole address stays visible (`a@` + 64 `b` + `.com` is unchanged), and a later one leaves a tail (`a@x.` + 64 `b` + `.com` gives `<EMAIL>b.com`). A local part that starts with non-ASCII letters, such as `ଅଭିa@x.com`, is masked only from the first ASCII character, so `ଅଭି` stays visible | 0.95 |
| `URL` | `http://`, `https://` or `www.` in any letter case, so `HTTPS://` and `WWW.` are found (not glued to a letter, digit, `@`, `.` or `-` before it) up to whitespace; an apostrophe inside the URL is part of it (`https://x.com/O'Connor?token=s` is one `<URL>`), but one that closes a quoted URL is left out unless a URL character follows it (`'https://a.com/x'+p`, `'https://a.com/x'/y` and `'https://a.com/x'9876543210` are masked to the end, which only over-masks), and so is one that ends the URL or comes before `. , ; : ! ? ) ]`; trailing `. , ; : ! ? ) ]` and `।` are left out | 0.9 |
| `AADHAAR` | 12 digits starting 2-9, contiguous or grouped 4-4-4 by one space or `-`. 0.95 when the Verhoeff checksum passes, 0.5 when it fails | 0.95 / 0.5 |
| `PAN` | `AAAPA1234A`: uppercase, fourth letter one of `PCHFATBLJG` | 0.95 |
| `PINCODE` | 6 digits, first 1-9, directly after `PIN`, `Pincode`, `PIN code` or `ପିନ` | 0.8 |
| `DATE` | A real calendar day from 1900 to 2099. Named: `D Month YYYY` or `Month D, YYYY` with an English or Odia month name (`15 January 2024`, `15th Jan. 2024`, `May 4, 2024`, `୧୫ ଜାନୁଆରୀ ୨୦୨୪`), confidence 0.85. Digits only, day-month-year with `/`, `-` or `.` (`15/01/2024`, `5.1.2024`), confidence 0.7. `31/02/2024`, month 13, years outside that range and a date split by a line break are not found | 0.85 / 0.7 |
| `MONEY` | A number directly after `₹`, `Rs` or `Rs.` (`₹1,50,000.50`, `Rs. 500`), or directly before `ଟଙ୍କା` (`୫୦୦ ଟଙ୍କା`, `500-600 ଟଙ୍କା`). Digit runs join into one number across up to three letters, `.`, `,`, dashes or zero-width joiners. One space or no-break space can come between the number and the sign or word. `Rs` is case-sensitive and must not follow a letter of any script or an Odia sign | 0.9 |

The wider local-part class can mask more than the address: leading delimiters can be swallowed, so `key=val@host.com`, `?q=a@b.com`, `path/to/a@c.com` and `price$5@x.com` lose their prefix, `` `a@b.com` ``, `'a@b.com'` and `**a@b.com**` swallow only the leading delimiter, `ssh://git@host.com` loses `//` (`ssh://git@host` has no top-level domain and stays unchanged), and `www.x.com/a@b.com` becomes `<EMAIL>` instead of `<URL>`; nothing leaks.

Confidence ranks how specific a pattern is; it is not a probability.

??? warning "What it does not catch"
    - **Names**, nicknames and addresses. A masked text can still identify a person, so this is not anonymisation.
    - Dates outside the `DATE` shapes, such as `15 January` with no year or `01/13/2024` month first, amounts without `₹`, `Rs` or `ଟଙ୍କା` next to them, amount words such as `lakh` after the digits, bank account and card numbers, landline numbers, passport and voter IDs.
    - Lowercase PAN, Aadhaar written with other separators or split by line breaks, and a PIN code with no `PIN` or `ପିନ` before it.
    - Aadhaar numbers starting with 0 or 1, which UIDAI does not issue.
    - A bare domain with no `http(s)://` or `www.`, an email whose local part is over 64 characters (see the `EMAIL` row), and digits of other scripts such as Devanagari.
    - **False positives**: a 10-digit number starting 6-9 (an order or account number) is reported as `PHONE` even if nobody owns it, a 12-digit number starting 2-9 as `AADHAAR` at confidence 0.5, and a PAN-shaped code as `PAN`, and a real calendar date that is not personal (including `1.2.2024`) as `DATE`. Filter with `types` and `min_confidence`.
    - A bare `91` before a mobile number is taken as its country code only when a space or `-` follows it.

- `mask` repeats detection and replacement until nothing changes, at most 10 passes, because masking a value can expose one that was glued to it, such as a PAN written right before a URL. With the default `<TYPE>` tags, masking its own output therefore changes nothing, unless the input chains more than 10 glued values. Past that, the text `mask` returns can still contain raw PII, so do not rely on it for input like that. A custom `placeholder` receives entities from the later passes too, with offsets into the partly masked text, and one that returns PII-shaped text, for example one that keeps the last four digits, can keep the loop running to its limit.
- `detect` and `mask` raise `TypeError` for a `text` that is not a `str` or `types` given as a bare string, and `ValueError` for an unknown type or a `min_confidence` outside 0 to 1.
- `mask` is one-way. `pseudonymize` writes numbered placeholders such as `<PHONE_1>` and returns a `KeyStore`, and `KeyStore.restore` puts the values back. The store holds the raw values, so keep it as private as the original text. `pii.pseudonymize` and `pii.KeyStore` need a release newer than 0.2.0: they raise `AttributeError` on 0.2.0.

### :material-format-letter-case: Odia alphabets 

- To get the Odia alphabets use the `alphabet` module

```python
from openodia import alphabet
alphabet.all_letters
'''
['ଁ', 'ଂ', 'ଃ', 'ଅ', 'ଆ', 'ଇ', 'ଈ', 'ଉ', 'ଊ', 'ଋ', 'ଌ', 'ଏ', 'ଐ', 'ଓ', 'ଔ', 
 'କ', 'ଖ', 'ଗ', 'ଘ', 'ଙ', 
 'ଚ', 'ଛ', 'ଜ', 'ଝ', 'ଞ', 
 'ଟ', 'ଠ', 'ଡ', 'ଢ', 'ଣ', 
 'ତ', 'ଥ', 'ଦ', 'ଧ', 'ନ', 
 'ପ', 'ଫ', 'ବ', 'ଭ', 'ମ', 
 'ଯ', 'ର', 'ଲ', 'ଳ', 'ଵ', 'ଶ', 'ଷ', 'ସ', 'ହ', 
 'ଡ଼', 'ଢ଼', 'ୟ', 'ୠ', 'ୡ', 
 '଼', 'ଽ', 'ା', 'ି', 'ୀ', 'ୁ', 'ୂ', 
 'ୃ', 'ୄ', 'େ', 'ୈ', 'ୋ', 'ୌ', '୍', 'ୖ', 'ୗ', 
 'ୢ', 'ୣ', '୦', '୧', '୨', '୩', '୪', '୫', '୬', '୭', '୮', '୯', 
 '୰', 'ୱ', '୲']
'''

alphabet.consonants
'''
['କ', 'ଖ', 'ଗ', 'ଘ', 'ଙ', 
 'ଚ', 'ଛ', 'ଜ', 'ଝ', 'ଞ', 
 'ଟ', 'ଠ', 'ଡ', 'ଢ', 'ଣ', 
 'ତ', 'ଥ', 'ଦ', 'ଧ', 'ନ', 
 'ପ', 'ଫ', 'ବ', 'ଭ', 'ମ', 
 'ଯ', 'ର', 'ଲ', 'ଳ', 'ଵ', 
 'ଶ', 'ଷ', 'ସ', 'ହ']
'''

alphabet.vowels

'''
['ଅ', 'ଆ', 'ଇ', 'ଈ', 'ଉ', 'ଊ', 'ଋ', 'ଌ', 'ଏ', 'ଐ', 'ଓ', 'ଔ']
'''

alphabet.numbers
'''
['୦', '୧', '୨', '୩', '୪', '୫', '୬', '୭', '୮', '୯']
'''

alphabet.matras
'''
['ଁ', 'ଂ', 'ଃ', '଼', 'ଽ', 'ା', 'ି', 'ୀ', 'ୁ', 'ୂ', 
 'ୃ', 'ୄ', 'େ', 'ୈ', 'ୋ', 'ୌ', '୍', 'ୖ', 'ୗ', '୰', 'ୱ', '୲']
'''
```

### :people_holding_hands_tone1: Odia names

- You can generate Odia names using the `name` module with the following syntax:

```python
from openodia import name
name.generate_names()
'''
['ଯଦୁମଣୀ ମାଢ଼ୀ', 'ବାସନ୍ତି ବ୍ରହ୍ମା', 'ପ୍ରବୀଣ ସିଂହ ମୁକ୍କିମ', 'ବୃନ୍ଦାବନ ଧଳ', 'ଅଶ୍ୱିନୀ କିଶୋର ଜଗଦେବ', 
 'ଶ୍ରୀଯୁକ୍ତ ଇରାଶିଷ ସେଠୀ', 'କୁମାରୀ ସୁମନ ସିଂଦେଓ', 'ସଲିଲ ଅଲ୍ଲୀ ଛତ୍ରିଆ', 'ଦିବାକରନାଥ ରାଧାରାଣୀ ଆଚାର୍ଯ୍ୟ', 'ଦୁର୍ଗା ସୁନ୍ଦରସୁର୍ଯ୍ୟା ପୁଟୀ']
'''

```
- By default, it will return ten randomly generated names. 
- If you want, you can generate more names by providing the number of names needed in the first argument.

```python
from openodia import name
name.generate_names(20)
'''
['ସାବିତ୍ରୀ ଧଳ', 'ଶ୍ରୀଯୁକ୍ତ ଉତ୍କଳ ପାଳ', 'ଯଦୁମଣି ସୁବାହୁ', 'ପ୍ରେମଲତା ପମ', 'ଗୁରୁ ପୃଷ୍ଟି', 
 'ଗୀତା ଦାସବର୍ମା', 'କୁମାରୀ ଦୁର୍ଗା ବ୍ରହ୍ମା', 'କୁମାରୀ ପୁପୁଲ ହେମ୍ବ୍ରମ', 'ମକର ସାଇ', 'ଲକ୍ଷ୍ମୀକାନ୍ତ ନନ୍ଦି', 
 'ଶ୍ରୀ ଦୀନବନ୍ଧୁ ଲୋକ', 'କୁମାରୀ ଜିନା ଗଜପତି', 'ମୃଣାଳ ଭୂଷଣ ଛତ୍ରିଆ', 'ସୁଧାଂଶୁମାଳିନୀ ସିଂହ ସାଲୁଜା', 'ସୁଧାଂଶୁମାଳିନୀ ମହାନନ୍ଦ', 
 'ସୁମନୀ ନାଥ', 'କୁମାରୀ ନୀତୁ ହିକ୍କା', 'ଶ୍ରୀମତୀ ଲୀଳା କାଡାମ୍', 'ସନାତନ କୁଅଁର', 'କୁମାରୀ କବି ଦାସନାୟକ']
'''

```
- In addition to this, you can create specific name parts like prefix, first name, middle name, surname, etc.
- By default you will get ten names. However, to get more number of results you can specify the number of names in the first argument.

```python
from openodia import name
name.generate_firstnames()
'''
['ଅନିରୁଦ୍ଧ', 'ଦେବରାଜ', 'ଆଶ୍ରିତ', 'ବଦ୍ରି', 'ସଦାଶିବ', 
 'ପ୍ରଦିପ୍ତ', 'ଧୃବ', 'ଶ୍ରୀନାଥ', 'ସ୍ନିତି', 'ପ୍ରକୃତି']
'''

name.generate_prefixes()
'''
['ଶ୍ରୀଯୁକ୍ତ', 'ଶ୍ରୀମତୀ', 'କୁମାରୀ', 'ଶ୍ରୀମାନ', 'ସୁଶ୍ରୀ', 'ଶ୍ରୀ']
'''

name.generate_middlenames()
'''
['ଲେଖା', 'ଶ୍ରୀ', 'ମାଧବ', 'କେତନ', 'ଯୋଶେଫ୍', 
 'କେଶରୀ', 'ଭୂଷଣ', 'ରାଧାରାଣୀ', 'ମାନସିଂହ', 'କିଶୋର']
'''

name.generate_surnames()
'''
['ପରିଜା', 'ରଣସିଂହ', 'ମହାପାତ୍ର', 'ରଥ', 'ମହନ୍ତ', 
 'ବେହେରା', 'ଦେଓ', 'ଧଳ', 'ଦିଆନ', 'ହିମିରିକା']
'''
```

### :material-text-box-search-outline: Detect Odia Language

- A binary language classification method used which will return if the input text is in Odia language or in any other non-Odia language. 
- Along with this a confidence score also returned. The score provides how confident the library is that it is Odia or Non-Odia.
- There is a `threshold` parameter to the method which can be configured to tune the confidence score threshold after which it will be regarded as Odia. The default value is 0.5.

```python
from openodia import ud
ud.detect_language("hey how are you?")
'''
{'language': 'non-odia', 'confidence_score': 1.0}
'''

ud.detect_language("hey how are you? ନ୍ୟାଚୁରାଲ ଲାଙ୍ଗୁଏଜ ପ୍ରୋସେସିଂ")
'''
{'language': 'odia', 'confidence_score': 0.67}
'''

ud.detect_language(
    "hey how are you? ନ୍ୟାଚୁରାଲ ଲାଙ୍ଗୁଏଜ ପ୍ରୋସେସିଂ", 
    threshold=0.7)
'''
{'language': 'non-odia', 'confidence_score': 0.33}
'''

ud.detect_language(
    "ନ୍ୟାଚୁରାଲ ଲାଙ୍ଗୁଏଜ ପ୍ରୋସେସିଂ ବା ପ୍ରାକୃତିକ ଭାଷା ପ୍ରକ୍ରିୟାକରଣ କଂପ୍ୟୁଟର ବିଜ୍ଞାନ ଏବଂ "\
    "ଆର୍ଟିଫିସିଆଲ ଇଣ୍ଟେଲିଜେନ୍ସର ସେହି ବିଭାଗକୁ କୁହାଯ ାଏ ଯାହା" \ 
    "ମନୁଷ୍ୟର ଭାଷାଗୁଡ଼ିକ ସହ କମ୍ପ୍ୟୁଟରର କଥାବାର୍ତ୍ତାକୁ ବୁଝାଇଥାଏ।")
'''
{'language': 'odia', 'confidence_score': 0.99}
'''
```
- For more info on Odia language detection, please visit the blog post on this at [blog.soumendrak.com](https://blog.soumendrak.com/odia-language-detection).

### :material-set-split: Word Tokenizer

- To tokenize odia text into multiple words or tokens `word_tokenizer` module can be used.

```python
from openodia import ud
ud.word_tokenizer(
    "କ୍ୱାଣ୍ଟମ କମ୍ପ୍ୟୁଟିଙ୍ଗ, ହେଉଛି ଏକ ଉଦୀୟମାନ ହାର୍ଡ଼ୱେର ଏବଂ ସଫ୍ଟୱେରର ପ୍ରଯୁକ୍ତିବିଦ୍ୟା," \ 
    "ଯାହା କଠିନ ଗାଣିତିକ ସମସ୍ୟାଗୁଡ଼ିକର ସମାଧାନ ପାଇଁ ଉପ-ପାରମାଣବିକ ଘଟଣାଗୁଡ଼ିକର ଉପଯୋଗ କରିଥାଏ ।[୧]")
'''
['କ୍ୱାଣ୍ଟମ', 'କମ୍ପ୍ୟୁଟିଙ୍ଗ', 'ହେଉଛି', 'ଏକ', 'ଉଦୀୟମାନ', 'ହାର୍ଡ଼ୱେର', 'ଏବଂ', 
 'ସଫ୍ଟୱେରର', 'ପ୍ରଯୁକ୍ତିବିଦ୍ୟା', 'ଯାହା', 'କଠିନ', 'ଗାଣିତିକ', 'ସମସ୍ୟାଗୁଡ଼ିକର', 
 'ସମାଧାନ', 'ପାଇଁ', 'ଉପ', 'ପାରମାଣବିକ', 'ଘଟଣାଗୁଡ଼ିକର', 'ଉପଯୋଗ', 
 'କରିଥାଏ', '।', '୧']
'''
```

### :material-call-split: Sentence Tokenizer

- Tokenize a paragraph into multiple sentences.
- Splits after `।`, `॥`, `?` and `!`, with or without a space after them, and keeps the terminator on each sentence.
- A `?` or `!` directly followed by an ASCII letter, digit or one of `=&%#/_` (as in `a?id=5` or `Yahoo!Mail`) is not a boundary. A closing quote or bracket stays with its sentence.
- A full stop `.` is not a boundary here; use `openodia.sentences()` for that.
- A terminator with no words of its own (as in `ରାମ ଗଲା । । ସୀତା`) joins the sentence before it, or the sentence after it when it comes first. Text with no words at all gives `[]`.
- Empty or whitespace-only text gives `[]`.

```python
from openodia import ud
ud.sentence_tokenizer("ଏକ ଦୁଇ । ତିନି ଚାରି ।")
'''
['ଏକ ଦୁଇ ।', 'ତିନି ଚାରି ।']
'''
```

### :material-eye-remove: Remove stopwords

- Frequently occurring words in a language are called as _stopwords_. Using the below function you can remove the stopwords.
- Internally this method calls the `word_tokenize` method to get tokens from the text.
- As most of the time processing happens in list by default a list of strings will be returned.

```python
from openodia import ud
ud.remove_stopwords("ରାମ ଓ ସୀତା ଆମକୁ ଆଶୀର୍ବାଦ ଦେଇଛନ୍ତି")
'''
['ରାମ', 'ସୀତା', 'ଆମକୁ', 'ଆଶୀର୍ବାଦ']
'''

ud.remove_stopwords("ରାମ ଓ ସୀତା ଆମକୁ ଆଶୀର୍ବାଦ ଦେଇଛନ୍ତି ", get_str=True)
'''
'ରାମ ସୀତା ଆମକୁ ଆଶୀର୍ବାଦ'
'''
```
Here the stopwords `ଓ` and `ଦେଇଛନ୍ତି` are removed from the text.

#### Customising the stopword list

`STOPWORDS` is a `frozenset` you can extend or replace per call. For richer
workflows use the `Stopwords` class, which supports add / remove,
loading from a file, deriving from a corpus, and saving back to disk.

```python
from openodia import Stopwords, ud

# Start from the bundled list and tweak it.
sw = Stopwords.default().add("ପ୍ରାୟ").remove("ଓ")
ud.remove_stopwords("ରାମ ଓ ସୀତା", stopwords=sw)
# ['ରାମ', 'ଓ', 'ସୀତା']  — 'ଓ' kept because we removed it from the list

# Load a domain-specific list from disk.
legal = Stopwords.from_file("legal_stopwords.txt")
ud.remove_stopwords(article, stopwords=legal)

# Derive a list from corpus frequency.
auto = Stopwords.from_corpus(tokens, top_n=100)
auto.save("derived_stopwords.txt")
```

Any container supporting `token in stopwords` works — `Stopwords`,
`frozenset[str]`, `set[str]`, or `list[str]`. The bundled `STOPWORDS`
constant remains the default when the kwarg is omitted, so existing code
keeps working unchanged.

### :material-translate: Translation

- The translation module is a wrapper on top of Google Translate API.
- There are two translation methods provided:
    1. `odia_to_other_lang` and
    2. `other_lang_to_odia`

#### other_lang_to_odia

- As the name suggests this function can be used to translate from any other language to Odia language.
- If you are translating from any other language other than English, please provide the language code of it.

```python
from openodia import other_lang_to_odia
other_lang_to_odia("hello! feeling good?")
'''
'ନମସ୍କାର!ଭଲ ଲାଗୁଛି?'
'''

other_lang_to_odia("शेयर बाज़ार एक ऐसा बाज़ार है जहाँ कंपनियों के शेयर खरीदे-बेचे जा सकते हैं।", source_language_code="hi")
'''
'ଷ୍ଟକ୍ ମାର୍କେଟ୍ ହେଉଛି ଏକ ବଜାର ଯେଉଁଠାରେ କମ୍ପାନୀଗୁଡିକ କିଣାଯାଇପାରିବ |'
'''
```

#### odia_to_other_lang

- This function can be used to translate an Odia text into another language.
- The same language code you can choose from as provided above.
- By default, the function will translate to English language.

```python
from openodia import odia_to_other_lang
odia_to_other_lang("ନମସ୍କାର!ଭଲ ଲାଗୁଛି?")
'''
'Hello! Sounds good?'
'''
```

#### Async and batch translation

- Async translation needs a release newer than 0.1.14: `from openodia import translate_batch` fails on 0.1.14, which has no async API. From a source checkout it works.
- `odia_to_other_lang_async`, `other_lang_to_odia_async` and `universal_translation_async` are awaitable versions of the functions above. They share the same cache.
- `translate_batch` translates an iterable of strings (a list or a generator) concurrently and returns the results in input order as a list. Repeated texts are translated once.
- `concurrency` (default 8, an integer >= 1) caps the number of requests in flight. `retries` (default 0, an integer >= 0) retries a request after `backoff * 2**attempt` seconds, where `backoff` is a finite number >= 0. Bad values raise `ValueError`, and a single `str`, `bytes`, `bytearray` or `memoryview` instead of a list, or an item that is not a `str`, raises `TypeError`.
- Only these failures are retried: a rate limit (HTTP 429), an HTTP 5xx status, and connection or timeout errors. Everything else is raised at once, including other HTTP statuses, `PermissionError` and other `OSError`s, and unsupported language codes. deep-translator reports a failed HTTP response as a `RequestError` without a status, so that error is not retried and a 5xx served through it is not either.
- Identical texts are translated once per call; repeats across calls come from the cache. A text of 5000 or more characters raises `NotValidLength`, which aborts the whole batch unless `return_exceptions=True`.
- The first failure is raised and queued texts never start. Pass `return_exceptions=True` to get one entry per text, either the translation or its exception.
- `source="or"` and `to="or"` use the same paths as `odia_to_other_lang` and `other_lang_to_odia`, so English to Odia checks the offline dictionary first.

```python
import asyncio
from openodia import translate_batch

asyncio.run(translate_batch(["ନମସ୍କାର", "ଧନ୍ୟବାଦ"], to="en", concurrency=4, retries=2))
```
### :material-shovel: Automatic extractive text summarization

Extracts the important summary snippet of a given text.

```python
from openodia import WordFrequency
wf = WordFrequency(
        text="ଭାରତୀୟ ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ, ଭାରତର ଉଚ୍ଚତମ ନ୍ୟାୟିକ ଅନୁଷ୍ଠାନ ଅଟେ ଏବଂ ଭାରତୀୟ ସମ୍ବିଧାନ ଅଧୀନସ୍ଥ "
        "ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ ଅଟେ । "
        "ଏହା ସର୍ବ ବରିଷ୍ଠ ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ଅଟେ ଏବଂ ଏହି ନ୍ୟାୟିକ ପୁନରାବଲୋକନର କ୍ଷମତା ରହିଛି । "
        "ଭାରତର ମୁଖ୍ୟ ବିଚାରପତି ଏହାର ମୁଖ୍ୟ ଅଟନ୍ତି । ତତ୍ସହିତ ଏଥିରେ ସର୍ବାଧିକ ୩୪ ଜଣ ବିଚାରପତି ଅଛନ୍ତି । "
        "ମୁଖ୍ୟ, ଅପିଲୀୟ ତଥା ପରାମର୍ଶିକ ଆଦି ଅଧିକାରକ୍ଷେତ୍ର ମାଧ୍ୟମରେ ଏହାର ବିସ୍ତୃତ କ୍ଷମତା ରହିଛି । "
        "ଏହା ଭାରତରେ ସବୁଠାରୁ ଶକ୍ତିଶାଳୀ ଲୋକାନୁଷ୍ଠାନ ବୋଲି ଧରାଯାଇଅଛି । "
        "ଦେଶର ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ହୋଇଥିବାରୁ, ଏହା ମୁଖ୍ୟତଃ ସଙ୍ଘର ବିଭିନ୍ନ ଉଚ୍ଚ ନ୍ୟାୟାଳୟ ତଥା "
        "ଅନ୍ୟାନ୍ୟ ନ୍ୟାୟାଳୟ ଓ "
        "ଟ୍ରିବ୍ୟୁନାଲମାନଙ୍କର ରାୟ ବିରୁଦ୍ଧରେ ଅପିଲ୍ ନିଏ । "
        "ଏହା ନାଗରିକମାନଙ୍କର ମୌଳିକ ଅଧିକାରର ରକ୍ଷାକରେ ଏବଂ ବିଭିନ୍ନ ସରକାରୀ ଅଧିକାରୀ ତଥା "
        "ଦେଶରେ କେନ୍ଦ୍ର ସରକାର ବନାମ ରାଜ୍ୟ ସରକାର କିମ୍ବା ଗୋଟିଏ ରାଜ୍ୟ ସରକାର ବନାମ ଅନ୍ୟ ରାଜ୍ୟ ସରକାର "
        "ମଧ୍ୟରେ ବିବାଦର ସମାଧାନ କରେ । "
        "ଏକ ପରାମର୍ଶଦାତା ହିସାବରେ, ଏହା ଭାରତୀୟ ସମ୍ବିଧାନ ଅନୁସାରେ ରାଷ୍ଟ୍ରପତିଙ୍କଦ୍ୱାରା ସୂଚୀତ ବିଭିନ୍ନ ବିଷୟବସ୍ତୁ "
        "ଉପରେ ଶୁଣାଣି କରିଥାଏ । ")

wf.get_summary() # Auto threshold calculation
'''
'ଭାରତୀୟ ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ, ଭାରତର ଉଚ୍ଚତମ ନ୍ୟାୟିକ ଅନୁଷ୍ଠାନ ଅଟେ ଏବଂ ଭାରତୀୟ ସମ୍ବିଧାନ ଅଧୀନସ୍ଥ ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ ଅଟେ ।
ଏହା ସର୍ବ ବରିଷ୍ଠ ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ଅଟେ ଏବଂ ଏହି ନ୍ୟାୟିକ ପୁନରାବଲୋକନର କ୍ଷମତା ରହିଛି ।
ଭାରତର ମୁଖ୍ୟ ବିଚାରପତି ଏହାର ମୁଖ୍ୟ ଅଟନ୍ତି ।
ତତ୍ସହିତ ଏଥିରେ ସର୍ବାଧିକ ୩୪ ଜଣ ବିଚାରପତି ଅଛନ୍ତି ।
ମୁଖ୍ୟ, ଅପିଲୀୟ ତଥା ପରାମର୍ଶିକ ଆଦି ଅଧିକାରକ୍ଷେତ୍ର ମାଧ୍ୟମରେ ଏହାର ବିସ୍ତୃତ କ୍ଷମତା ରହିଛି ।
ଏହା ଭାରତରେ ସବୁଠାରୁ ଶକ୍ତିଶାଳୀ ଲୋକାନୁଷ୍ଠାନ ବୋଲି ଧରାଯାଇଅଛି ।
ଦେଶର ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ହୋଇଥିବାରୁ, ଏହା ମୁଖ୍ୟତଃ ସଙ୍ଘର ବିଭିନ୍ନ ଉଚ୍ଚ ନ୍ୟାୟାଳୟ ତଥା ଅନ୍ୟାନ୍ୟ ନ୍ୟାୟାଳୟ ଓ ଟ୍ରିବ୍ୟୁନାଲମାନଙ୍କର ରାୟ ବିରୁଦ୍ଧରେ ଅପିଲ୍ ନିଏ ।
ଏହା ନାଗରିକମାନଙ୍କର ମୌଳିକ ଅଧିକାରର ରକ୍ଷାକରେ ଏବଂ ବିଭିନ୍ନ ସରକାରୀ ଅଧିକାରୀ ତଥା ଦେଶରେ କେନ୍ଦ୍ର ସରକାର ବନାମ ରାଜ୍ୟ ସରକାର କିମ୍ବା ଗୋଟିଏ ରାଜ୍ୟ ସରକାର ବନାମ ଅନ୍ୟ ରାଜ୍ୟ ସରକାର ମଧ୍ୟରେ ବିବାଦର ସମାଧାନ କରେ ।
ଏକ ପରାମର୍ଶଦାତା ହିସାବରେ, ଏହା ଭାରତୀୟ ସମ୍ବିଧାନ ଅନୁସାରେ ରାଷ୍ଟ୍ରପତିଙ୍କଦ୍ୱାରା ସୂଚୀତ ବିଭିନ୍ନ ବିଷୟବସ୍ତୁ ଉପରେ ଶୁଣାଣି କରିଥାଏ ।'
'''

wf.get_summary(threshold=3.0) # higher the threshold lesser the summary text
'''
'ଭାରତୀୟ ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ, ଭାରତର ଉଚ୍ଚତମ ନ୍ୟାୟିକ ଅନୁଷ୍ଠାନ ଅଟେ ଏବଂ ଭାରତୀୟ ସମ୍ବିଧାନ ଅଧୀନସ୍ଥ ସର୍ବୋଚ୍ଚ ନ୍ୟାୟାଳୟ ଅଟେ ।
ଏହା ସର୍ବ ବରିଷ୍ଠ ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ଅଟେ ଏବଂ ଏହି ନ୍ୟାୟିକ ପୁନରାବଲୋକନର କ୍ଷମତା ରହିଛି ।
ଦେଶର ସାମ୍ବିଧାନିକ ନ୍ୟାୟାଳୟ ହୋଇଥିବାରୁ, ଏହା ମୁଖ୍ୟତଃ ସଙ୍ଘର ବିଭିନ୍ନ ଉଚ୍ଚ ନ୍ୟାୟାଳୟ ତଥା ଅନ୍ୟାନ୍ୟ ନ୍ୟାୟାଳୟ ଓ ଟ୍ରିବ୍ୟୁନାଲମାନଙ୍କର ରାୟ ବିରୁଦ୍ଧରେ ଅପିଲ୍ ନିଏ ।
ଏହା ନାଗରିକମାନଙ୍କର ମୌଳିକ ଅଧିକାରର ରକ୍ଷାକରେ ଏବଂ ବିଭିନ୍ନ ସରକାରୀ ଅଧିକାରୀ ତଥା ଦେଶରେ କେନ୍ଦ୍ର ସରକାର ବନାମ ରାଜ୍ୟ ସରକାର କିମ୍ବା ଗୋଟିଏ ରାଜ୍ୟ ସରକାର ବନାମ ଅନ୍ୟ ରାଜ୍ୟ ସରକାର ମଧ୍ୟରେ ବିବାଦର ସମାଧାନ କରେ ।'
'''

```

### :book: Offline Dictionary

- An offline dictionary will be downloaded as soon as you install this library.
- Therefore, when you translate from English to Odia words/phrases it will hit the offline dictionary first, if not found it will go for the Google translate API.
- Google Translate API responses have been cached, therefore from the 2nd call onwards on the same term(s) it will fetch fast from the local in-memory cache.
- We have used [LRU (Least Recently Used) cache](https://realpython.com/lru-cache-python/) with a maximum size of 10000.

???+note "English to Odia translation Workflow"
    Therefore, we have three flows on English to Odia dictionary translation:
    
    1. English text --> Check in Offline dictionary --> Found --> Return result
    2. English text --> Check in Offline dictionary --> Not Found --> Check in Cache --> Found --> Return result from Cache
    3. English text --> Check in Offline dictionary --> Not Found --> Check in Cache --> Not Found --> Hit Google Translate API --> Update the Cache --> Return result


### :material-format-font: Legacy fonts

`openodia.legacy` needs a release newer than 0.2.0: `import openodia.legacy` fails on 0.2.0. `legacy.decode` reads the bytes of text typed in an 8-bit Odia font as keystroke characters: cp1252 for each defined byte, while 0x81, 0x8D, 0x8F, 0x90 and 0x9D, which that codec leaves undefined, stay as those code points. `legacy.to_unicode(text, font="ORTTSarala")` converts those keystrokes to NFC Unicode Odia, so ଡ଼ is consonant plus nukta. `font="AkrutiOriSarala"` converts AkrutiOriSarala keystrokes the same way. `SUPPORTED_FONTS` is `("ORTTSarala", "AkrutiOriSarala")`. `legacy.detect_font(text)` converts each word of the text with each font and picks the font whose result has the most words that `spell.is_correct` accepts. A word is a run of characters between whitespace, as `str.split` sees it. A word counts for a font only when it holds a non-ASCII key that the font does not turn into only spaces and dandas, or into nothing, because English text is typed with the same ASCII keys and AkrutiOriSarala types the danda with `ö`. A word of one or two letters, as `str.isalpha` sees each character after `.?!,;:` and ASCII quotes at the ends are left out, does not count, because Latin text produces such words (`jó`, `dû`, `É`). The typographic quotes `“`, `”`, `‘`, `’`, `«` and `»` stay, because a font maps each of those keys to Odia. A text made only of such short words still gets no font, even when the keys are legacy font keys (`LÞ`, `Kò Pû`). Its conversion, with ASCII punctuation, whitespace and dandas at the ends left out, must start with a letter, as `str.isalpha` sees it, and be a word that `spell.is_correct` accepts. It returns a dict with the keys `font` and `confidence`, typed as `FontGuess`. `confidence` is the count for that font divided by the count for all fonts. `legacy.to_unicode_auto(text)` converts the whole text with that font. A tie, text with no known word, text of ASCII words only, and text with an Odia code point or a danda get no font, and `to_unicode_auto` leaves them as they are, so plain ASCII text does not change. A text that mixes the two fonts gets the one font with the most known words, and the words of the other font are converted with it and come out wrong: split such a text into runs of one font and call `to_unicode_auto` on each run. For example, `Niels Möller wrote this code.`, `Köln` and `£5` get no font, and `½` alone gets ORTTSarala (`ଷ୍ଟ`). Hungarian `Ez egy jó film.`, French `Elle a dû partir.` and Portuguese `É um bom dia` get no font. Latin text can still match when a longer word converts to a known word: `detect_font` gives AkrutiOriSarala for Italian `ciò` (`ମସି`). Pass `font` to `to_unicode` when you know the font.

```python
from openodia import legacy

legacy.decode(b"JX\xcf\x85")  # 'JXÏ…'
legacy.to_unicode(legacy.decode(b"JX\xcf\xdeA"), font="ORTTSarala")  # 'ଓଡ଼ିଆ'
legacy.to_unicode("IWÿò@û", font="AkrutiOriSarala")  # 'ଓଡ଼ିଆ'
legacy.detect_font("IWÿò@û")  # {'font': 'AkrutiOriSarala', 'confidence': 1.0}
legacy.to_unicode_auto("JXÏÞA")  # 'ଓଡ଼ିଆ'
```

After the glyph table, `to_unicode` rebuilds each syllable in Unicode order: reph, base consonant, subjoined forms in the order typed, vowel sign, then nasal or visarga. A reph, vowel sign, nasal or visarga typed before a subjoined form gives the same output as typed after it (`ÒLÕÔÍ` and `ÒLÔÍÕ` both give `କ୍ୟ୍ରେଂ`). A reph typed in a syllable with no base consonant stays where it was typed. The left matra `Ò`, typed before the consonant, joins its right half `ß`, `×` or `Ð` into ୈ, ୌ or ୋ wherever that half is typed in the syllable (`ÒLàÔß` and `ÒLÔßà` both give `ର୍କ୍ୟୈ`). Only the first right half joins it, and a later one stays as typed (`ÒLÐß` gives `କୋß`). A second `Ò` in the same syllable gives େ after the joined sign (`ÒLÒÐ` gives `କୋେ`). A second reph in the same syllable is dropped (`Làà` gives `ର୍କ`). Nasals and visarga keep the order typed (`LÓÕ` gives `କଃଂ`). A nukta, `Ï` or a Unicode `଼`, goes right after the consonant typed last before it in the same syllable, ahead of any halant or zero-width joiner, also when a vowel sign, nasal, visarga or reph is typed in between (`XÐÏ` and `XÏÐ` both give `ଡ଼ା`). In a syllable with no consonant, a nukta goes ahead of the vowel signs. `ú` typed after କ, ସ or ପ puts a half ta before that consonant (`DLúf` gives `ଉତ୍କଳ`). A run of numeric separators all convert (`1Ð2Ð3` gives `୧|୨|୩`). The ORTTSarala glyph table and the `ú` half-ta rule come from the OdiaWikimedia ORTT-Sarala converter, https://github.com/OdiaWikimedia/Converter.

For AkrutiOriSarala the syllable rules above apply with its own keys. The left matra is `ù`, and its right halves `÷`, `û` and `ø` give ୈ, ୋ and ୌ (`ùKû` gives `କୋ`). The reph is `ð` (`Kûð` gives `ର୍କା`). A Unicode `଼` follows the nukta rule (`Wû଼` gives `ଡ଼ା`). `Wÿ` and `Xÿ` give ଡ଼ and ଢ଼. The `ú` half-ta rule and the numeric separator rule are for ORTTSarala only (`Kú` gives `କୀ` and `1û2` gives `୧ା୨`). The AkrutiOriSarala glyph table comes from the OdiaWikimedia Akruti-Sarala converter, with one change: `Gø` gives `ଐ`, where that converter puts a space before `ଐ`. As in that converter, the table has `ô` only after `[`, `]`, `L`, `c` and `_` (`[ô` gives `ଥି`, `cô` gives `ତ୍ମ` and `_ô` gives `ତ୍ପ`), and `to_unicode` leaves any other `ô` as typed (`Kô` gives `କô`). The text of the Akruti 2006 fonts catalog, https://www.akruti.com/downloads/font-catalogs/Oriya/Akruti%20Regular%20Oriya%20%282006%29%20Font%20Catalog.pdf, has `ô` only after `[`, in `RûYò[ôfû` (`RûYò[ôfû` gives `ଜାଣିଥିଲା`). Some other keys have two readings, one in this table and one in the SIL map of AkrutiOriSarala-99; the docs list them, and this table follows the converter.

Keys with two readings in AkrutiOriSarala. The first reading is what `to_unicode` gives. It follows the OdiaWikimedia converter. The second reading is from the SIL TECkit map of AkrutiOriSarala-99 (`Ori2Uni_AkrutiOriSarala99.map`). No glyph-level evidence settles these keys, so the table keeps the first reading. A key marked "unchanged" is not in the table, so `to_unicode` leaves it as typed.

| Key | `to_unicode` gives | SIL map gives |
| --- | --- | --- |
| `}` | କ୍ର | ତ୍କ |
| `Ô` | ୍ଚ | ୍ଜ |
| `Õ` | ୍ଜ | ୍ଝ |
| `á` | ୍ମୃ | ମ୍ତ |
| `œ` | ତ୍ସ୍ନ | ସ୍ତ୍ନ |
| `¼` | ଶ୍ଛ | ଶ୍ଥ |
| `t` | ଗ୍ଧ | ଗ୍ଚ |
| `*` | ଞ୍ଚ | the ASCII character `*` |
| `<` | ଣ୍ଟ | an ASCII character (the map names byte 0x3C `left_square_bracket`) |
| `ö` | ` ।` (a space, then ।) | ।, with no space |
| `€` (byte 0x80) | unchanged | ଚ୍ଛ |
| `„` (byte 0x84) | unchanged | କ୍ଷ୍ଙ |
| `†` (byte 0x86) | unchanged | ୍ହ |
| `‡` (byte 0x87) | unchanged | ଡ୍ଡ |
| `ˆ` (byte 0x88) | unchanged | ୍କ |
| byte 0x90 | unchanged | ୍ଞ |
| `˜` (byte 0x98) | unchanged | ୍ତ |
| `·` (byte 0xB7) | unchanged | ଟ୍ଭ |
| `ÿ` (byte 0xFF) | unchanged | ଼ |

### :material-set-split: Subword tokens

- `openodia.subword` needs a release newer than 0.2.0: `import openodia.subword` fails on 0.2.0. It counts, splits and chunks text with the BrahmicTokenizer-131K vocabulary (Apache License 2.0).
- It needs the `tokenizers` package. Install it with `pip install "openodia[subword]"`. `import openodia` does not load `tokenizers`.
- The first call downloads `tokenizer.json` (about 8 MB) at a pinned revision, checks its SHA-256 and keeps it in `$XDG_CACHE_HOME/openodia/subword`. When `XDG_CACHE_HOME` is not set or is not an absolute path, the folder is `~/.cache/openodia/subword`. Set `OPENODIA_SUBWORD_FILE` to a local copy to work offline. The module uses the value of `XDG_CACHE_HOME` and of `OPENODIA_SUBWORD_FILE` as written. It does not strip spaces, and it does not expand `~`, `$HOME` or `${HOME}`.
- Every function converts text to NFC first, so ଡ଼ as `U+0B5C` and as `U+0B21 U+0B3C` gives the same tokens.
- A count is exact only for a model that uses this tokenizer. A count for a GPT or Claude model is an estimate.

```python
from openodia import subword

subword.count_tokens("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।")  # 15
subword.tokenize("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।")[:3]  # ['ମୁଁ', ' ଓ', 'ଡ଼ି']
subword.decode(subword.encode("ଓଡ଼ିଆ"))  # 'ଓଡ଼ିଆ'
subword.chunk("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।", 8)  # ['ମୁଁ ଓଡ଼ିଆ ଭାଷା', 'କୁ ଭଲ ପାଏ।']
subword.count_tokens(["ଓଡ଼ିଆ ଭାଷା", "ମୁଁ ଭଲ ପାଏ"], per_word=True)  # 2.2
```

See the [Subword tokens API](api/subword.md) for the model file, the license and the paper.

## :bug: Known Issues

- There are few issues in the code an be found [here](https://github.com/soumendrak/openodia/issues).
- Contributions are highly welcomed. :pray_tone2:

## Roadmap

In the upcoming future the following features will be implemented in the package.

- [ ] Add English-Odia Parallel corpus
- [ ] Add Odia Monolingual corpus
- [ ] Add NER dataset of places, actors, etc. 
- [ ] Robust paragraph to sentence tokenizer covering edge cases
- [ ] Stemming tool
- [ ] Customized stopword support
- [ ] Add OdiaBert
- [ ] Improve the CI/CD pipeline

???+quote
    "In my dream of the 21st century for the State, I would have young men and women who put the interest of the State before them. They will have pride in themselves, confidence in themselves. They will not be at anybody’s mercy, except their own selves. By their brains, intelligence and capacity, they will recapture the history of Kalinga." - [Biju Pattnaik](https://en.wikipedia.org/wiki/Biju_Patnaik)

<!-- Citation -->
<hr>
To cite this page, please use:

```bibtex
@misc{OpenOdia,
    author       = {Soumendra Kumar Sahoo},
    title        = {OpenOdia Documentation},
    howpublished = {\url{https://www.openodia.soumendrak.com/}},
    year         = {2021}
}
```
