![image](docs/cover-pic.png)

<h4 align="center">
  <a href="https://img.shields.io/badge/Python-3.11+-blue"><img alt="python 3.11+" src="https://img.shields.io/badge/Python-3.11+-blue"></a>
  <a href="https://github.com/soumendrak/openodia/actions/workflows/codecov.yml"><img alt="Code coverage" src="https://github.com/soumendrak/openodia/actions/workflows/codecov.yml/badge.svg"></a>
  <a href="https://github.com/soumendrak/openodia/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"></a>
  <a href="https://codecov.io/gh/soumendrak/openodia"><img alt="code coverage" src="https://codecov.io/gh/soumendrak/openodia/branch/main/graph/badge.svg?token=1TOQIKGDQ2"/></a>
  <a href="https://pepy.tech/project/openodia" alt="downloads"><img src="https://static.pepy.tech/personalized-badge/openodia?period=total&units=none&left_color=black&right_color=orange&left_text=Downloads"/></a>
</h4>


- `openodia` is a Python package which contains various tools on Odia language.
- The short term goal of this package is to not make state-of-the-art methods, but to make tools which work.

## Install

- Requires **Python 3.11 or higher**.
- The library is tested on Python 3.11, 3.12, 3.13, 3.14, and 3.15.

### Using pip

```bash
pip install openodia
```

### Using uv (recommended)

