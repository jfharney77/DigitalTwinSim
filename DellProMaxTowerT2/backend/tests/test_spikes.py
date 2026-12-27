"""Spikes and the trip curve (DCI-273).

Three kinds of check. The closed forms in ``app/spikes.py`` against a second
implementation that shares no code with them (``tools/psu_trip_curve.py``,
which steps the differential equations forward in time). The tables the spec
pinned, beside the figures a source read on 2026-12-19 changes. And that the
route is additive: the power trace does not move.
"""

from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import spikes
from app.engine import CPUS, GPUS, MATRIX_BUILDS, PSUS, REST_ALLOWANCE_W, fit, simulate
from app.main import app
from app.spikes import (
    COLUMNS_MS,
    base_watts,
    card_allowance,
    critical_duration,
    droop_bound,
    envelope_multiple,
    envelope_percent,
    filtered_peak,
    fitting_builds,
    minimum_threshold,
    steady_multiple,
    test_peak as excursion_test_peak,
    train_low_multiple,
    train_peak,
    trip_multiple,
)

client = TestClient(app)

_TOOL = Path(__file__).resolve().parents[3] / "tools" / "psu_trip_curve.py"
_spec = importlib.util.spec_from_file_location("psu_trip_curve", _TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)


def _parts(build):
    p, c, g = build
    return PSUS[p].rating_w, CPUS[c].turbo_w, GPUS[g].board_w


FIT = [_parts(b) for b in fitting_builds()]
B500 = (500, 182, 200)


def test_pure():
    assert_engine_is_pure(spikes)


def test_the_tool_shares_no_code_with_the_twin():
    source = _TOOL.read_text()
    imports = [l.split()[1].split(".")[0] for l in source.splitlines()
               if l.startswith(("import ", "from "))]
    assert set(imports) <= {"__future__", "argparse", "json", "math"}


def test_the_tool_typed_the_same_five_builds():
    assert tool.REST_W == REST_ALLOWANCE_W
    assert [(r, c, g) for _, r, c, g in tool.BUILDS] == FIT
    assert len(FIT) == 5 and len(MATRIX_BUILDS) == 9
    assert [b for b in MATRIX_BUILDS if fit(*b).fits] == fitting_builds()
    assert tool.ATX_ROWS == tuple((d, duty / 100, s, g) for d, s, g, duty in spikes.ENVELOPE)


# --- the closed forms against the stepped simulation -----------------------------


def test_trip_curve_matches_the_simulation():
    for rating, cpu, gpu in FIT:
        base = base_watts(cpu, gpu)
        for d in COLUMNS_MS:
            closed = trip_multiple(rating, base, gpu, d)
            stepped = tool.trip_multiple(rating, cpu, gpu, d)
            assert closed == pytest.approx(stepped, rel=1e-3), (rating, d)


def test_trip_curve_matches_the_simulation_across_the_sweep():
    rating, cpu, gpu = B500
    for k in spikes.SWEEP_THRESHOLDS:
        for tau in spikes.SWEEP_TAUS_MS:
            for d in (0.1, 1.0, 10.0):
                closed = trip_multiple(rating, base_watts(cpu, gpu), gpu, d, k, tau)
                stepped = tool.trip_multiple(rating, cpu, gpu, d, k, tau, dt_ms=0.0005)
                assert closed == pytest.approx(stepped, rel=1e-3), (k, tau, d)


def test_a_spike_just_under_the_curve_holds_and_just_over_trips():
    for rating, cpu, gpu in FIT:
        for d in (0.1, 1.0, 10.0):
            h = trip_multiple(rating, base_watts(cpu, gpu), gpu, d)
            assert not tool.trips(rating, cpu, gpu, h * 0.995, d, 1.2, 1.0)
            assert tool.trips(rating, cpu, gpu, h * 1.005, d, 1.2, 1.0)


