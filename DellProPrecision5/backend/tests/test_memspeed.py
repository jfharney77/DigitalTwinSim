"""DCI-330: the speed the module gives up, beside what paging costs."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit.static_dispatch import dispatch
from twinkit.testing import assert_engine_is_pure

from app import memspeed as ms
from app.anatomy import MEMORY_SPEED_MTPS
from app.engine import SOLDERED_PEER_MTPS, WORKING_SET_GB, simulate
from app.main import app

client = TestClient(app)
XPS14 = Path(__file__).resolve().parents[3] / "DellXPS14" / "backend" / "app"


def test_the_two_ratios_come_from_the_twins_own_constants():
    assert round(ms.speed_penalty(MEMORY_SPEED_MTPS, SOLDERED_PEER_MTPS), 4) == 0.1111
    # Negative: the module is the faster one. The catalog spec wrote -0.1428
    # (truncated); the value is -0.14276, which rounds to -0.1428 as well.
    against_base = ms.speed_penalty(MEMORY_SPEED_MTPS, ms.SOLDERED_BASE_MTPS)
    assert round(against_base, 4) == -0.1428
    assert round(ms.PENALTY_PERCENT, 1) == 11.1 and round(ms.GAIN_PERCENT, 1) == 14.3


def test_the_xps14_figures_are_the_ones_that_twin_states():
    # Read by value from DellXPS14/backend/app/anatomy.py and catalog.py, as
    # text: twins stay independent, so nothing is imported.
    anatomy = (XPS14 / "anatomy.py").read_text(encoding="utf-8")
    catalog = (XPS14 / "catalog.py").read_text(encoding="utf-8")
    flat = re.sub(r'"\s*\n\s*"', "", anatomy)
    assert f"{ms.SOLDERED_BASE_GB} GB at {ms.SOLDERED_BASE_MTPS} MT/s" in flat
    assert f"32 or 64 GB at up to {SOLDERED_PEER_MTPS} MT/s" in flat
    assert f"16 GB LPDDR5X-{ms.SOLDERED_BASE_MTPS}" in catalog
    assert f"64 GB LPDDR5X-{SOLDERED_PEER_MTPS}" in catalog


def test_peak_bandwidths():
    assert round(ms.peak_gb_s(8533), 1) == 136.5
    assert ms.peak_gb_s(9600) == pytest.approx(153.6)
    assert round(ms.peak_gb_s(7467), 1) == 119.5


def test_slowdown_is_one_at_zero_and_the_full_ratio_at_one():
    assert ms.slowdown(0, 8533, 9600) == 1
    assert ms.slowdown(1, 8533, 9600) == pytest.approx(9600 / 8533)
    assert ms.rate_loss(1, 8533, 9600) == pytest.approx(ms.speed_penalty(8533, 9600))
    previous = 1.0
    for step in range(1, 21):
        now = ms.slowdown(step / 20, 8533, 9600)
        assert now > previous
        previous = now


def test_the_rate_lost_is_a_little_more_than_share_times_the_penalty():
    # The catalog spec said "at most m x 11.1 %". Amdahl gives slightly more
    # below m = 1: 3.62 percent at 0.3, not 3.33.
    full = ms.speed_penalty(8533, 9600)
    for m in (0.05, 0.3, 0.7):
        assert ms.rate_loss(m, 8533, 9600) > m * full
        assert ms.rate_loss(m, 8533, 9600) < full
    assert round(ms.rate_loss(0.3, 8533, 9600) * 100, 2) == 3.62
    assert round(0.3 * full * 100, 2) == 3.33


def test_a_pass_gets_slower_with_every_gigabyte_paged_and_best_never_beats_lru():
    previous_best = 0.0
    for resident in range(WORKING_SET_GB, -1, -1):
        best = ms.pass_seconds(WORKING_SET_GB, resident, 8533, policy="best")
        lru = ms.pass_seconds(WORKING_SET_GB, resident, 8533, policy="lru")
        assert best > previous_best
        assert best <= lru
        previous_best = best
    with pytest.raises(ValueError):
        ms.pass_seconds(40, 16, 8533, policy="random")


def test_the_pass_figures():
    assert round(ms.REFERENCE_PASS_S, 2) == 0.29
    assert round(ms.pass_seconds(40, 16, 8533, policy="best"), 2) == 24.12
    assert ms.pass_seconds(40, 16, 8533, policy="lru") == 40.0
    assert round(ms.pass_seconds(40, 64, 9600), 2) == 0.26
    # "roughly 80 to 140 times slower"
    assert 80 < ms._BEST_X < 85 and 135 < ms._LRU_X < 140


def test_a_drive_ten_times_faster_still_leaves_paging_an_order_behind():
    fast = ms.pass_seconds(40, 16, 8533, ssd_gb_s=10.0, policy="best")
    assert fast / ms.REFERENCE_PASS_S > 8


def test_the_queue_depth_one_rate_is_iops_times_the_page():
    assert ms.SSD_QD1_GB_S == pytest.approx(0.090112)
    assert ms.SSD_QD1_GB_S < ms.SSD_FAULT_GB_S


def test_the_paged_amount_is_the_trace_s_own():
    trace = simulate()
    body = client.get("/api/memspeed").json()
    before, after = body["passes"][0], body["passes"][1]
    assert before["pagedGb"] == trace[0].paged_to_disk_gb == 24
    assert after["pagedGb"] == trace[-1].paged_to_disk_gb == 0
    assert body["workingSetGb"] == WORKING_SET_GB


def test_the_route_answers_the_rows():
    body = client.get("/api/memspeed").json()
    assert [p["modulePenaltyPercent"] for p in body["peers"]] == [0.0, 11.1, -14.3]
    assert [p["peakGbPerS"] for p in body["peers"]] == [136.5, 153.6, 119.5]
    assert [w["rateLossPercent"] for w in body["workloads"]] == [0.6, 3.6, 11.1]
    rows = {p["label"]: p for p in body["passes"]}
    assert rows["This module, 16 GB (before)"]["timesSlowerBest"] == 82.3
    assert rows["This module, 16 GB (before)"]["timesSlowerLru"] == 136.5
    assert rows["This module, 16 GB (before)"]["secondsOneFaultAtATime"] == 444
    assert rows["This module, 64 GB (after)"]["secondsBest"] == 0.29
    assert rows["Soldered 16 GB at 7467"]["secondsBest"] == 24.13
    assert rows["Soldered 64 GB at 9600"]["secondsBest"] == 0.26
    assert [p["estimate"] for p in body["passes"]] == [True, False, True, False]
    assert not [key for key in body if "_" in key]


def test_the_drive_rate_moves_only_the_paged_rows():
    base = client.get("/api/memspeed").json()
    fast = client.get("/api/memspeed", params={"ssd_gb_s": 5}).json()
    assert fast["ssdFaultRateIsDefault"] is False and base["ssdFaultRateIsDefault"] is True
    assert fast["peers"] == base["peers"] and fast["workloads"] == base["workloads"]
    assert fast["passes"][1] == base["passes"][1]
    assert fast["passes"][0]["secondsLru"] == 8.0
    for bad in (0, -1, 21):
        assert client.get("/api/memspeed", params={"ssd_gb_s": bad}).status_code == 422


def test_the_words_say_estimate_at_every_level_and_change_with_it():
    texts = {
        level: client.get("/api/memspeed", params={"level": level}).json()
        for level in (1, 2, 3, 4, 5)
    }
    assert len({t["intro"] for t in texts.values()}) == 5
    assert len({t["note"] for t in texts.values()}) == 5
    for t in texts.values():
        both = (t["intro"] + t["note"]).lower()
        assert "estimate" in both or "est." in both or "guess" in both
    assert "11.1" in texts[3]["intro"] and "14.3" in texts[3]["note"]


def test_the_upgrade_trace_is_untouched():
    assert "memoryBandwidth" not in client.get("/api/upgrade").text


def test_memspeed_is_pure():
    assert_engine_is_pure(ms)


def test_the_static_dispatcher_answers_the_same_way():
    for query in ({}, {"ssd_gb_s": "5"}):
        status, payload = dispatch(app, "GET", "/api/memspeed", query)
        assert status == 200
        assert payload == client.get("/api/memspeed", params=query).json()
