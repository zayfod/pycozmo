AGENTS.md
=========

Guidance for coding agents working on PyCozmo. See also [CONTRIBUTING.md](CONTRIBUTING.md).

PyCozmo is a pure-Python library that talks to the Anki/DDL Cozmo robot directly over Wi-Fi (UDP), replacing the
Cozmo app. Keep it pure Python: no compiled extensions.


Setup and checks
----------------

```
pip install -e . --group dev
ruff check
mypy
pytest
```

All three must pass. CI runs them with Python 3.11 to 3.15 on Linux, and a subset of these versions on Windows
and macOS.

- Lines are at most 120 characters.
- Type hints use Python 3.11+ syntax (`list[int]`, `X | None`). mypy runs in strict mode, so every function needs
  type hints.
- Remove stale `__pycache__` directories if tests behave unexpectedly after switching branches.


Code layout
-----------

- `pycozmo/conn.py`, `frame.py`, `window.py`: UDP transport and reliable delivery.
- `pycozmo/protocol_declaration.py`: message definitions. `pycozmo/protocol_encoder.py` is generated from it; never
  edit it by hand. Regenerate it with `python -m pycozmo.tools.protocol_generator`.
- `pycozmo/client.py`: the high-level API. `event.py`: events and dispatching.
- `pycozmo/anim*.py`, `procedural_face.py`, `audio.py`: animations, faces and audio.
- `pycozmo/audiokinetic/`: WWise soundbanks and WEM audio decoding.
- `pycozmo/CozmoAnim/`: generated FlatBuffers code, excluded from linting.
- `pycozmo/tools/`: command-line tools, installed as `pycozmo_*` commands through `[project.scripts]` in
  `pyproject.toml`. `pycozmo/tools/protocol_generator.py` is a development tool and is not installed as a command.
- `examples/`: runnable scripts.
- `tests/`: pytest tests, laid out like the package. Shared test helpers are modules in `tests/`.
- `docs/`: protocol and hardware notes in Markdown. `docs/source/`: Sphinx API docs.

Order each module as: module docstring, imports (standard library, third-party, local, separated by blank lines),
`__all__`, constants, variables, classes, functions. Import PyCozmo modules one per line (`from . import event`,
`from pycozmo import robot`), not several in one statement.


Conventions
-----------

- Every library change adds a short entry to the "Unreleased" section of [CHANGES.md](CHANGES.md). Credit outside
  contributors there ("thanks to Name / login") and with a `Co-authored-by` trailer.
- Documentation for a change goes in the same pull request. Keep docs high-level and short.
- Add a test for every fix. Tests must not need a robot or the Cozmo resources; tests that use the resources are
  skipped when they are absent.
- Write tests in pytest style: plain `assert` statements, `pytest.raises()`, `pytest.approx()` and fixtures, not
  `unittest.TestCase`.
- Keep public API changes deliberate and listed in CHANGES.md.
- Don't use nested functions. Use methods or module-level functions instead.
- Never add links to agent sessions (such as Claude Code session URLs or `Claude-Session:` trailers) to pull
  requests or commit messages.
- Never add "Generated with Claude Code" lines to commit messages or pull requests. Credit an agent only with a
  `Co-authored-by` trailer in commit messages.


Robot and resources
-------------------

- `pycozmo_resources download` downloads Cozmo's resources (animations, sounds) and the WWise Vorbis codebooks.
  `PYCOZMO_DIR` selects where they are stored.
- Behavior on the robot should be verified on a robot when possible. Before moving the robot, check that it is not on
  its charger (`Client.robot_on_charger`). Pose and battery readings take 1-2 seconds after connecting.
