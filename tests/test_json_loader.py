from functools import partial
from pathlib import Path

import pytest

from pycozmo import json_loader

from pycozmo.json_loader import find_file, index_files, load_json_file


def test_index_files_matches_find_file(tmp_path: Path) -> None:
    for name in ("a/one.json", "a/b/two.json", "c/one.json", "three.json"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
    index = index_files(str(tmp_path))
    assert set(index) == {"one.json", "two.json", "three.json"}
    for name, path_str in index.items():
        assert path_str == find_file(str(tmp_path), name)


def test_load_json_file_preserves_slashes_inside_strings(tmp_path: Path) -> None:
    path = tmp_path / "resources.json"
    path.write_text(r"""{
        // A full-line comment with a "quote".
        "image": "https://example.org/images/face.png", // an inline comment
        "label": "say \"hi\" // bye",
        "path": "a\\", // an escaped backslash before the closing quote
        "//": "//"
    }""")
    assert load_json_file(str(path)) == {
        "image": "https://example.org/images/face.png",
        "label": 'say "hi" // bye',
        "path": "a\\",
        "//": "//",
    }


@pytest.mark.parametrize("default_encoding", ["cp1252", "ascii"])
def test_load_json_file_uses_utf8(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, default_encoding: str) -> None:
    path = tmp_path / "resources.json"
    path.write_text('{"label": "café // crème"} // commentaire: naïve\n', encoding="utf-8")
    # Emulate a platform's default encoding without depending on installed locales.
    monkeypatch.setattr(json_loader, "open", partial(open, encoding=default_encoding), raising=False)
    assert load_json_file(str(path)) == {"label": "café // crème"}
