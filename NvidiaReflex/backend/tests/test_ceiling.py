"""The refresh-ceiling scenario (TI-030): a GPU that outruns a V-SYNC display."""

from __future__ import annotations

from fastapi.testclient import TestClient

import app.ceiling as ceiling_module
from app.anatomy import ANATOMY
from app.ceiling import (
    CEILING_ID,
    CEILING_WORK,
    REFRESH_HZ,
    TABLE_REFRESH_HZ,
    cap_fps,
    cap_row,
    ceiling_ledger,
    ceiling_mode_rows,
    simulate_ceiling,
)
from app.engine import STAGES, ledger
from app.main import app as api
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(api)
PROFILE = TraceProfile(phases=["idle", *STAGES], anatomy=ANATOMY)
PERIOD = 1000.0 / REFRESH_HZ


def test_trace_invariants_and_purity():
    assert_trace_invariants(simulate_ceiling(), PROFILE)
    assert_deterministic(simulate_ceiling)
    assert_engine_is_pure(ceiling_module)


def test_the_cap_rule():
    assert [cap_fps(r) for r in TABLE_REFRESH_HZ] == [138, 157, 224, 324]


def test_unpaced_at_the_ceiling_one_refresh_period_queues():
    off = ceiling_ledger("off")
    assert abs(off["_queue"] - PERIOD) < 1e-9
    assert off["_back_pressure"] > 0
    assert abs(off["_period"] - PERIOD) < 1e-9


def test_with_the_cap_nothing_waits_and_the_cpu_sleeps():
    on = ceiling_ledger("reflex")
    assert (on["_queue"], on["_back_pressure"], on["queue"]) == (0, 0, 0)
    assert on["_sleep"] > 0
    assert on["render"] == CEILING_WORK["gpu"]


def test_reflex_lowers_the_frame_rate_here_and_the_copy_says_so():
    for s in simulate_ceiling():
        assert (s.frames_per_second, s.cf_frames_per_second) == (224, 240)
    body = client.get(f"/api/click?scenario={CEILING_ID}").json()
    assert "lowers the frame rate" in body["scenario"]["summary"]
    assert "lowers the frame rate" in body["trace"][0]["description"]


def test_the_quoted_numbers():
    body = client.get(f"/api/click?scenario={CEILING_ID}").json()
    assert (body["endToEndMs"], body["cfEndToEndMs"], body["savedMs"]) == (12.73, 18.42, 5.69)
    last = body["trace"][-1]
    assert last["msWaitingInRenderQueue"] == 0
    assert last["cfMsWaitingInRenderQueue"] == 4.17
    assert last["cfMsBlockedByBackPressure"] == 1.17
    assert last["pacerSleepMs"] == 1.46


def test_vsync_off_is_slightly_faster_than_the_cap_as_nvidia_says():
    rows = {r.id: r for r in ceiling_mode_rows()}
    free, capped = rows["ceiling-vsync-off"], rows["ceiling-reflex"]
    assert free.end_to_end_ms == 12.0 < capped.end_to_end_ms
    assert free.frames_per_second > REFRESH_HZ
    assert "tears" in free.label


def test_a_gpu_slower_than_the_cap_is_the_gpu_bound_case_again():
    work = {**CEILING_WORK, "gpu": 10.0}
    for mode in ("off", "reflex"):
        assert ceiling_ledger(mode, gpu=10.0) == ledger(mode, **work)
    row = cap_row(REFRESH_HZ, gpu=10.0)
    assert row.frames_given_up == 0


def test_the_table():
    body = client.get(f"/api/click?scenario={CEILING_ID}").json()["ceiling"]
    rows = {r["refreshHz"]: r for r in body["rows"]}
    assert list(rows) == list(TABLE_REFRESH_HZ)
    assert rows[240]["framesGivenUp"] == 16
    assert rows[144]["framesGivenUp"] == 6
    assert rows[165]["framesGivenUp"] == 8
    for hz in (144, 165, 240):
        assert rows[hz]["savedMs"] > 0
    # The machine tops out below 360, so there was no wait to remove.
    assert rows[360]["waitRemovedMs"] == 0
    assert rows[360]["savedMs"] <= 0
    assert rows[240]["savedMs"] == client.get(f"/api/click?scenario={CEILING_ID}").json()["savedMs"]


def test_served_at_every_level_and_cites_nvidia():
    for level in range(1, 6):
        r = client.get(f"/api/click?scenario={CEILING_ID}&level={level}")
        assert r.status_code == 200
    assert "system-latency-optimization-guide" in r.json()["scenario"]["sources"][0]["url"]
    assert "estimate" in r.json()["ceiling"]["capRule"]