[uv](https://docs.astral.sh/uv/) is a fast Python package installer and resolver.

```bash
# Install uv if you haven't already
pip install uv

# Install openodia
uv pip install openodia

# Or add to your project
uv add openodia
```

### From source

```bash
git clone https://github.com/soumendrak/openodia.git
cd openodia
uv sync  # or: pip install -e .
```

## Usage and Documentation

For usage and further documentation please visit the [Documentation](https://openodia.soumendrak.com/) page. 

### Stemmer and lemmatizer

`openodia.morph.stem` reduces one inflected word to a noun stem or a verb root.
`openodia.morph.lemma` returns the citation form (the infinitive, for a verb)
plus part of speech and grammatical features. `openodia.morph` needs a release newer than 0.2.0: `from openodia import morph` fails on 0.2.0.
Both are offline. `stem(stem(word)) == stem(word)` holds for 84,336 of the
84,362 distinct Odia tokens in the dictionary. The other 26 tokens are words
that `stem` reads as verbs, and whose stem ends in letters that a second
`stem` call reads as a suffix, for example `stem("ଅମରିବା")` is `ଅମର` and
`stem("ଅମର")` is `ଅମ`.

```python
from openodia import morph

morph.stem("ଘରଗୁଡ଼ିକର")  # "ଘର"
morph.stem("ଆସୁଥିଲେ")      # "ଆସ"
morph.lemma("ଆସୁଥିଲେ").form  # "ଆସିବା"
```

### Phonetic matching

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

### Command-line interface

Run `openodia --help` or `python -m openodia --help` for commands, and
`openodia --version` for the installed version.

```bash
openodia tokenize 'ରାମ ସୀତା'
openodia tokenize --file input.txt
cat input.txt | python -m openodia tokenize -
```

Text arguments are literal text, even when they match an existing filename.
Use `--file` to read a UTF-8 file explicitly (implicit file detection has been
removed). Pass `-` without `--file` to read UTF-8 text from stdin.

### Legacy fonts

`openodia.legacy` needs a release newer than 0.2.0: `import openodia.legacy` fails on 0.2.0. `legacy.decode` reads the bytes of text typed in an 8-bit Odia font as keystroke characters: cp1252 for each defined byte, while 0x81, 0x8D, 0x8F, 0x90 and 0x9D, which that codec leaves undefined, stay as those code points. `legacy.to_unicode(text, font="ORTTSarala")` converts those keystrokes to NFC Unicode Odia, so ଡ଼ is consonant plus nukta. `font="AkrutiOriSarala"` converts AkrutiOriSarala keystrokes the same way. `SUPPORTED_FONTS` is `("ORTTSarala", "AkrutiOriSarala")`. `legacy.detect_font(text)` converts each word of the text with each font and picks the font whose result has the most words that `spell.is_correct` accepts. A word is a run of characters between whitespace, as `str.split` sees it. A word counts for a font only when it holds a non-ASCII key that the font does not turn into only spaces and dandas, or into nothing, because English text is typed with the same ASCII keys and AkrutiOriSarala types the danda with `ö`. A word of one or two letters, as `str.isalpha` sees each character after `.?!,;:` and ASCII quotes at the ends are left out, does not count, because Latin text produces such words (`jó`, `dû`, `É`). The typographic quotes `“`, `”`, `‘`, `’`, `«` and `»` stay, because a font maps each of those keys to Odia. A text made only of such short words still gets no font, even when the keys are legacy font keys (`LÞ`, `Kò Pû`). Its conversion, with ASCII punctuation, whitespace and dandas at the ends left out, must start with a letter, as `str.isalpha` sees it, and be a word that `spell.is_correct` accepts. It returns a dict with the keys `font` and `confidence`, typed as `FontGuess`. `confidence` is the count for that font divided by the count for all fonts. `legacy.to_unicode_auto(text)` converts the whole text with that font. A tie, text with no known word, text of ASCII words only, and text with an Odia code point or a danda get no font, and `to_unicode_auto` leaves them as they are, so plain ASCII text does not change. A text that mixes the two fonts gets the one font with the most known words, and the words of the other font are converted with it and come out wrong: split such a text into runs of one font and call `to_unicode_auto` on each run. For example, `Niels Möller wrote this code.`, `Köln` and `£5` get no font, and `½` alone gets ORTTSarala (`ଷ୍ଟ`). Hungarian `Ez egy jó film.`, French `Elle a dû partir.` and Portuguese `É um bom dia` get no font. Latin text can still match when a longer word converts to a known word: `detect_font` gives AkrutiOriSarala for Italian `ciò` (`ମସି`). Pass `font` to `to_unicode` when you know the font.

```python
from openodia import legacy

legacy.decode(b"JX\xcf\x85")  # 'JXÏ…'
legacy.to_unicode(legacy.decode(b"JX\xcf\xdeA"), font="ORTTSarala")  # 'ଓଡ଼ିଆ'
legacy.to_unicode("IWÿò@û", font="AkrutiOriSarala")  # 'ଓଡ଼ିଆ'
legacy.detect_font("IWÿò@û")  # {'font': 'AkrutiOriSarala', 'confidence': 1.0}
legacy.to_unicode_auto("JXÏÞA")  # 'ଓଡ଼ିଆ'
```

### Subword tokens

`openodia.subword` needs a release newer than 0.2.0: `import openodia.subword` fails on 0.2.0. Install the extra with `pip install "openodia[subword]"`. It counts, splits and chunks text with the BrahmicTokenizer-131K vocabulary (Apache License 2.0). A count is exact only for a model that uses this tokenizer.

```python
from openodia import subword

subword.count_tokens("ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ।")  # 15
```

### Use from an AI agent

Every subcommand takes `--json` and prints one UTF-8 JSON document on stdout. Errors go to stderr with a nonzero exit code.

> **Version note:** `--json` on every subcommand needs a release newer than 0.1.14; PyPI 0.1.14 has it on `detect-language` only, so `uvx openodia tokenize --json` fails there with exit code 2. From a source checkout, `uv run openodia ...` has it. The examples below need that newer release or a source checkout; only `detect-language --json` works on 0.1.14.

```console
$ openodia tokenize --json 'ରାମ ସୀତା ଘରକୁ ଯାଏ ।'
{"tokens": ["ରାମ", "ସୀତା", "ଘରକୁ", "ଯାଏ", "।"]}
$ printf 'ରାମ ସୀତା ଘରକୁ ଯାଏ ।' | openodia detect-language - --json
{"language": "odia", "confidence_score": 0.93}
```

See [AGENTS.md](AGENTS.md) for every subcommand with JSON shapes and exit codes, [skills/openodia/SKILL.md](skills/openodia/SKILL.md) for an agent skill, and [llms.txt](https://openodia.soumendrak.com/llms.txt) for the docs index.

## Sponsor

If this project helps you, consider [sponsoring my work on GitHub](https://github.com/sponsors/soumendrak). Your support helps fund maintenance, documentation, and continued development.

## License

Released under the [MIT License](LICENSE).
