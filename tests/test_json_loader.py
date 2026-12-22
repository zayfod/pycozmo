from pathlib import Path

from pycozmo.json_loader import find_file, index_files


def test_index_files_matches_find_file(tmp_path: Path) -> None:
    for name in ("a/one.json", "a/b/two.json", "c/one.json", "three.json"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}")
    index = index_files(str(tmp_path))
    assert set(index) == {"one.json", "two.json", "three.json"}
    for name, path_str in index.items():
        assert path_str == find_file(str(tmp_path), name)
