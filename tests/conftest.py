from pathlib import Path

import pytest


@pytest.fixture
def byte_model(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    pytest.importorskip("tokenizers")
    from .subword_support import byte_model_json, install_model

    return install_model(monkeypatch, tmp_path, byte_model_json(merges=False))
