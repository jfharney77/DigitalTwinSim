"""DCI-185: the small-files trade and its square-root optimum."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

import app.compaction as cp
from app.engine import simulate
from app.main import app
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)


def test_the_module_is_pure():
    assert_engine_is_pure(cp)


def test_the_worked_table_is_reproduced():
    got = [round(cp.cost_per_hour(t), 1) for t in (0.25, 0.5, 1.0, 2.0, 4.0, 24.0)]
    assert got == [2457.6, 1315.2, 830.4, 760.8, 1071.6, 5554.6]


def test_the_optimum_balances_the_two_costs():
    T, J = cp.optimum()
    load = cp.DEFAULT_LOAD
    assert load.a == pytest.approx(460.8)
    assert T == pytest.approx(1.614, abs=0.001)
    assert J == pytest.approx(743.6, abs=0.05)
    assert load.compaction_cost_s / T == pytest.approx(load.a * T / 2)
    assert cp.cost_per_hour(T) == pytest.approx(J)
    assert cp.cost_per_hour(24) / J == pytest.approx(7.47, abs=0.01)


def test_the_cost_curve_is_convex():
    ts = [0.1 * i for i in range(1, 100)]
    js = [cp.cost_per_hour(t) for t in ts]
    for i in range(1, len(ts) - 1):
        assert js[i - 1] + js[i + 1] > 2 * js[i]


def test_the_latency_cap_is_a_separate_bound():
    assert cp.latency_cap(cp.DEFAULT_LOAD, 2.0) == pytest.approx(0.833, abs=0.001)
    assert cp.mean_extra_s(cp.latency_cap()) == pytest.approx(2.0)
    assert cp.latency_cap() < cp.optimum()[0]


def test_a_table_read_cold_can_wait():
    assert cp.optimum(replace(cp.DEFAULT_LOAD, hot_share=0.1))[0] == pytest.approx(4.56, abs=0.005)
    assert cp.optimum(replace(cp.DEFAULT_LOAD, hot_share=1.0))[0] == pytest.approx(1.44, abs=0.005)


def test_the_sawtooth_climbs_and_resets():
    teeth = cp.sawtooth(cp.DEFAULT_LOAD, 1.0, 3.0)
    assert teeth[0] == 0 and teeth[10] == 0 and teeth[20] == 0
    assert teeth[9] == 216
    assert max(teeth) < cp.DEFAULT_LOAD.files_per_h


def test_the_endpoint_defaults_to_the_optimum_and_takes_the_three_sliders():
    body = client.get("/api/compaction").json()
    assert body["intervalH"] == body["optimumH"] == pytest.approx(1.6137)
    assert (body["peakFiles"], body["meanFiles"]) == (387, 194)
    assert not body["withinCap"]
    assert "illustrative" in body["note"]
    assert [r["isOptimum"] for r in body["rows"]].count(True) == 1
    moved = client.get("/api/compaction", params={
        "files_per_h": 480, "hot_share": 0.4, "compaction_cost_s": 1200,
    }).json()
    assert moved["optimumH"] == pytest.approx(
        math.sqrt(2 * 1200 / (120 * 0.4 * 0.02 * 480)), abs=1e-4)


def test_the_query_trace_and_its_answer_say_nothing_about_small_files():
    assert "small file" not in client.get("/api/query").text
    assert all("small file" not in s.description for s in simulate())
