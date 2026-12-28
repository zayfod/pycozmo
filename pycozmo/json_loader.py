"""

JSON reading functions for files containing non-standard comments

"""

import json
import os
import re
from typing import Any


# Match complete quoted strings first; only remove // outside them.
_JSON_STRING_OR_COMMENT = re.compile(r'("(?:[^"\\\r\n]|\\.)*")|//[^\r\n]*')


def load_json_file(filename: str) -> Any:
    """ Load UTF-8 JSON with // line comments, preserving slashes inside quoted strings. """
    with open(filename, 'r', encoding='utf-8') as f:
        return json.loads(_JSON_STRING_OR_COMMENT.sub(r'\1', f.read()))


def get_json_files(resource_dir: str, base_names: list[str]) -> list[str]:
    """ Return the JSON files at the given paths under a resource directory, searching directories. """
    file_addr = []

    for name in base_names:
        if name[0] == '/':
            name = name[1:]
        addr = os.path.join(resource_dir, name)
        if os.path.isdir(addr):
            for root, _, files in os.walk(addr):
                for name in files:
                    if name.endswith('.json'):
                        file_addr.append(os.path.join(root, name))

        elif addr.endswith('.json'):
            file_addr.append(addr)

    return file_addr


def find_file(directory: str, name: str) -> str | None:
    """ Return the path of a file with the given name under a directory, or None. """
    for root, _, files in os.walk(directory):
        if name in files:
            return os.path.join(root, name)
    return None


def index_files(directory: str) -> dict[str, str]:
    """ Return the paths of all files under a directory, by file name. The first file with a name is used. """
    index: dict[str, str] = {}
    for root, _, files in os.walk(directory):
        for name in files:
            index.setdefault(name, os.path.join(root, name))
    return index
