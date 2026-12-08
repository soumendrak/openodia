import hashlib
import http.server
import re
import sys
import threading
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from openodia import subword

from .subword_support import byte_model_json, forget_loaded_models

pytest.importorskip("tokenizers")

REVISION = "93df154cbc9dbf038a222c010d9b43906a8a72c3"
INSTALL = 'pip install "openodia[subword]"'


class ModelServer:
    def __init__(self, body: bytes) -> None:
        self.body = body
        self.mode = "ok"
        self.hits = 0
        self.url = ""


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[ModelServer]:
    state = ModelServer(byte_model_json(merges=False).encode("utf-8"))

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            state.hits += 1
            if state.mode == "missing":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(state.body) + (10 if state.mode == "short" else 0)))
            self.end_headers()
            self.wfile.write(state.body[:5] if state.mode == "short" else state.body)

        def log_message(self, format: str, *args: Any) -> None:
            return None

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    state.url = f"http://127.0.0.1:{httpd.server_address[1]}/tokenizer.json"
    monkeypatch.setattr(subword, "_URL", state.url)
    monkeypatch.setattr(subword, "_SHA256", hashlib.sha256(state.body).hexdigest())
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    forget_loaded_models()
    yield state
    httpd.shutdown()
    httpd.server_close()
    thread.join()
    forget_loaded_models()


def cached_file(tmp_path: Path) -> Path:
    return tmp_path / "cache" / "openodia" / "subword" / REVISION / "tokenizer.json"


def test_the_model_is_pinned_to_one_revision_and_hash() -> None:
    assert subword._URL == f"https://huggingface.co/theschoolofai/BrahmicTokenizer-131K/resolve/{REVISION}/tokenizer.json"
    assert subword._SHA256 == "01d968a7970b029c071b29f060abf6104b66168dedf2ff3b1a0290a545739fff"


def test_first_use_downloads_and_keeps_the_file(server: ModelServer, tmp_path: Path) -> None:
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1
    assert cached_file(tmp_path).read_bytes() == server.body
    assert [path.name for path in cached_file(tmp_path).parent.iterdir()] == ["tokenizer.json"]


def test_later_use_reads_the_kept_file(server: ModelServer, tmp_path: Path) -> None:
    subword.count_tokens("ab")
    forget_loaded_models()
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1


def test_a_deleted_kept_file_is_downloaded_again(server: ModelServer, tmp_path: Path) -> None:
    subword.count_tokens("ab")
    cached_file(tmp_path).unlink()
    assert subword.count_tokens("ab") == 2
    assert server.hits == 2


def test_the_cache_is_under_home_when_xdg_cache_home_is_not_set(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("XDG_CACHE_HOME")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body


def test_an_empty_xdg_cache_home_is_ignored(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_CACHE_HOME", "")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION).is_dir()


def test_a_download_with_another_hash_is_refused_and_not_kept(server: ModelServer, tmp_path: Path) -> None:
    server.body += b" "
    with pytest.raises(ValueError, match=r"has SHA-256 [0-9a-f]{64}; expected " + subword._SHA256):
        subword.count_tokens("ab")
    assert not (tmp_path / "cache").exists()
    with pytest.raises(ValueError):
        subword.count_tokens("ab")
    assert server.hits == 2


def test_a_relative_xdg_cache_home_is_ignored(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("XDG_CACHE_HOME", "relative")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body
    assert list(work.iterdir()) == []


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows reads a rooted path without a drive as relative")
@pytest.mark.parametrize("value", ["/cache", "/:/"])
def test_a_rooted_xdg_cache_home_without_a_drive_is_ignored_on_windows(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_CACHE_HOME", value)
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body


def test_an_absolute_xdg_cache_home_is_used(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    subword.count_tokens("ab")
    assert cached_file(tmp_path).read_bytes() == server.body
    assert not (tmp_path / "home").exists()


def test_the_hash_error_names_the_source_and_both_hashes(server: ModelServer) -> None:
    server.body += b" "
    actual = hashlib.sha256(server.body).hexdigest()
    with pytest.raises(ValueError) as error:
        subword.encode("ab")
    assert str(error.value) == f"{server.url} has SHA-256 {actual}; expected {subword._SHA256}"


def test_a_kept_file_with_another_hash_is_refused_and_not_replaced(server: ModelServer, tmp_path: Path) -> None:
    cached_file(tmp_path).parent.mkdir(parents=True)
    cached_file(tmp_path).write_bytes(b"damaged")
    with pytest.raises(ValueError, match=re.escape(str(cached_file(tmp_path)))):
        subword.count_tokens("ab")
    assert server.hits == 0
    assert cached_file(tmp_path).read_bytes() == b"damaged"


def test_a_folder_at_the_cache_path_is_an_error_and_starts_no_download(server: ModelServer, tmp_path: Path) -> None:
    cached_file(tmp_path).mkdir(parents=True)
    with pytest.raises(OSError):
        subword.count_tokens("ab")
    assert server.hits == 0


@pytest.mark.parametrize(
    "call",
    [
        lambda: subword.encode("ab"),
        lambda: subword.count_tokens("ab"),
    ],
    ids=["encode", "count_tokens"],
)
def test_without_the_tokenizers_package_the_error_names_the_install_command(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, call: Any
) -> None:
    monkeypatch.setitem(sys.modules, "tokenizers", None)
    with pytest.raises(ImportError) as error:
        call()
    assert str(error.value) == f"openodia.subword needs the tokenizers package. Install it with: {INSTALL}"
    assert server.hits == 0
    assert not isinstance(error.value.__cause__, type(None))
