"""

Cozmo resource manager.

"""

import sys
import os
import hashlib
import urllib.request
import zipfile
import argparse
import pathlib
import shutil

import pycozmo
from pycozmo import markers


OBB_URL = "https://media.githubusercontent.com/media/cristobalraya/cozmo-archive/" \
          "master/applications/com.anki.cozmo_3.4.0-1204_plus_OBB.zip"

# WWise Vorbis codebooks from ww2ogg, pinned to a commit and checked by hash.
CODEBOOKS_URL = "https://raw.githubusercontent.com/hcs64/ww2ogg/f06705cb6f5af57e85759ceec10f8cf48457b17f/" \
                "packed_codebooks_aoTuV_603.bin"
CODEBOOKS_SHA256 = "00a93eab267d281401b1efd54e888a2e183299b9e6c446c48d09f701a89d9d27"


def download(fspec: pathlib.Path, url: str = OBB_URL) -> bool:
    try:
        with urllib.request.urlopen(url) as response, open(fspec, "wb") as f:
            while True:
                data = response.read(8192)
                if not data:
                    break
                f.write(data)
        return True
    except Exception:
        return False


def extract(fspec: pathlib.Path, dspec: pathlib.Path) -> bool:
    """ Extract an archive to a directory. """
    try:
        os.makedirs(str(dspec))
    except FileExistsError:
        pass
    try:
        with zipfile.ZipFile(str(fspec), "r") as f:
            f.extractall(str(dspec))
        return True
    except Exception:
        return False


def download_codebooks(fspec: pathlib.Path) -> bool:
    """ Download the WWise Vorbis codebooks and check their hash. """
    os.makedirs(fspec.parent, exist_ok=True)
    tmp_fspec = fspec.with_suffix(".tmp")
    if not download(tmp_fspec, CODEBOOKS_URL):
        return False
    with open(tmp_fspec, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != CODEBOOKS_SHA256:
        os.remove(tmp_fspec)
        return False
    os.replace(tmp_fspec, fspec)
    return True


def save_marker_library(apk: pathlib.Path, asset_dir: pathlib.Path) -> bool:
    """ Save the marker library, compiled into the engine of the application, with the resources. """
    try:
        library = markers.extract_marker_library_from_apk(apk)
        fspec = asset_dir / markers.LIBRARY_FILENAME
        os.makedirs(fspec.parent, exist_ok=True)
        library.save(str(fspec))
        return True
    except (OSError, ValueError) as e:
        print(f"WARNING: Marker library extraction failed: {e}. Markers will not be recognized.")
        return False


def do_status() -> None:
    """ Check whether resources are available. """
    asset_dir = pycozmo.util.get_cozmo_asset_dir()
    codebooks = pycozmo.util.get_wwise_codebooks_path()
    if os.path.exists(codebooks):
        print(f"WWise Vorbis codebooks found in {codebooks}")
    else:
        print(f"WWise Vorbis codebooks NOT found in {codebooks}. Most animation sounds will not play.")
    library = asset_dir / markers.LIBRARY_FILENAME
    if os.path.exists(library):
        print(f"Marker library found in {library}")
    else:
        print(f"Marker library NOT found in {library}. Markers will not be recognized.")
    if os.path.exists(asset_dir / "resources.txt"):
        print(f"Resources found in {asset_dir}")
    else:
        print(f"Resources NOT found in {asset_dir}")
        sys.exit(1)


def do_download() -> None:
    """ Download and extract resources and the WWise Vorbis codebooks. """

    asset_dir = pycozmo.util.get_cozmo_asset_dir()
    codebooks = pycozmo.util.get_wwise_codebooks_path()
    resources_available = os.path.exists(asset_dir / "resources.txt")
    codebooks_available = os.path.exists(codebooks)

    if resources_available and codebooks_available:
        print(f"Resources already available in {asset_dir}")
        sys.exit(1)

    if not resources_available:
        try:
            download_resources(asset_dir)
        except (OSError, SystemExit, KeyboardInterrupt):
            # The archive can create this marker before sound extraction finishes.
            try:
                (asset_dir / "resources.txt").unlink(missing_ok=True)
            except OSError as e:
                print(f"ERROR: Failed to remove the incomplete installation marker: {e}", file=sys.stderr)
            raise

    if not codebooks_available:
        print("Downloading WWise Vorbis codebooks...")
        if not download_codebooks(codebooks):
            print("ERROR: Codebook download failed.")
            sys.exit(6)
        print(f"WWise Vorbis codebooks downloaded successfully in {codebooks}")


def download_resources(asset_dir: pathlib.Path) -> None:
    """ Download and extract Cozmo resources. """

    resource_file = asset_dir / "obb.zip"

    # Create directory structure.
    try:
        os.makedirs(asset_dir)
    except FileExistsError:
        pass

    print("Downloading...")

    res = download(resource_file)
    if not res:
        print("ERROR: Download failed.")
        sys.exit(2)

    print("Extracting...")

    res = extract(
        resource_file,
        asset_dir / "obb")
    if not res:
        print("ERROR: Extraction failed.")
        sys.exit(3)
    os.remove(str(resource_file))

    res = extract(
        asset_dir / "obb" / "Android" / "obb" / "com.anki.cozmo" / "main.1204.com.anki.cozmo.obb",
        asset_dir / "..")
    if not res:
        print("ERROR: Secondary extraction failed.")
        sys.exit(4)
    # The marker library is not in the OBB but in the application itself.
    save_marker_library(asset_dir / "obb" / "com.anki.cozmo.apk", asset_dir)
    shutil.rmtree(asset_dir / "obb")

    res = extract(
        asset_dir / "cozmo_resources" / "sound" / "AudioAssets.zip",
        asset_dir / "cozmo_resources" / "sound")
    if not res:
        print("ERROR: Sound extraction failed.")
        sys.exit(5)

    print(f"Resources downloaded successfully in {asset_dir}")


def do_remove() -> None:
    """ Remove resources. """

    asset_dir = pycozmo.util.get_cozmo_asset_dir()

    # Check whether resources exist.
    if not os.path.exists(asset_dir / "resources.txt"):
        print(f"Resources NOT available in {asset_dir}")
        sys.exit(1)

    shutil.rmtree(asset_dir)

    print(f"Resources successfully removed from {asset_dir}")


def parse_args() -> argparse.Namespace:
    """ Parse command-line arguments. """
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="cmd")
    subparsers.add_parser("status", help="show resource status")
    subparsers.add_parser("download", help="download and extract resources")
    subparsers.add_parser("remove", help="remove resources")
    args = parser.parse_args()
    if not args.cmd:
        print(parser.format_usage())
        sys.exit(1)
    return args


def main() -> None:

    # Parse command-line.
    args = parse_args()

    if args.cmd == "status":
        do_status()
    elif args.cmd == "download":
        do_download()
    elif args.cmd == "remove":
        do_remove()
    else:
        assert False


if __name__ == '__main__':
    main()
