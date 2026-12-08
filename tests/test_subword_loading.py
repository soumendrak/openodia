import errno
import hashlib
import http.server
import os
import re
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from openodia import subword

from .subword_support import byte_model_json, forget_loaded_models

pytest.importorskip("tokenizers")

REVISION = "93df154cbc9dbf038a222c010d9b43906a8a72c3"
POSIX_SPACES = pytest.mark.skipif(
    sys.platform == "win32", reason="Windows does not keep a leading or trailing space in a path"
)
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
    monkeypatch.delenv(subword.FILE_ENV, raising=False)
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
    assert subword.FILE_ENV == "OPENODIA_SUBWORD_FILE"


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


def test_a_tilde_in_xdg_cache_home_is_not_expanded_and_the_value_is_ignored(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("XDG_CACHE_HOME", "~/c")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body
    assert not (tmp_path / "home" / "c").exists()
    assert list(work.iterdir()) == []


@pytest.mark.parametrize("value", ["~/x", "$HOME/x", "${HOME}/x", " /abs/x"])
def test_a_relative_xdg_cache_home_value_is_ignored_as_written(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str
) -> None:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    text = value.replace("/abs/x", str(tmp_path / "abs" / "x"))
    monkeypatch.setenv("XDG_CACHE_HOME", text)
    subword.count_tokens("ab")
    assert (tmp_path / "home" / ".cache" / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body
    assert not (tmp_path / "home" / "x").exists()
    assert not (tmp_path / "abs").exists()
    assert list(work.iterdir()) == []


@POSIX_SPACES
def test_a_trailing_space_in_an_absolute_xdg_cache_home_is_part_of_the_folder_name(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    spaced = tmp_path / "abs "
    monkeypatch.setenv("XDG_CACHE_HOME", str(spaced))
    subword.count_tokens("ab")
    assert (spaced / "openodia" / "subword" / REVISION / "tokenizer.json").read_bytes() == server.body
    assert not (tmp_path / "abs").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX symbolic link and POSIX handling of ..")
def test_a_dotdot_after_a_symbolic_link_in_xdg_cache_home_keeps_the_file_where_the_kernel_resolves_it(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    (tmp_path / "real" / "sub").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "real" / "sub")
    monkeypatch.setenv("XDG_CACHE_HOME", f"{tmp_path / 'link'}/../cache")
    assert subword.count_tokens("ab") == 2
    kept = tmp_path / "real" / "cache" / "openodia" / "subword" / REVISION / "tokenizer.json"
    assert kept.read_bytes() == server.body
    assert not (tmp_path / "cache").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX lets mkdir make a missing folder before ..")
def test_a_missing_folder_before_dotdot_in_xdg_cache_home_is_made_before_the_download(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setenv("XDG_CACHE_HOME", f"{tmp_path / 'missing'}/../cache")
    assert subword.count_tokens("ab") == 2
    kept = tmp_path / "cache" / "openodia" / "subword" / REVISION / "tokenizer.json"
    assert kept.read_bytes() == server.body
    forget_loaded_models()
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX symbolic link")
@pytest.mark.parametrize(
    ("folders", "depth"),
    [
        pytest.param((), 0, id="cache-root"),
        pytest.param(("openodia",), 1, id="openodia"),
        pytest.param(("openodia", "subword"), 2, id="subword"),
        pytest.param(("openodia", "subword", REVISION), 3, id="version"),
    ],
)
def test_a_symbolic_link_at_each_cache_folder_keeps_the_file_in_the_link_target(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, folders: tuple[str, ...], depth: int
) -> None:
    link = (tmp_path / "cache").joinpath(*folders)
    link.parent.mkdir(parents=True, exist_ok=True)
    store = tmp_path / "store"
    store.mkdir()
    link.symlink_to(store, target_is_directory=True)
    assert subword.count_tokens("ab") == 2
    kept = store.joinpath(*("openodia", "subword", REVISION, "tokenizer.json")[depth:])
    assert kept.read_bytes() == server.body
    assert link.is_symlink()
    forget_loaded_models()
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX symbolic link")
def test_a_dangling_symbolic_link_at_the_cache_file_is_replaced_by_the_download(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = cached_file(tmp_path)
    target.parent.mkdir(parents=True)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    target.symlink_to(elsewhere / "missing.json")
    assert subword.count_tokens("ab") == 2
    assert not target.is_symlink()
    assert target.read_bytes() == server.body
    assert list(elsewhere.iterdir()) == []
    forget_loaded_models()
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1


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


def test_the_download_works_when_the_temp_folder_is_on_another_file_system(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    real = os.replace

    def same_file_system_only(source: Any, target: Any) -> None:
        if Path(source).parent != Path(target).parent:
            raise OSError(errno.EXDEV, "Invalid cross-device link", str(source))
        real(source, target)

    other = tmp_path / "other-file-system"
    other.mkdir()
    monkeypatch.setattr(os, "replace", same_file_system_only)
    monkeypatch.setenv("TMPDIR", str(other))
    monkeypatch.setattr(tempfile, "tempdir", str(other))
    assert subword.count_tokens("ab") == 2
    assert cached_file(tmp_path).read_bytes() == server.body
    assert list(other.iterdir()) == []


def test_the_tokenizer_is_built_from_the_bytes_that_were_hashed(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    local = tmp_path / "local.json"
    local.write_bytes(server.body)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    swapped = byte_model_json(merges=True)
    expected = subword.encode("abcd ab")
    forget_loaded_models()
    real = Path.read_bytes

    def read_then_swap(self: Path) -> bytes:
        data = real(self)
        if self == local:
            local.write_text(swapped, encoding="utf-8")
        return data

    monkeypatch.setattr(Path, "read_bytes", read_then_swap)
    assert subword.encode("abcd ab") == expected
    assert local.read_text(encoding="utf-8") == swapped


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


def test_a_missing_page_is_an_os_error_that_names_the_url_and_the_variable(server: ModelServer, tmp_path: Path) -> None:
    server.mode = "missing"
    with pytest.raises(OSError) as error:
        subword.count_tokens("ab")
    pattern = (
        re.escape(f"cannot download {server.url}: ")
        + r"HTTP Error 404: [A-Za-z ]+"
        + re.escape(f". Set {subword.FILE_ENV} to a local copy of tokenizer.json.")
    )
    assert re.fullmatch(pattern, str(error.value))
    assert isinstance(error.value.__cause__, urllib.error.HTTPError)
    assert error.value.__cause__.code == 404
    assert not (tmp_path / "cache").exists()


def test_a_cut_download_is_an_os_error_and_is_not_kept(server: ModelServer, tmp_path: Path) -> None:
    server.mode = "short"
    with pytest.raises(OSError, match="cannot download"):
        subword.count_tokens("ab")
    assert not (tmp_path / "cache").exists()


def test_an_unreachable_server_is_an_os_error(server: ModelServer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(subword, "_URL", "http://127.0.0.1:9/tokenizer.json")
    with pytest.raises(OSError, match="cannot download http://127.0.0.1:9/tokenizer.json"):
        subword.count_tokens("ab")


def test_the_download_has_a_time_limit(server: ModelServer, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[Any] = []
    real = urllib.request.urlopen

    def spy(url: str, *args: Any, **kwargs: Any) -> Any:
        seen.append(kwargs.get("timeout"))
        return real(url, *args, **kwargs)

    monkeypatch.setattr(urllib.request, "urlopen", spy)
    subword.count_tokens("ab")
    assert len(seen) == 1
    assert isinstance(seen[0], int | float)
    assert seen[0] == 60


def test_the_temporary_file_of_a_download_has_the_part_suffix(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[str] = []
    real = tempfile.mkstemp

    def spy(*args: Any, **kwargs: Any) -> Any:
        result = real(*args, **kwargs)
        seen.append(Path(result[1]).suffix)
        return result

    monkeypatch.setattr(tempfile, "mkstemp", spy)
    assert subword.count_tokens("ab") == 2
    assert seen == [".part"]


def test_a_folder_at_the_cache_path_is_an_error_and_starts_no_download(server: ModelServer, tmp_path: Path) -> None:
    cached_file(tmp_path).mkdir(parents=True)
    with pytest.raises(OSError):
        subword.count_tokens("ab")
    assert server.hits == 0


def test_a_failed_write_leaves_no_file(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def refuse(source: Any, target: Any) -> None:
        raise PermissionError("no write")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(PermissionError):
        subword.count_tokens("ab")
    assert list((tmp_path / "cache").rglob("*.*")) == []


def test_the_variable_points_to_a_local_file(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    local = tmp_path / "local.json"
    local.write_bytes(server.body)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    assert subword.count_tokens("ab") == 2
    assert server.hits == 0
    assert not (tmp_path / "cache").exists()


def test_a_tilde_in_the_variable_is_not_expanded(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    (tmp_path / "home").mkdir()
    (tmp_path / "home" / "m.json").write_bytes(server.body)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setenv(subword.FILE_ENV, "~/m.json")
    with pytest.raises(FileNotFoundError, match="m.json"):
        subword.count_tokens("ab")
    assert server.hits == 0


@pytest.mark.parametrize(
    "value",
    [
        "~/x",
        "$HOME/x",
        "${HOME}/x",
        pytest.param(" /abs/x", marks=POSIX_SPACES),
        pytest.param("/abs/x ", marks=POSIX_SPACES),
    ],
)
def test_a_file_variable_value_is_used_as_written(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, value: str
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    (home / "x").write_bytes(server.body)
    (tmp_path / "abs").mkdir()
    (tmp_path / "abs" / "x").write_bytes(server.body)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    text = value.replace("/abs/x", str(tmp_path / "abs" / "x"))
    monkeypatch.setenv(subword.FILE_ENV, text)
    with pytest.raises(FileNotFoundError):
        subword.count_tokens("ab")
    assert server.hits == 0


@pytest.mark.skipif(sys.platform == "win32", reason="needs a POSIX symbolic link and POSIX handling of ..")
def test_a_dotdot_in_the_file_variable_is_not_normalized(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / "real" / "sub").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "real" / "sub")
    (tmp_path / "m.json").write_bytes(server.body)
    monkeypatch.setenv(subword.FILE_ENV, f"{tmp_path / 'link'}/../m.json")
    with pytest.raises(FileNotFoundError):
        subword.count_tokens("ab")
    assert server.hits == 0


def test_the_variable_beats_a_kept_file(server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    cached_file(tmp_path).parent.mkdir(parents=True)
    cached_file(tmp_path).write_bytes(b"damaged")
    local = tmp_path / "local.json"
    local.write_bytes(server.body)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    assert subword.count_tokens("ab") == 2


def test_a_local_file_with_another_hash_is_refused(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    local = tmp_path / "local.json"
    local.write_bytes(server.body + b" ")
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    with pytest.raises(ValueError, match=re.escape(f"{local} has SHA-256 ")):
        subword.count_tokens("ab")
    assert server.hits == 0


@pytest.mark.parametrize("side", ["before", "after"])
def test_a_verified_local_file_is_parsed_as_written_without_a_strip(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, side: str
) -> None:
    nbsp = "\u00a0".encode()
    data = nbsp + server.body if side == "before" else server.body + nbsp
    local = tmp_path / "local.json"
    local.write_bytes(data)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    monkeypatch.setattr(subword, "_SHA256", hashlib.sha256(data).hexdigest())
    with pytest.raises(Exception, match="expected value|trailing characters"):
        subword.count_tokens("ab")
    assert server.hits == 0


def test_a_verified_local_file_with_a_leading_bom_is_parsed_as_written(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = b"\xef\xbb\xbf" + server.body
    local = tmp_path / "local.json"
    local.write_bytes(data)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    monkeypatch.setattr(subword, "_SHA256", hashlib.sha256(data).hexdigest())
    with pytest.raises(Exception, match="expected value"):
        subword.count_tokens("ab")
    assert server.hits == 0


def test_a_missing_local_file_is_an_error_and_starts_no_download(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(subword.FILE_ENV, str(tmp_path / "none.json"))
    with pytest.raises(FileNotFoundError, match="none.json"):
        subword.count_tokens("ab")
    assert server.hits == 0


def test_an_empty_variable_is_the_same_as_no_variable(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv(subword.FILE_ENV, "")
    assert subword.count_tokens("ab") == 2
    assert server.hits == 1


def test_the_file_is_read_once_for_the_hash_and_the_tokenizer(
    server: ModelServer, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    local = tmp_path / "local.json"
    local.write_bytes(server.body)
    monkeypatch.setenv(subword.FILE_ENV, str(local))
    reads: list[Path] = []
    real = Path.read_bytes

    def counting(self: Path) -> bytes:
        reads.append(self)
        return real(self)

    monkeypatch.setattr(Path, "read_bytes", counting)
    subword.count_tokens("ab")
    subword.count_tokens("cd")
    assert reads == [local]


@pytest.mark.parametrize(
    "call",
    [
        lambda: subword.encode("ab"),
        lambda: subword.tokenize("ab"),
        lambda: subword.decode([1]),
        lambda: subword.count_tokens("ab"),
        lambda: subword.count_tokens(["ab"], per_word=True),
        lambda: subword.chunk("ab", 1),
    ],
    ids=["encode", "tokenize", "decode", "count_tokens", "count_tokens_per_word", "chunk"],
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
