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
sphinx-build -W --keep-going -b html docs/source docs/source/build/html
```

All four must pass. CI runs the first three with Python 3.11 to 3.15 on Linux, and a subset of these versions on
Windows and macOS, and builds the documentation on Linux.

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
- `examples/`: runnable scripts. Examples are beginner-friendly demos of one feature: short flat scripts in the style
  of the existing ones, without error handling beyond what the demo needs, and without tests. List new examples in
  README.md.
- `tests/`: pytest tests, laid out like the package. Shared test helpers are modules in `tests/`.
- `docs/`: protocol and hardware notes in Markdown. `docs/source/`: Sphinx API docs. Add new modules to
  `docs/source/api.rst`.

Order each module as: module docstring, imports (standard library, third-party, local, separated by blank lines),
`__all__`, constants, variables, classes, functions. Import PyCozmo modules one per line (`from . import event`,
`from pycozmo import robot`), not several in one statement.


Conventions
-----------

- Don't edit [CHANGES.md](CHANGES.md) in pull requests: entries in the same place make every open pull request
  conflict. Describe the change in the pull request title and description instead, and call out public API changes.
- CHANGES.md is written when a release is prepared, from the commits since the last tag. Group the entries as in
  earlier releases, with continuation lines indented by 4 spaces. Credit outside contributors ("thanks to Name /
  @login", or "@login" without a name). The release notes are the release's CHANGES.md section, so GitHub links and
  notifies the contributors once, when the release is published.
- Credit outside contributors in commits with a `Co-authored-by` trailer.
- Fix problems that affect real use, and say in the pull request how the problem shows up, e.g. in Cozmo's
  resources or on a robot. Leave out fixes for inputs that nothing passes.
- Keep pull request descriptions short: what changed, why, and public API changes. Don't list local check runs: CI
  runs the checks.
- Documentation for a change goes in the same pull request. Keep docs high-level and short.
- Add a test for every fix. Tests must not need a robot or the Cozmo resources; tests that use the resources are
  skipped when they are absent.
- Put tests in the existing test module for the code under test, e.g. `tests/test_client_motion.py` for the `Client`
  motion methods and `tests/test_event.py` for `event`. Add a test module only for a new module.
- Keep tests small: use the existing fakes and helpers, e.g. `tests/behavior/fakes.py`, and patch only what the test
  needs. Don't replace `threading.Event` or other standard library classes.
- Write tests in pytest style: plain `assert` statements, `pytest.raises()`, `pytest.approx()` and fixtures, not
  `unittest.TestCase`.
- Avoid real-time sleeps in tests: patch `time` or drive the code step by step instead.
- Check assumptions about Cozmo's resources (value ranges, formats) against the real files, in tests that are
  skipped when the resources are absent.
- Keep public API changes deliberate and call them out in the pull request description.
- Don't use nested functions. Use methods or module-level functions instead.
- Don't use `assert` to check data from files or the robot: `python -O` removes asserts. Raise `ValueError`.
- Open text files with `encoding="utf-8"`.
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
