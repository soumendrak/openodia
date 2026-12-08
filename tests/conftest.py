import os
from pathlib import Path

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "network: needs the BrahmicTokenizer-131K file, from the cache or a download")


@pytest.fixture
def byte_model(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    pytest.importorskip("tokenizers")
    from .subword_support import byte_model_json, install_model

    return install_model(monkeypatch, tmp_path, byte_model_json(merges=False))


@pytest.fixture(params=["bytes", "merged"])
def any_model(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    pytest.importorskip("tokenizers")
    from .subword_support import byte_model_json, install_model

    return install_model(monkeypatch, tmp_path, byte_model_json(merges=request.param == "merged"))


@pytest.fixture(scope="session")
def real_model() -> Path:
    pytest.importorskip("tokenizers")
    from openodia import subword

    try:
        subword.encode("ଓ")
    except OSError as error:
        pytest.skip(f"BrahmicTokenizer-131K is not cached and cannot be downloaded: {error}")
    return Path(os.environ.get(subword.FILE_ENV) or subword._cache_file())
