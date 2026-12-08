# Subword tokens

`openodia.subword` needs a release newer than 0.2.0: `import openodia.subword` fails on 0.2.0. It needs the `tokenizers` package. Install it with `pip install "openodia[subword]"`.

The module counts, splits and chunks text with the BrahmicTokenizer-131K vocabulary. A token count is exact only for a model that uses this tokenizer. A count for a GPT or Claude model is an estimate.

## Model file

- The first call downloads `tokenizer.json` (about 8 MB) from [theschoolofai/BrahmicTokenizer-131K](https://huggingface.co/theschoolofai/BrahmicTokenizer-131K) on Hugging Face.
- The download is pinned to revision `93df154cbc9dbf038a222c010d9b43906a8a72c3`. Its SHA-256 must be `01d968a7970b029c071b29f060abf6104b66168dedf2ff3b1a0290a545739fff`. A file with another SHA-256 raises `ValueError`.
- The file is kept in `$XDG_CACHE_HOME/openodia/subword/<revision>/tokenizer.json`. When `XDG_CACHE_HOME` is not set or is not an absolute path, the file is `~/.cache/openodia/subword/<revision>/tokenizer.json`. A value such as `~/c` is not absolute, so the module ignores it.
- The wheel does not contain the file.
- To work offline, set `OPENODIA_SUBWORD_FILE` to a local copy of the same file. The module then does not download anything. It checks the SHA-256 of that file too. The module uses the value as written. It does not strip spaces, and it does not expand `~`, `$HOME` or `${HOME}`: `~/m.json` and `$HOME/m.json` raise `FileNotFoundError`.

## Normalization

Every function converts its text to NFC first. You do not need to call `openodia.normalize`. The letter ଡ଼ written as `U+0B5C` and as `U+0B21 U+0B3C` gives the same tokens. Without NFC, the word ଓଡ଼ିଆ needs 3 tokens with `U+0B5C` and 1 token with `U+0B21 U+0B3C`. `decode(encode(text))` gives the NFC form of `text`.

A literal `<|end_of_text|>` in your text is plain text. It does not become a special token, and it survives a round trip.

## License and attribution

BrahmicTokenizer-131K is by Rohan Shravan. It is described in the paper [BrahmicTokenizer-131K: An Indic-Capable Drop-In Replacement for o200k_base](https://arxiv.org/abs/2605.29379). The model card at the pinned revision says:

> Apache License 2.0. This work is a derivative of OpenAI's o200k_base tokenizer, released through the MIT-licensed [tiktoken](https://github.com/openai/tiktoken) repository; Apache 2.0 is compatible with incorporating MIT-licensed material.

openodia does not copy the vocabulary file. It downloads the file from the model repository when you first use the module.

::: openodia.subword