def test_critical_duration_matches_the_simulation():
    for rating, cpu, gpu in FIT:
        for h in (2.0, 3.0):
            closed = critical_duration(rating, base_watts(cpu, gpu), gpu, h)
            stepped = tool.critical_duration(rating, cpu, gpu, h)
            if closed is None:
                assert stepped is None
            else:
                assert closed == pytest.approx(stepped, abs=0.003)


def test_spike_train_first_and_settled_peaks_match_fifty_periods():
    for rating, cpu, gpu in FIT:
        for h in (2.0, 3.0):
            for d, period in ((0.1, 1.0), (0.1, 2.0)):
                first_sim, settled_sim = tool.train_peaks(rating, cpu, gpu, h, d, period)
                low = train_low_multiple(h, d, period)
                settled = train_peak(cpu + REST_ALLOWANCE_W + low * gpu,
                                     cpu + REST_ALLOWANCE_W + h * gpu, d, period)
                first = filtered_peak(base_watts(cpu, gpu), gpu, h, d)
                assert settled == pytest.approx(settled_sim, rel=1e-3)
                assert first == pytest.approx(first_sim, rel=1e-3)
                # The spec compared the settled formula with "50 simulated
                # periods". The highest value in those periods is the first
                # spike, which lands on a filter still at the average.
                assert first > settled


def test_intels_test_cycle_matches_the_simulation():
    for d, small, large, duty in spikes.ENVELOPE:
        for percent in (small, large):
            assert excursion_test_peak(percent, d, duty) == pytest.approx(
                tool.atx_test_peak(percent, d, duty / 100), rel=2e-3)


def test_droop_matches_the_stepped_capacitor():
    for c in spikes.DROOP_CAPACITANCES_UF:
        assert droop_bound(200, 0.1, c) == pytest.approx(tool.droop_volts(200, 0.1, c), rel=1e-3)


# --- limits ------------------------------------------------------------------------


def test_long_spikes_reach_the_steady_margin_and_short_ones_have_no_limit():
    for rating, cpu, gpu in FIT:
        base = base_watts(cpu, gpu)
        steady = steady_multiple(rating, base, gpu)
        assert steady == pytest.approx(1 + (1.2 * rating - base) / gpu)
        assert trip_multiple(rating, base, gpu, 1e4) == pytest.approx(steady, rel=1e-9)
        assert trip_multiple(rating, base, gpu, 0.0) is None
        assert trip_multiple(rating, base, gpu, 1e-6) > 1e4
        assert base < 1.2 * rating          # no fitting build trips at rest
        durations = [trip_multiple(rating, base, gpu, d) for d in (0.05, 0.1, 1, 10, 100)]
        assert durations == sorted(durations, reverse=True)


def test_a_build_over_the_trip_point_trips_at_rest():
    assert trip_multiple(360, 422, 150, 1.0) > 1.0      # 422 W is under kR = 432 W
    assert trip_multiple(360, 440, 150, 1.0) == 1.0     # over 432 W at rest
    assert critical_duration(360, 440, 150, 2.0) == 0.0


def test_critical_duration_is_finite_only_above_the_margin():
    rating, cpu, gpu = B500
    base = base_watts(cpu, gpu)                # 472 W, margin 128 W = 0.64 x card
    assert critical_duration(rating, base, gpu, 1.64) is None
    assert critical_duration(rating, base, gpu, 1.65) > 4
    d = critical_duration(rating, base, gpu, 2.0)
    assert filtered_peak(base, gpu, 2.0, d) == pytest.approx(1.2 * rating)


# --- the tables --------------------------------------------------------------------

#: The spec's headline table (k = 1.2, tau = 1 ms), which the arithmetic
#: confirms: load percent, then the multiple at 0.1, 1, 10 and 100 ms.
SPEC_HEADLINE = [
    (72.5, 36.9, 6.4, 4.4, 4.4),
    (95.0, 14.5, 3.0, 2.3, 2.3),
    (94.4, 7.7, 2.0, 1.64, 1.64),
    (85.3, 10.1, 2.4, 1.87, 1.87),
    (62.7, 16.1, 3.3, 2.43, 2.43),
]


