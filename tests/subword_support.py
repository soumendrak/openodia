import hashlib
from pathlib import Path

import pytest

from openodia import subword

TRAINING_TEXT = (
    "ମୁଁ ଓଡ଼ିଆ ଭାଷାକୁ ଭଲ ପାଏ। ଓଡ଼ିଶା ଭାରତର ଏକ ରାଜ୍ୟ। ଏହାର ରାଜଧାନୀ ଭୁବନେଶ୍ୱର। Odia is a classical language of India. ab abc abcd cd cde def "
) * 40
SPECIAL = "<|end_of_text|>"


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
