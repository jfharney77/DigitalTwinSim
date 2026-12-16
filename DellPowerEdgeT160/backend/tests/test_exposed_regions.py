"""DCI-231: the parts with no spare as region ids, and the two downtime
ledgers per build that the map and the builds table draw."""

import json
from pathlib import Path

import pytest

from app import powercut
from app.anatomy import ANATOMY
from app.engine import BUILDS, TRACED_BUILD, build_rows, exposed_region_ids, run, simulate

REGIONS = {r.id for r in ANATOMY.regions}
FIXTURE = Path(__file__).parents[2] / "frontend/src/fixtures/exposed.json"


@pytest.mark.parametrize("build", BUILDS, ids=lambda b: b.id)
def test_one_real_region_per_exposed_part(build):
    for s in run(build):
        ids = s["exposed_regions"]
        assert len(ids) == len(set(ids)) == s["exposed_single_points"], s["phase"]
        assert set(ids) <= REGIONS
        assert set(s["failed_regions"]) <= REGIONS
        assert {"psu", "cpu"} <= set(ids)


def test_the_surviving_drive_is_ringed_only_while_the_mirror_is_short():
    for s in simulate():
        short = s.phase in {"drivefail", "driveswap", "rebuild"}
        assert s.exposed_regions == ["psu", "cpu"] + (["drive-1"] if short else []), s.phase


def test_the_ringed_drive_is_the_one_still_working():
    step = next(s for s in simulate() if s.phase == "drivefail")
    assert step.failed_regions == ["drive-2"]
    assert "drive-2" not in step.active_regions
    assert "drive-1" in step.active_regions
    assert exposed_region_ids(TRACED_BUILD, mirror_degraded=True, failed_drive=1)[-1] == "drive-2"


def test_only_the_two_faults_name_a_failed_part():
    named = {s.phase: s.failed_regions for s in simulate() if s.failed_regions}
    assert named == {"psufail": ["psu"], "drivefail": ["drive-2"]}


def test_a_lone_boot_drive_is_the_small_cage():
    build = TRACED_BUILD.model_copy(update={"boot": "single-drive"})
    assert exposed_region_ids(build) == ["psu", "cpu", "cage-25"]


def test_the_builds_table_splits_the_same_total():
    rows = {r.id: r for r in build_rows()}
    for build in BUILDS:
        last, r = run(build)[-1], rows[build.id]
        assert r.unplanned_downtime_hours == last["unplanned_downtime_hours"]
        assert r.planned_downtime_hours == last["planned_downtime_hours"]
        assert r.unplanned_downtime_hours + r.planned_downtime_hours == r.downtime_hours
    assert [rows[b.id].downtime_hours for b in BUILDS] == [24.5, 53.5, 1.5, 24.5, 1.5, 2.5]


def test_the_power_cut_rings_the_same_floor_of_two():
    for s in powercut.simulate_cut(240, 0):
        assert s.exposed_regions == ["psu", "cpu"]
        assert len(s.exposed_regions) == s.exposed_single_points
        assert s.failed_regions == []


def test_the_frontend_fixture_is_the_engine():
    """exposedGlyphs.test.ts reads this file. Rewrite it from ``fixture()``
    if the engine moves on purpose."""
    assert json.loads(FIXTURE.read_text()) == fixture()


def fixture() -> dict:
    keep = ("phase", "exposed_single_points", "exposed_regions", "failed_regions",
            "unplanned_downtime_hours", "planned_downtime_hours", "downtime_hours")
    return {
        "regions": [{"id": r.id, "x": r.x, "y": r.y, "w": r.w, "h": r.h} for r in ANATOMY.regions],
        "builds": {b.id: [{k: s[k] for k in keep} for s in run(b)] for b in BUILDS},
    }