def test_the_headline_table():
    for (rating, cpu, gpu), row in zip(FIT, SPEC_HEADLINE):
        base = base_watts(cpu, gpu)
        assert round(100 * base / rating, 1) == row[0]
        got = [trip_multiple(rating, base, gpu, d) for d in COLUMNS_MS]
        for value, pinned in zip(got, row[1:]):
            assert value == pytest.approx(pinned, abs=0.06)
    rating, cpu, gpu = B500
    base = base_watts(cpu, gpu)
    assert round(trip_multiple(rating, base, gpu, 10.0), 2) == 1.64
    assert round(trip_multiple(rating, base, gpu, 0.1), 2) == 7.73
    # The 500 W build has the least room at 10 ms though the 360 W build
    # runs closer to its rating on average.
    at_ten = [trip_multiple(r, base_watts(c, g), g, 10.0) for r, c, g in FIT]
    loads = [base_watts(c, g) / r for r, c, g in FIT]
    assert at_ten.index(min(at_ten)) == 2 and loads.index(max(loads)) == 1


def test_trip_durations_for_two_and_three_times():
    spec = [(None, None), (None, 1.03), (1.02, 0.39), (2.02, 0.57), (None, 1.26)]
    for (rating, cpu, gpu), (two, three) in zip(FIT, spec):
        base = base_watts(cpu, gpu)
        for h, pinned in ((2.0, two), (3.0, three)):
            got = critical_duration(rating, base, gpu, h)
            assert (got is None) == (pinned is None)
            if pinned is not None:
                assert got == pytest.approx(pinned, abs=0.011)
    rating, cpu, gpu = B500
    base = base_watts(cpu, gpu)
    assert critical_duration(rating, base, gpu, 2.0, k=1.1) == pytest.approx(0.49, abs=0.01)
    assert critical_duration(rating, base, gpu, 2.0, k=1.3) == pytest.approx(2.21, abs=0.01)


def test_the_spike_train_figures():
    def settled(build, h, period=1.0):
        rating, cpu, gpu = build
        low = train_low_multiple(h, 0.1, period)
        return train_peak(cpu + 90 + low * gpu, cpu + 90 + h * gpu, 0.1, period)

    # The spec's four figures, at its 10% duty.
    assert settled(B500, 2.0) == pytest.approx(483, abs=0.5)
    assert 100 * settled(B500, 2.0) / 500 == pytest.approx(96.6, abs=0.05)
    assert 100 * settled(B500, 3.0) / 500 == pytest.approx(98.9, abs=0.05)
    assert settled((750, 250, 300), 2.0) == pytest.approx(657, abs=0.5)
    assert 100 * settled((750, 250, 300), 3.0) / 750 == pytest.approx(89.8, abs=0.05)
    # Rev. 2.1a of Intel's guide tests the 100 us row at 5% duty, not 10%.
    assert 100 * settled(B500, 3.0, 2.0) / 500 == pytest.approx(99.5, abs=0.05)
    # The first spike of a 3x train on the 500 W build is over the rating
    # and under the trip point.
    first = filtered_peak(472, 200, 3.0, 0.1)
    assert 500 < first < 600 and first == pytest.approx(510.1, abs=0.05)
    with pytest.raises(ValueError):
        train_low_multiple(11.0, 0.1, 1.0)


def test_intels_envelope_as_read():
    # Table 3-3, rev. 2.1a: both columns and the duty cycles.
    assert spikes.ENVELOPE == (
        (0.1, 150.0, 200.0, 5.0), (1.0, 145.0, 180.0, 8.0),
        (10.0, 135.0, 160.0, 12.5), (100.0, 110.0, 120.0, 25.0))
    assert [envelope_percent(d, "large") for d in (0.05, 0.1, 0.5, 1, 5, 10, 50, 100, 500)] == [
        200, 200, 180, 180, 160, 160, 120, 120, 100]
    assert [envelope_percent(d, "small") for d in COLUMNS_MS] == [150, 145, 135, 110]
    # Table 3-4, the guide's own 1,000 W example of the rest level.
    rests = [1000 * spikes.test_rest_fraction(g, duty) for _, _, g, duty in spikes.ENVELOPE]
    assert [round(r, 1) for r in rests] == [917.7, 897.3, 881.6, 923.8]


