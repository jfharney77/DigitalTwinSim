"""The component lists in .gitlab-ci.yml are the component set.

The check is scripts/gen_ci.py --check, run here so it rides in the root suite:
a twin added to components.json without regenerating the CI file fails, and so
does a hand edit inside the generated blocks. Before this, the pytest shard
list was kept by hand and the frontend job built a directory that did not
exist.
"""

from __future__ import annotations

import importlib.util
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("gen_ci", ROOT / "scripts" / "gen_ci.py")
gen_ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen_ci)

CI = (ROOT / gen_ci.TARGET).read_text()


def test_the_generated_blocks_are_current():
    assert gen_ci.render(CI) == CI, "run python3 scripts/gen_ci.py"


def test_every_live_component_with_a_frontend_is_built():
    on_disk = {
        p.parent.parent.name
        for p in ROOT.glob("*/frontend/package.json")
        if "node_modules" not in p.parts
    }
    assert {c["directory"] for c in gen_ci.frontends()} == on_disk


def test_the_shards_cover_every_frontend_exactly_once():
    names = [c["name"] for c in gen_ci.frontends()]
    total = gen_ci.shard_count(len(names))
    assert f"\n  parallel: {total}\n" in CI
    dealt = [n for i in range(1, total + 1) for n in gen_ci.shard(names, i, total)]
    assert dealt == names
    block = CI[CI.index(gen_ci.FRONTENDS_BEGIN) : CI.index(gen_ci.FRONTENDS_END)]
    listed = [w for line in re.findall(r"^#   (.+)$", block, re.M) for w in line.split()]
    assert listed == names


def test_every_component_with_tests_is_a_pytest_shard():
    block = CI[CI.index(gen_ci.PYTEST_BEGIN) : CI.index(gen_ci.PYTEST_END)]
    listed = re.findall(r"^\s+- (\S+)$", block, re.M)
    assert listed == gen_ci.pytest_shards()
    with_tests = {p.parts[len(ROOT.parts)] for p in ROOT.glob("*/backend/tests")}
    assert with_tests <= set(listed)
    for extra in ("twinkit", "CustomerSetup", "Learn", "compose"):
        assert extra in listed


def test_no_job_points_at_a_path_that_does_not_exist():
    assert "cd frontend" not in CI
    assert "validate-frontend" not in CI


def test_the_reduced_motion_check_runs_on_every_frontend_shard():
    """DCI-115: the browser check is a CI job over the same shards as the build."""
    block = CI[CI.index(gen_ci.MOTION_BEGIN) : CI.index(gen_ci.MOTION_END)]
    total = gen_ci.shard_count(len(gen_ci.frontends()))
    assert "e2e-reduced-motion:" in block
    assert f"parallel: {total}" in block
    assert "e2e/run_check.sh reduced_motion" in block
    assert (ROOT / "e2e" / "reduced_motion.check.mjs").is_file()


def test_no_job_deploys_to_railway():
    """The live site is uploaded by hand (scripts/deploy_railway.sh); a pipeline
    that also uploads to that service would replace it (IMP-053)."""
    commands = [line for line in CI.splitlines() if not line.lstrip().startswith("#")]
    assert not [line for line in commands if "railway" in line.lower()]
