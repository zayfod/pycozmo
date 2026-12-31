"""Exercise resource installation without a network connection or Cozmo assets."""

import io
from pathlib import Path
from unittest.mock import patch
import zipfile

import numpy as np
import pytest

from pycozmo import markers
from pycozmo import util
from pycozmo.tools import resources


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
    codebooks.touch()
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
    codebooks.touch()
    marker = util.get_cozmo_asset_dir() / "resources.txt"
    marker.write_bytes(b"existing index")

    with patch.object(Path, "unlink") as unlink, patch.object(resources, "download_resources") as download:
        with pytest.raises(SystemExit) as already_available:
            resources.do_download()
        assert already_available.value.code == 1
        unlink.assert_not_called()
        download.assert_not_called()

    assert marker.read_bytes() == b"existing index"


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


def install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, apk: bytes | None) -> None:
    """ Install resources from an archive with the APK, or without it. """
    monkeypatch.setenv("PYCOZMO_DIR", str(tmp_path))
    obb = "Android/obb/com.anki.cozmo/main.1204.com.anki.cozmo.obb"
    sound = "assets/cozmo_resources/sound/AudioAssets.zip"
    files = {obb: zipped({"assets/resources.txt": b"index", sound: zipped({"sample.txt": b"ok"})})}
    if apk is not None:
        files["com.anki.cozmo.apk"] = apk
    with patch("urllib.request.urlopen", return_value=io.BytesIO(zipped(files))):
        resources.download_resources(util.get_cozmo_asset_dir())


def test_marker_library_saved_from_the_apk(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    library = markers.MarkerLibrary(
        probes=np.zeros((1, 4), np.uint8), labels=np.zeros(1, np.int16), types=np.zeros(1, np.int32),
        orientations=np.zeros(1, np.float32), corner_orders=np.zeros((1, 4), np.int32),
        centers_x=np.zeros(4, np.float32), centers_y=np.zeros(4, np.float32),
        offsets_x=np.zeros(5, np.float32), offsets_y=np.zeros(5, np.float32))
    apks: list[Path] = []

    def extract(apk: Path) -> markers.MarkerLibrary:
        apks.append(apk)
        with zipfile.ZipFile(apk) as z:
            assert z.read("classes.dex") == b"app"
        return library

    with patch.object(markers, "extract_marker_library_from_apk", side_effect=extract):
        install(tmp_path, monkeypatch, zipped({"classes.dex": b"app"}))

    assert [apk.name for apk in apks] == ["com.anki.cozmo.apk"]
    assert not (util.get_cozmo_asset_dir() / "obb").exists()
    saved = markers.load_marker_library()
    assert saved.probes.shape == (1, 4)


def test_resources_installed_without_the_marker_library(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install(tmp_path, monkeypatch, None)

    assert "Marker library extraction failed" in capsys.readouterr().out
    assert (util.get_cozmo_sound_dir() / "sample.txt").read_bytes() == b"ok"
    assert not (util.get_cozmo_asset_dir() / markers.LIBRARY_FILENAME).exists()