#: The spec's envelope table, which applied the over-450 W column to every
#: supply. Kept beside what the table read today gives for the 360 W builds.
SPEC_ENVELOPE = [
    (10.2, 8.7, 7.3, 4.4), (6.4, 5.4, 4.3, 2.3), (3.6, 3.1, 2.6, 1.64),
    (3.9, 3.4, 2.9, 1.87), (4.4, 3.9, 3.4, 2.43),
]


def test_the_envelope_table_and_where_the_source_changes_it():
    for (rating, cpu, gpu), pinned in zip(FIT, SPEC_ENVELOPE):
        large = [envelope_multiple(rating, cpu, gpu, d, "large") for d in COLUMNS_MS]
        for value, spec in zip(large, pinned):
            assert value == pytest.approx(spec, abs=0.06)
    # A 360 W supply is in the other column of Intel's table.
    assert spikes.envelope_column(360) == "small" and spikes.envelope_column(500) == "large"
    a1000 = [round(envelope_multiple(360, 121, 50, d), 2) for d in COLUMNS_MS]
    pro2000 = [round(envelope_multiple(360, 182, 70, d), 2) for d in COLUMNS_MS]
    assert a1000 == [6.58, 6.22, 5.5, 3.7]
    assert pro2000 == [3.83, 3.57, 3.06, 1.77]
    # At 100 ms the 120% row and a 1.2 x trip point are the same line.
    for rating, cpu, gpu in FIT[2:]:
        assert envelope_multiple(rating, cpu, gpu, 100.0) == pytest.approx(
            trip_multiple(rating, base_watts(cpu, gpu), gpu, 100.0), rel=1e-9)


def test_the_card_allowance_as_read():
    assert [round(card_allowance(200, d), 2) for d in COLUMNS_MS] == [3.0, 2.5, 2.0, 1.5]
    assert [round(card_allowance(70, d), 2) for d in COLUMNS_MS] == [2.5, 2.13, 1.75, 1.38]
    assert card_allowance(200, 1000) == 1.0 == card_allowance(50, 2000)
    assert card_allowance(200, 0.05) == 3.0 and card_allowance(75, 0.05) == 2.5
    assert spikes.card_column(145) == "total" and spikes.card_column(70) == "slot"


def test_which_builds_a_full_allowance_would_trip():
    body = client.get("/api/spikes").json()
    hit = {(b["psuRatingWatts"], b["gpuId"]): [c["durationMs"] for c in b["columns"]
                                               if c["allowanceTripsProtection"]]
           for b in body["builds"]}
    assert hit == {
        (360, "rtx-a1000"): [], (360, "rtx-pro-2000"): [],
        (500, "rtx-pro-4500"): [1.0, 10.0], (750, "rtx-pro-5000"): [1.0, 10.0],
        (1500, "rtx-pro-6000"): [],
    }
    # Inside Intel's envelope the allowance always fits: the table was
    # written for it.
    assert not any(c["allowanceOutsideEnvelope"] for b in body["builds"] for c in b["columns"])
    # With a trip point just loose enough for Intel's test, none trips.
    assert not any(b["passingAllowanceTrips"] for b in body["builds"])
    assert {b["passingThreshold"] for b in body["builds"]} == {1.35, 1.6}


