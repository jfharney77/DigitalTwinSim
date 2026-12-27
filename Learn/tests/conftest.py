"""pytest glue for the course tests.

Two jobs, both in aid of one rule: a run that compared nothing must look like
a run that compared nothing.

- ``pytest_generate_tests`` turns ``test_links.PARAMS`` into parameters, so a
  test that needs a running twin has one row per twin (or per failure stop).
  A twin that cannot be read skips its own row, naming itself, or fails it
  under ``LEARN_REQUIRE_TRACES=1``; the other rows still run.
- ``pytest_terminal_summary`` prints how many comparisons were actually made
  (numbers pinned, phases checked, tour ids checked, and the rest), how each
  twin was read, and which twins were not read at all.
"""

from __future__ import annotations

import os
import pathlib

_TEST_FILE = pathlib.Path(__file__).resolve().with_name("test_links.py")
_MODULE = []


def pytest_generate_tests(metafunc):
    if pathlib.Path(str(metafunc.definition.path)).resolve() != _TEST_FILE:
        return
    if not _MODULE:
        _MODULE.append(metafunc.module)
    entry = getattr(metafunc.module, "PARAMS", {}).get(metafunc.function.__name__)
    if entry:
        arg, values = entry
        metafunc.parametrize(arg, values())


def pytest_terminal_summary(terminalreporter):
    if not _MODULE:
        return
    module = _MODULE[0]
    tr = terminalreporter
    tr.write_sep("=", "Learn: what was actually compared")
    required = os.environ.get("LEARN_REQUIRE_TRACES") == "1"
    for line in module.tally_lines():
        tr.write_line(line)
    if not module.TALLY:
        tr.write_line("NOTHING WAS COMPARED (no Learn test body ran).")
    tr.write_line(
        "LEARN_REQUIRE_TRACES=1: an unreadable twin fails."
        if required
        else "LEARN_REQUIRE_TRACES is not 1: an unreadable twin is a skip (CI sets it to 1)."
    )
