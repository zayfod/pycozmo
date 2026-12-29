"""Exercise resource installation without a network connection or Cozmo assets."""

from collections.abc import Callable
from functools import partial
import hashlib
import io
import os
from pathlib import Path
from typing import Any
from unittest.mock import patch
import zipfile

import pytest

from pycozmo import util
from pycozmo.tools import resources


CODEBOOKS = b"synthetic codebook fixture"


@pytest.fixture(autouse=True)
def expected_codebook_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resources, "CODEBOOKS_SHA256", hashlib.sha256(CODEBOOKS).hexdigest())


def zipped(files: dict[str, bytes]) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, content in files.items():
            archive.writestr(name, content)
    return data.getvalue()


def test_retry_failed_sound_extraction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    marker = "assets/resources.txt"
    sound = "assets/cozmo_resources/sound/AudioAssets.zip"
    obb = "Android/obb/com.anki.cozmo/main.1204.com.anki.cozmo.obb"
    partial = zipped({obb: zipped({marker: b"index", sound: b"incomplete"})})
    complete = zipped({obb: zipped({marker: b"index", sound: zipped({"sample.txt": b"ok"})})})
    codebooks = util.get_wwise_codebooks_path()
    codebooks.parent.mkdir(parents=True)
    codebooks.write_bytes(CODEBOOKS)
    sentinel = util.get_cozmo_asset_dir() / "user-file.txt"
    sentinel.write_bytes(b"preserve me")

    with patch("urllib.request.urlopen", side_effect=[io.BytesIO(partial), io.BytesIO(complete)]):
        with pytest.raises(SystemExit) as failed:
            resources.do_download()
        assert failed.value.code == 5
        assert not (tmp_path / marker).exists()
        assert sentinel.read_bytes() == b"preserve me"
        resources.do_download()

    assert (util.get_cozmo_sound_dir() / "sample.txt").read_bytes() == b"ok"
    assert (util.get_cozmo_asset_dir() / "resources.txt").read_bytes() == b"index"
    assert sentinel.read_bytes() == b"preserve me"


def test_existing_resources_not_modified(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    codebooks = util.get_wwise_codebooks_path()
    codebooks.parent.mkdir(parents=True)
    codebooks.write_bytes(CODEBOOKS)
    marker = util.get_cozmo_asset_dir() / "resources.txt"
    marker.write_bytes(b"existing index")

    with patch.object(Path, "unlink") as unlink, patch.object(resources, "download_resources") as download, \
            patch.object(resources, "download_codebooks") as download_codebooks:
        with pytest.raises(SystemExit) as already_available:
            resources.do_download()
        assert already_available.value.code == 1
        unlink.assert_not_called()
        download.assert_not_called()
        download_codebooks.assert_not_called()

    assert marker.read_bytes() == b"existing index"
    assert codebooks.read_bytes() == CODEBOOKS


def test_cleanup_failure_preserves_original_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    with patch.object(resources, "download_resources", side_effect=SystemExit(5)):
        with patch.object(Path, "unlink", side_effect=PermissionError("marker locked")):
            with pytest.raises(SystemExit) as failed:
                resources.do_download()
    assert failed.value.code == 5
    assert "marker locked" in capsys.readouterr().err


@pytest.mark.parametrize("content", [None, b"damaged codebooks", CODEBOOKS])
def test_codebook_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                         capsys: pytest.CaptureFixture[str], content: bytes | None) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    codebooks = util.get_wwise_codebooks_path()
    codebooks.parent.mkdir(parents=True)
    (util.get_cozmo_asset_dir() / "resources.txt").write_bytes(b"index")
    if content is not None:
        codebooks.write_bytes(content)

    resources.do_status()
    output = capsys.readouterr().out
    if content is None:
        assert "WWise Vorbis codebooks NOT found" in output
    elif content == CODEBOOKS:
        assert "WWise Vorbis codebooks found" in output
    else:
        assert "WWise Vorbis codebooks invalid" in output


@pytest.mark.parametrize("downloaded", [CODEBOOKS, b"another damaged file", None])
def test_repair_invalid_codebooks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, downloaded: bytes | None) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    codebooks = util.get_wwise_codebooks_path()
    codebooks.parent.mkdir(parents=True)
    codebooks.write_bytes(b"original damaged codebooks")
    marker = util.get_cozmo_asset_dir() / "resources.txt"
    marker.write_bytes(b"existing index")

    with patch("urllib.request.urlopen", return_value=io.BytesIO(downloaded or b""),
               side_effect=OSError("offline") if downloaded is None else None) as download:
        if downloaded == CODEBOOKS:
            resources.do_download()
            assert codebooks.read_bytes() == CODEBOOKS
        else:
            with pytest.raises(SystemExit) as failed:
                resources.do_download()
            assert failed.value.code == 6
            assert codebooks.read_bytes() == b"original damaged codebooks"
        download.assert_called_once_with(resources.CODEBOOKS_URL)
    assert marker.read_bytes() == b"existing index"
    assert not codebooks.with_suffix(".tmp").exists()


def denied_codebook_stat(codebooks: Path, original: Callable[..., os.stat_result], path: Any,
                         *args: Any, **kwargs: Any) -> os.stat_result:
    if path == codebooks:
        raise PermissionError("codebooks inaccessible")
    return original(path, *args, **kwargs)


def test_codebook_stat_permission_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    codebooks = util.get_wwise_codebooks_path()
    codebooks.parent.mkdir(parents=True)
    (util.get_cozmo_asset_dir() / "resources.txt").write_bytes(b"index")
    codebooks.write_bytes(b"damaged codebooks")

    with patch("os.stat", side_effect=partial(denied_codebook_stat, codebooks, os.stat)):
        resources.do_status()
        assert "WWise Vorbis codebooks NOT found" in capsys.readouterr().out

        with patch.object(resources, "download_codebooks", return_value=False) as download:
            with pytest.raises(SystemExit) as failed:
                resources.do_download()
            assert failed.value.code == 6
            download.assert_called_once_with(codebooks)
        assert "ERROR: Codebook download failed." in capsys.readouterr().out