def test_the_estimated_protection_would_not_ride_through_intels_test():
    # k = 1.2 with a 1 ms filter trips on the 1 ms and 10 ms rows of either
    # column: the spec's headline protection is tighter than a supply built
    # to the guide can be.
    peaks = spikes.excursion_test_peaks()
    assert [(p.small_trips, p.large_trips) for p in peaks] == [
        (False, False), (True, True), (True, True), (False, False)]
    assert [p.large_peak for p in peaks] == [1.037, 1.468, 1.6, 1.2]
    assert minimum_threshold(1.0, "large") == pytest.approx(1.6, abs=1e-3)
    assert minimum_threshold(1.0, "small") == pytest.approx(1.35, abs=1e-3)
    passing = [(r.threshold, r.tau_ms) for r in spikes.sweep() if r.passes_large_test]
    assert passing == []
    assert [(r.threshold, r.tau_ms) for r in spikes.sweep() if r.passes_small_test] == [(1.3, 5.0)]


def test_the_surge_the_fitted_build_rides_through():
    s = spikes.surge()
    assert (s.base_watts, s.spike_watts, s.threshold_watts) == (940, 1120.0, 1800.0)
    assert s.filtered_peak_watts == pytest.approx(1120, abs=0.1) and not s.trips
    assert max(st.dc_watts for st in simulate()) == s.base_watts


def test_the_droop_bound():
    # The spec's linear figures, P d / (C V): 0.83 V and 0.42 V.
    assert 200 * 1e-4 / (2e-3 * 12) == pytest.approx(0.83, abs=0.005)
    assert 200 * 1e-4 / (4e-3 * 12) == pytest.approx(0.42, abs=0.005)
    # The exact fall is a little more, and the limit read today is 0.80 V
    # (+12 V may sit 7% low), not the 0.6 V of a 5% band.
    assert round(droop_bound(200, 0.1, 2000), 2) == 0.86
    assert round(droop_bound(200, 0.1, 3300), 2) == 0.52
    assert round(droop_bound(200, 0.1, 4000), 2) == 0.42
    assert spikes.RAIL_VOLTS - spikes.RAIL_MIN_VOLTS == pytest.approx(0.80)
    assert droop_bound(1e6, 100, 1) == 12.0     # the capacitor is simply empty


# --- the route ---------------------------------------------------------------------


def test_every_estimate_is_labelled():
    body = client.get("/api/spikes").json()
    by = {e["name"]: e for e in body["estimates"]}
    for name in ("protection trip point", "protection time constant",
                 "rest of the system", "12 V output capacitance"):
        assert by[name]["estimated"] is True
    assert by["12 V capacitive test load"]["estimated"] is False
    assert [d["estimated"] for d in body["droop"]] == [True, False, True]


def test_the_page_never_says_a_dell_supply_meets_or_misses_atx():
    for level in range(1, 6):
        text = client.get(f"/api/spikes?level={level}").text.lower()
        for phrase in ("meets atx", "misses atx", "atx 3 compliant", "atx-compliant",
                       "is built to intel", "fails intel"):
            assert phrase not in text
    assert "does not state" in client.get("/api/spikes").json()["notes"].lower()


def test_the_route_is_leveled_and_the_numbers_do_not_move():
    bodies = [client.get(f"/api/spikes?level={l}").json() for l in range(1, 6)]
    assert client.get("/api/spikes").json() == bodies[2]
    for key in ("intro", "notes"):
        texts = [b[key] for b in bodies]
        assert len(set(texts)) == 5 and len(texts[0]) > len(texts[4])
    for i in range(5):
        findings = [b["builds"][i]["finding"] for b in bodies]
        assert len(set(findings)) == 5 and len(findings[0]) > len(findings[4])
    assert len({b["surge"]["text"] for b in bodies}) == 5

    def numbers(b):
        return [[c["protectionMultiple"] for c in x["columns"]] for x in b["builds"]]
    assert all(numbers(b) == numbers(bodies[0]) for b in bodies)
    assert len(bodies[0]["builds"][0]["curve"]) == 33
    assert bodies[0]["builds"][0]["curve"][0]["durationMs"] == 0.05
    assert bodies[0]["builds"][0]["curve"][-1]["durationMs"] == 1000.0


def test_the_budget_answer_did_not_gain_a_surge_step_or_a_spike_table():
    body = client.get("/api/budget").json()
    assert "spikeTable" not in body
    assert "surge" not in {s["phase"] for s in body["trace"]}
