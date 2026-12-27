"""DCI-033's prediction, served beside the gray-link trace
(app/linkforecast.py, GET /api/linkforecast).

What must hold: the forecast ends where the trace begins (same margin, same
counts), it moves the lane to watch while every counter an alarm reads is
still zero, it does so before the margin crosses the watch line, and it moves
no step of the trace."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.linkforecast import (
    DAYS,
    DRIFT_DB_PER_DAY,
    forecast_days,
    lane_classes,
    link_forecast,
)
from app.main import app
from app.scenarios import (
    MARGIN_DEGRADE_DB,
    MARGIN_GRAY_DB,
    MARGIN_HEALTHY_DB,
    simulate_gray_link,
)
from twinkit import linkphy
from twinkit.testing import assert_engine_is_pure

import app.linkforecast as linkforecast_module

client = TestClient(app)
DAYS_ROWS = forecast_days()


def test_module_is_pure():
    assert_engine_is_pure(linkforecast_module)


def test_the_forecast_runs_from_the_healthy_margin_to_the_trace():
    assert [d.day for d in DAYS_ROWS] == list(range(DAYS + 1))
    assert DRIFT_DB_PER_DAY == pytest.approx(-0.05)
    assert DAYS_ROWS[0].margin_db == MARGIN_HEALTHY_DB
    assert DAYS_ROWS[-1].margin_db == MARGIN_DEGRADE_DB
    trace = simulate_gray_link()
    degrade = next(s for s in trace if s.phase == "degrade")
    # The last forecast day counts what the trace's degrade step counts.
    assert DAYS_ROWS[-1].corrected_per_sec == pytest.approx(degrade.symbol_errors_per_sec, rel=5e-3)
    assert DAYS_ROWS[0].corrected_per_sec == pytest.approx(trace[0].symbol_errors_per_sec, rel=5e-3)


def test_watch_comes_while_every_counter_is_green():
    """The prediction step the spec asked for: the trend moves the lane to
    watch with no uncorrectable codeword, no retransmit and the margin still
    well above the +0.5 dB watch line."""
    states = [d.state for d in DAYS_ROWS]
    assert states[0] == "healthy"
    assert "drain" not in states
    first_watch = states.index("watch")
    assert all(s == "watch" for s in states[first_watch:])
    w = DAYS_ROWS[first_watch]
    assert w.margin_db > 1.0, "watch from the trend, not from the margin line"
    assert w.days_to_drain is not None and w.days_to_drain < 30.0
    assert DAYS - first_watch >= 10, "at least ten days of warning before the trace"
    for d in DAYS_ROWS:
        assert d.uncorrectable_per_sec == 0
        assert d.retransmits_per_sec == 0


def test_once_the_week_is_all_drift_the_fit_is_the_drift():
    """Theil-Sen over a full week of a straight drift and a daily swing gives
    the drift back, and the drain date is margin over drift."""
    for d in DAYS_ROWS[7:]:
        assert d.slope_db_per_day == pytest.approx(-0.05, abs=5e-4)
        assert d.days_to_drain == pytest.approx(d.margin_db / 0.05, abs=0.15)
        assert d.days_to_gray == pytest.approx((d.margin_db - MARGIN_GRAY_DB) / 0.05, abs=0.15)
    assert DAYS_ROWS[-1].days_to_drain == 10.0
    assert DAYS_ROWS[-1].days_to_gray == 35.0


def test_the_tail_reaches_toward_bin_fifteen():
    """Health is how far the histogram's tail reaches, not a counter leaving
    zero: the reach grows as the margin falls and never hits uncorrectable."""
    reach = [d.tail_bin for d in DAYS_ROWS]
    assert reach == sorted(reach)
    assert reach[0] < reach[-1] < 16


def test_lane_classes_change_units_not_the_cliff():
    rows = {r.id: r for r in lane_classes()}
    assert set(rows) == {"100g", "200g", "200g-inner"}
    assert [r.id for r in rows.values() if r.in_use] == ["200g"]
    assert (rows["100g"].lanes, rows["200g"].lanes, rows["200g-inner"].lanes) == (8, 4, 4)
    # Half the lanes at twice the rate: the same port counts and cliff.
    assert rows["100g"].corrected_per_sec == rows["200g"].corrected_per_sec
    for r in rows.values():
        assert (r.cliff_top_db, r.cliff_bottom_db) == (0.08, -1.11)
    assert rows["200g"].symbol_rate_gbd == 106.25
    assert rows["200g-inner"].symbol_rate_gbd == 113.4375
    assert rows["200g-inner"].threshold_ber == 4.85e-3
    assert rows["200g-inner"].snr_threshold_db == 14.90
    assert rows["200g-inner"].gray_line_ber > 10 * rows["200g"].gray_line_ber


def test_route_serves_it_at_every_level_and_sources_it():
    for level in range(1, 6):
        r = client.get(f"/api/linkforecast?level={level}")
        assert r.status_code == 200
        body = r.json()
        assert body["intro"] and body["note"]
        assert len(body["days"]) == DAYS + 1
        assert body["days"][-1]["daysToDrain"] == 10.0
        assert body["laneClasses"][1]["inUse"] is True
    assert client.get("/api/linkforecast?level=1").json()["intro"] != (
        client.get("/api/linkforecast?level=5").json()["intro"])
    urls = [s.url for s in link_forecast().sources]
    assert set(linkphy.P8023DJ_SOURCES) < set(urls)
    assert any("networking-docs.nvidia.com/sn6000hw" in u for u in urls)


def test_the_trace_did_not_grow_a_step():
    """The prediction lives on its own route: the gray-link trace keeps its
    eight phases, so no #step= link, tour stop or course stop moves."""
    assert [s.phase for s in simulate_gray_link()][0] == "steady"
    assert len({s.phase for s in simulate_gray_link()}) == 8
