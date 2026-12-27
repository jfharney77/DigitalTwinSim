"""DCI-234: scripts/check_tracked_imports.py, on small throwaway git repos.

Nothing here reads this repository's own index: its file list changes while
people work, and the CI job is what holds it to the rule.
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_tracked_imports.py"
# A test run from inside a hook inherits GIT_DIR and friends; these repos must not.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


class Repo:
    def __init__(self, root: pathlib.Path):
        self.root = root
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=self.root, env=ENV, capture_output=True, text=True)

    def write(self, files: dict[str, str], add: bool = True) -> None:
        for name, text in files.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            if add:
                assert self.git("add", name).returncode == 0

    def check(self, *args: str) -> tuple[int, str]:
        run = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args],
                             env=ENV, capture_output=True, text=True)
        assert "Traceback" not in run.stderr, run.stderr
        return run.returncode, run.stdout


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


MAIN = "T/backend/app/main.py"
PKG = {"T/backend/app/__init__.py": ""}


def test_an_untracked_module_fails_and_staging_it_passes(repo):
    repo.write({**PKG, MAIN: "from .power import watts\n"})
    repo.write({"T/backend/app/power.py": "watts = 1\n"}, add=False)
    for mode in ([], ["--index"]):
        code, out = repo.check(*mode)
        assert code == 1
        assert f"T/backend/app/power.py (on disk, not tracked) <- {MAIN}" in out
    repo.git("add", "T/backend/app/power.py")
    for mode in ([], ["--index"]):
        assert repo.check(*mode) == (0, "")


def test_index_reads_the_staged_text_not_the_disk(repo):
    repo.write({**PKG, MAIN: "x = 1\n"})
    repo.write({MAIN: "from . import gone\n"}, add=False)
    assert repo.check("--index")[0] == 0
    assert repo.check()[0] == 1


def test_rev_reads_a_commit(repo):
    repo.write({**PKG, MAIN: "from . import power\n"})
    repo.git("commit", "-qm", "broken")
    repo.write({"T/backend/app/power.py": ""})
    repo.git("commit", "-qm", "fixed")
    assert repo.check("--rev", "HEAD")[0] == 0
    code, out = repo.check("--rev", "HEAD~1")
    assert code == 1 and "T/backend/app/power.py" in out
    assert repo.check("--rev", "no-such-commit")[0] == 2


@pytest.mark.parametrize("line, missing", [
    ("import numpy.linalg, json\nfrom fastapi import FastAPI\n", None),
    ("try:\n    from . import extra\nexcept ImportError:\n    extra = None\n", None),
    ("from . import NAME\n", None),
    ("from app.sub import thing\n", "T/backend/app/sub.py"),
    ("def f():\n    from app import late\n", "T/backend/app/late.py"),
    ("from twinkit.fan import curve\n", "twinkit/fan.py"),
    ("from twinkit import fan\n", "twinkit/fan.py"),
    ("import twinkit.fan\n", "twinkit/fan.py"),
])
def test_python_forms(repo, line, missing):
    repo.write({"T/backend/app/__init__.py": "NAME = 1\n", "twinkit/__init__.py": "", MAIN: line})
    code, out = repo.check()
    assert code == (1 if missing else 0), out
    assert (missing or "") in out


def test_a_wholly_untracked_sibling_module_is_still_ours(repo):
    repo.write({"tools/a.py": "import helper\n"})
    assert repo.check()[0] == 0  # nothing says helper is not third-party
    repo.write({"tools/helper.py": ""}, add=False)
    assert "tools/helper.py" in repo.check()[1]


def test_a_root_tool_may_use_any_backends_app(repo):
    repo.write({**PKG, "U/backend/app/__init__.py": "", "U/backend/app/slow.py": "",
                "tools/a.py": "from app.slow import x\nfrom app import slow\n"})
    assert repo.check() == (0, "")
    repo.write({"tools/a.py": "from app.fast import x\n"})
    assert "*/backend/app/fast.py" in repo.check()[1]


@pytest.mark.parametrize("line, missing", [
    ('import { a } from "./there";\n', None),
    ('import { a } from "./there.js";\n', None),
    ('import x from "./dir";\n', None),
    ('import raw from "./there.ts?raw";\n', None),
    ('import React from "react";\n', None),
    ('// import { a } from "./gone";\n', None),
    ('import {\n  a,\n} from "./gone";\n', "T/frontend/src/gone.ts"),
    ('export * from "./gone";\n', "T/frontend/src/gone.ts"),
    ('const p = import("./gone");\n', "T/frontend/src/gone.ts"),
    ('import "./gone.css";\n', "T/frontend/src/gone.css"),
])
def test_typescript_forms(repo, line, missing):
    repo.write({"T/frontend/src/there.ts": "", "T/frontend/src/dir/index.tsx": "",
                "T/frontend/src/App.tsx": line})
    code, out = repo.check()
    assert code == (1 if missing else 0), out
    assert (missing or "") in out


def test_registries_name_tracked_directories_and_files(repo):
    repo.write({
        "T/README.md": "",
        "components.json": json.dumps({"components": [{"directory": "T"}, {"directory": "New"}]}),
        "ports.json": json.dumps({"twins": {"T": {}, "New2": {}}}),
        "budgets.json": json.dumps({"components": {"T": {}, "New3": {}}}),
        "T/sources.json": json.dumps([{"url": "u", "citedIn": ["README.md", "gone.py"]}]),
    })
    code, out = repo.check()
    assert code == 1
    assert [line.split(" ")[0] for line in out.splitlines() if "<-" in line] == [
        "New/", "New2/", "New3/", "T/gone.py"]


def test_the_allow_list_needs_a_reason(repo):
    repo.write({**PKG, MAIN: "from . import made\n"})
    allow = "scripts/tracked_imports_allow.json"
    entry = {"target": "T/backend/app/made.py", "reason": "written by the build"}
    repo.write({allow: json.dumps([entry])})
    assert repo.check() == (0, "")
    repo.write({allow: json.dumps([{**entry, "reason": " "}])})
    code, out = repo.check()
    assert code == 1 and "needs a target and a reason" in out


def test_the_hook_refuses_the_commit_and_names_the_file(repo):
    for name in ("scripts/check_tracked_imports.py", ".githooks/pre-commit"):
        target = repo.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, target)
    repo.git("config", "core.hooksPath", ".githooks")
    repo.write({**PKG, MAIN: "from . import power\n"})
    repo.write({"T/backend/app/power.py": ""}, add=False)
    refused = repo.git("commit", "-m", "x")
    assert refused.returncode != 0
    assert "T/backend/app/power.py" in refused.stdout + refused.stderr
    repo.git("add", "T/backend/app/power.py")
    assert repo.git("commit", "-m", "x").returncode == 0


def test_the_repos_own_allow_list_is_well_formed():
    entries = json.loads((ROOT / "scripts" / "tracked_imports_allow.json").read_text())
    assert all(e.get("target") and str(e.get("reason", "")).strip() for e in entries)
