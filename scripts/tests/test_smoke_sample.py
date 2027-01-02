"""The browser job's list: five fixed apps, then what the change touched, up to a limit."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("smoke_sample", ROOT / "scripts" / "smoke_sample.py")
smoke_sample = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke_sample)


def test_the_fixed_sample_can_all_be_run():
    assert set(smoke_sample.SAMPLE) <= set(smoke_sample.runnable().values())


def test_a_changed_twin_is_opened_once_and_other_files_are_ignored():
    apps = {"A": "A", "B": "B"}
    chosen, left = smoke_sample.choose(["A/backend/app/engine.py", "A/README.md", "docs/x.md", "twinkit/a.py"], apps)
    assert chosen == [*smoke_sample.SAMPLE, "A"] and left == []


def test_what_does_not_fit_is_named():
    apps = {f"T{i:02}": f"T{i:02}" for i in range(10)}
    chosen, left = smoke_sample.choose([f"{d}/x" for d in apps], apps, limit=8)
    assert chosen[5:] == ["T00", "T01", "T02"] and len(left) == 7
