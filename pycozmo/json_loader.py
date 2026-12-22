"""

JSON reading functions for files containing non-standard comments

"""

import json
import os
from typing import Any


def load_json_file(filename: str) -> Any:
    """ Load a JSON file that may contain // comments. """
    with open(filename, 'r') as f:
        filtered_json = ''
        for line in f.readlines():
            # get all characters before '//'
            filtered_json += line.split('//')[0]
        return json.loads(filtered_json)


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
