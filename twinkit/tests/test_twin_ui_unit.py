"""packages/twin-ui's unit tests, so they ride in the root suite.

The shared chart components keep their arithmetic in React-free TypeScript
modules, tested with Node's built-in runner (``npm test`` in
packages/twin-ui): the timeline's scale and keys, the ledger layout's
balance over each pilot twin's real trace, a stack's sum, the hero counter's
accessible name. Node runs the ``.ts`` files directly from 22.18 on; with an
older Node, or none, or without the root npm install, this test is skipped
and CI's own job for them (``frontend-tests`` on GitHub, ``test-twin-ui`` on
GitLab) is the one that runs them."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2] / "packages" / "twin-ui"


def _node_strips_types() -> bool:
    node = shutil.which("node")
    if not node:
        return False
    version = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    try:
        major, minor = (int(part) for part in version.lstrip("v").split(".")[:2])
    except ValueError:
        return False
    return (major, minor) >= (22, 18)


def test_twin_ui_unit_tests_pass():
    if not _node_strips_types():
        pytest.skip("needs Node 22.18 or later to run .ts tests directly")
    if not any((d / "node_modules" / "react").is_dir() for d in (PACKAGE, PACKAGE.parents[1])):
        pytest.skip("needs the root npm install (`npm ci`)")
    run = subprocess.run(
        ["node", "--test", "test/*.test.ts"], cwd=PACKAGE, capture_output=True, text=True, timeout=120
    )
    assert run.returncode == 0, run.stdout[-4000:] + run.stderr[-2000:]
    assert "fail 0" in run.stdout
