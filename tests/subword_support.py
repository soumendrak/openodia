import hashlib
import json
import random
import unicodedata
from pathlib import Path

import pytest

from openodia import subword

FIXTURES = Path(__file__).parent / "fixtures"
TRAINING_TEXT = (
    "ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ। ଓଡ଼ିଶା ଭାରତର ଏକ ରାଜ୍ୟ। ଏହାର ରାଜଧାନୀ ଭୁବନେଶ୍ୱର। Odia is a classical language of India. ab abc abcd cd cde def "
) * 40
SPECIAL = "<|end_of_text|>"
ZERO_WIDTH_JOINERS = "\u200c\u200d"
ODIA_BLOCK = [chr(code) for code in range(0x0B00, 0x0B80)]


def splits_an_akshara(before: str, after: str) -> bool:
    first, last = after[0], before[-1]
    if unicodedata.category(first).startswith("M") or first in ZERO_WIDTH_JOINERS:
        return True
    return last == "\u200d" or (unicodedata.combining(last) == 9 and unicodedata.category(first) == "Lo")


def cut_inside_an_akshara(chunks: list[str]) -> list[tuple[str, str]]:
    return [(before, after) for before, after in zip(chunks, chunks[1:], strict=False) if splits_an_akshara(before, after)]


def has_an_allowed_cut(text: str) -> bool:
    return any(not splits_an_akshara(text[:index], text[index:]) for index in range(1, len(text)))


def gold_lines() -> list[str]:
    cases = json.loads((FIXTURES / "gold_sentences.json").read_text(encoding="utf-8"))
    return [line for case in cases for line in case["text"].splitlines() if line.strip()]


def random_texts(count: int = 300) -> list[str]:
    generator = random.Random(20261208)
    pieces = list("abc XYZ12\n\t,.<>|") + [chr(code) for code in range(0x0B01, 0x0B77)]
    pieces += ["é", "\u0301", "😀", "🫠", "𠀀", SPECIAL, "\r\n", "\u0b21\u0b3c", "\u0b5c"]
    return ["".join(generator.choice(pieces) for _ in range(generator.randint(0, 30))) for _ in range(count)]


def ascii_texts(count: int = 120) -> list[str]:
    generator = random.Random(8122026)
    return ["".join(generator.choice("abcd ef,.|<") for _ in range(generator.randint(1, 40))) for _ in range(count)]


def byte_model_json(*, merges: bool, wrapped: bool = False) -> str:
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers, processors, trainers

    alphabet = sorted(pre_tokenizers.ByteLevel.alphabet())
    tokenizer = Tokenizer(models.BPE({letter: index for index, letter in enumerate(alphabet)}, []))
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=merges)
    tokenizer.decoder = decoders.ByteLevel()
    if merges:
        trainer = trainers.BpeTrainer(vocab_size=420, initial_alphabet=alphabet, special_tokens=[SPECIAL], show_progress=False)
        tokenizer.train_from_iterator([TRAINING_TEXT], trainer)
    else:
        tokenizer.add_special_tokens([SPECIAL])
    if wrapped:
        special_id = tokenizer.token_to_id(SPECIAL)
        tokenizer.post_processor = processors.TemplateProcessing(
            single=f"{SPECIAL} $A {SPECIAL}", special_tokens=[(SPECIAL, special_id)]
        )
    return tokenizer.to_str()


def install_model(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, text: str) -> Path:
    path = tmp_path / "model" / "tokenizer.json"
    path.parent.mkdir()
    data = text.encode("utf-8")
    path.write_bytes(data)
    monkeypatch.setenv(subword.FILE_ENV, str(path))
    monkeypatch.setattr(subword, "_SHA256", hashlib.sha256(data).hexdigest())
    return path


def forget_loaded_models() -> None:
    subword._load.cache_clear()
