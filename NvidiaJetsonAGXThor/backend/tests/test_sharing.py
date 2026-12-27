"""A second model beside the policy (TI-040): ``app/sharing.py`` against the
independent tables in ``tools/thor_sharing_tables.py``."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.sharing as sh
from app.engine import simulate
from app.leveling import registry
from app.main import app
from twinkit.testing import assert_engine_is_pure

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "thor_sharing_tables.py"
_spec = importlib.util.spec_from_file_location("thor_sharing_tables", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def test_the_module_is_pure():
    assert_engine_is_pure(sh, also_ban=("random",))


def test_no_second_model_is_the_traces_cycle():
    s = sh.time_slice(0)
    assert s.work_us == sh.work_us() == 46_900
    assert s.work_us == simulate()[-2].cumulative_us
    assert (s.missed, s.missed_deadlines, s.call_us) == (False, 0, 39_900)
    assert not any(b.late for b in s.blocks)
    assert not any(b.kind == "shared" for b in s.blocks)


def test_the_break_even_share_is_72_permille():
    assert sh.break_even_share_permille() == tool.break_even_share() == 72
    assert not sh.time_slice(72).missed
    over = sh.time_slice(73)
    assert over.missed and over.missed_deadlines == 1
    assert over.call_us == 43_043 and over.over_us == 43
    late = [b for b in over.blocks if b.late]
    assert late and min(b.start_us for b in late) == sh.PERIOD_US


@pytest.mark.parametrize("share", [0, 1, 72, 73, 200, 500])
def test_the_stretched_call_matches_the_tool(share):
    assert sh.stretched_call_us(share) == tool.stretched(share)


def test_a_kernel_as_long_as_the_slack_fits_and_one_microsecond_more_does_not():
    assert not sh.run_to_completion(3_100).missed
    over = sh.run_to_completion(3_101)
    assert over.missed and over.over_us == 1
    # The stages before the call run on time; only the call waits.
    assert [(b.kind, b.start_us, b.end_us) for b in over.blocks][:2] == [
        ("stage", 0, 4_000),
        ("call", 7_101, 47_001),
    ]
    assert tool.longest_kernel() == sh.slack_us() == 3_100


def test_free_gpu_time_is_larger_at_h_2_than_at_h_1():
    assert sh.chunked(1).free_gpu_us == 20_200
    assert sh.chunked(2).free_gpu_us == 60_100
    for h in (1, 2, 4, 8, 16):
        assert sh.chunked(h).free_gpu_us == tool.free_per_100ms(h)


@pytest.mark.parametrize("h", [1, 2])
def test_the_drawn_gaps_are_the_free_time(h):
    s = sh.chunked(h)
    drawn = sum(b.end_us - b.start_us for b in s.blocks if b.lane == "second")
    assert drawn == s.free_gpu_us
    calls = [b for b in s.blocks if b.kind == "call"]
    assert len(calls) == 2 // h
    for c in calls:
        assert all(
            b.end_us <= c.start_us or b.start_us >= c.end_us
            for b in s.blocks
            if b.lane == "second"
        )


def test_a_horizon_that_empties_the_buffer_gives_no_time():
    s = sh.chunked(40)
    assert s.runs_dry and s.free_gpu_us is None


def test_blocks_stay_inside_the_window_and_never_overlap_in_a_lane():
    r = sh.sharing(500, 40_000, 2)
    every = [r.time_slice, r.run_to_completion, r.chunked]
    every += r.share_choices + r.kernel_choices + r.horizon_choices
    for s in every:
        for lane in ("policy", "second"):
            bars = sorted(
                (b.start_us, b.end_us) for b in s.blocks if b.lane == lane
            )
            assert all(0 <= a < z <= r.window_us for a, z in bars)
            assert all(a[1] <= b[0] for a, b in zip(bars, bars[1:]))


def test_the_partition_row_gives_no_number():
    assert not sh.MIG.computable
    assert "cannot be computed" in sh.MIG.label


def test_the_endpoint_validates_and_levels():
    client = TestClient(app)
    body = client.get("/api/sharing?share=73&kernelMs=3.101&horizon=4").json()
    assert body["timeSlice"]["missed"] and body["runToCompletion"]["missed"]
    assert body["runToCompletion"]["workUs"] == 50_001
    assert body["chunked"]["horizon"] == 4
    for bad in ("share=-1", "share=501", "kernelMs=41", "horizon=0", "horizon=41"):
        assert client.get(f"/api/sharing?{bad}").status_code == 422, bad
    intros = [client.get(f"/api/sharing?level={n}").json()["intro"] for n in (1, 3, 5)]
    assert len(set(intros)) == 3
    assert sh.INTRO in registry()
