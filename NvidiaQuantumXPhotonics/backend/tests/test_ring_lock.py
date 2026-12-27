"""The micro-ring lock model (DCI-238): ring, package, lock and the thermal
scenario. The comparison with the second implementation is in
``test_ring_independent.py``."""

from __future__ import annotations

import itertools
import math

import pytest
from fastapi.testclient import TestClient

from app import lock, package_thermal, ring, ring_constants, ringlock, thermal
from app.anatomy import ANATOMY
from app.engine import simulate
from app.lock import all_lanes, hold, lag_kelvin, loop_hz_needed, mechanisms
from app.main import app
from app.package_thermal import AIR, LIQUID, band, ramp, risen, sink_for_band, swing
from app.ring import (
    BEST_X, Ring, bias_offset, flip_kelvin, heater_mw_for, kelvin_to_reach,
    linewidth, offset_after, on_resonance_heating, penalty_at, reach_kelvin,
    red_side_power_limit, self_heating, slope, stiffness, tolerance_kelvin,
)
from app.ringlock import RING_LOCK, SWEEP
from app.thermal import THERMAL, THERMAL_PHASES, simulate_thermal
from twinkit.testing import (
    TraceProfile, assert_deterministic, assert_engine_is_pure,
    assert_trace_invariants,
)

client = TestClient(app)
LATERAL = Ring()
Z_SHAPED = Ring(q=3_700, heater=73, heater_max=32)
TEXTBOOK = Ring(q=5_000, drift=60, heater=250, heater_max=10, bias_x=BEST_X, bus_mw=0)

#: A grid over every design the sweep's ranges allow, corners included.
GRID = [
    Ring(q=q, drift=k, heater=e, bias_x=x, bus_mw=b)
    for q, k, e, x, b in itertools.product(
        (2_000, 3_700, 9_000), (50, 100), (40, 250), (0.5, BEST_X, 1.0), (0, 3, 12))
]


def test_every_model_module_is_pure():
    for m in (ring, package_thermal, lock, ring_constants, ringlock, thermal):
        assert_engine_is_pure(m)


# --- the specification's pins, and where arithmetic moves them ----------------


def test_the_specs_textbook_ring():
    """DCI-238 step 3. Its 0.44 K and 0.59 K are 0.435 and 0.584 here."""
    r = TEXTBOOK
    assert linewidth(r) == 262
    assert bias_offset(r) == pytest.approx(75.63, abs=0.01)
    assert flip_kelvin(r) == pytest.approx(1.2605, abs=1e-4)
    assert tolerance_kelvin(r, 0.5, cooling=True) == pytest.approx(0.435, abs=1e-3)
    assert tolerance_kelvin(r, 1.0, cooling=True) == pytest.approx(0.584, abs=1e-3)
    assert [round(penalty_at(r, k), 1) for k in (0.5, 1.0, -0.5, -1.0)] == [
        0.4, 1.3, 0.7, 4.5]
    assert 576 * heater_mw_for(r, 40) / 1000 == pytest.approx(5.53, abs=0.005)


def test_the_best_bias_is_where_the_slope_peaks():
    assert max((i / 10_000 for i in range(1, 20_000)), key=slope) == pytest.approx(
        BEST_X, abs=1e-4)


# --- the review's own worked figures, reproduced -------------------------------


def test_the_reviews_lateral_ring_is_reproduced():
    """Huang and others, arXiv 2609.36690, section IV: 210 pm at x = 0.80,
    about 5.8 mW absorbed, 920 pm of self-heating, and 1092 pm for 20 K."""
    r = LATERAL
    assert round(bias_offset(r)) == 210
    heat = self_heating(r, bias_offset(r))
    assert heat == pytest.approx(920, abs=10)
    assert heat / r.absorbed_drift == pytest.approx(5.8, abs=0.05)
    assert 20 * r.drift == pytest.approx(1092)
    # Its +465 pm corner: 5 K, 100 pm, and 10% of the self-heating.
    corner = 5 * r.drift + r.fab_offset + 0.1 * heat
    assert corner == pytest.approx(465, abs=1)
    assert corner / r.heater == pytest.approx(2.9, abs=0.05)
    assert round(linewidth(Z_SHAPED)) == 354


def test_the_reviews_fold_over_powers_are_reproduced():
    """With 97% absorbed the notch first folds at 1.8 mW for Q 3,700 and 2.6
    for Q 2,500: the review's figures, from the red-side limit here."""
    for q, mw in ((3_700, 1.8), (2_500, 2.6)):
        assert red_side_power_limit(Ring(q=q, absorbed=0.97)) == pytest.approx(
            mw, abs=0.05)


# --- properties ----------------------------------------------------------------


@pytest.mark.parametrize("k", [0.01, 0.7, 4, 30])
def test_drift_balance_and_flip(k):
    for r in GRID:
        # The inverse undoes the balance.
        assert kelvin_to_reach(r, offset_after(r, k)) == pytest.approx(k, abs=1e-6)
        f = flip_kelvin(r)
        assert kelvin_to_reach(r, 0.0) == pytest.approx(-f)
        assert math.isinf(penalty_at(r, -f - 1e-6))
        assert math.isfinite(penalty_at(r, -f + 1e-3))
        # The blue side resists drift, and light only adds to the flip margin.
        assert stiffness(r, r.bias_x) >= 1 >= stiffness(r, -r.bias_x)
        assert f >= flip_kelvin(r.with_(bus_mw=0)) - 1e-9


def test_the_penalty_grows_away_from_the_steepest_point():
    for r in GRID:
        if r.bias_x != BEST_X:
            continue
        for sign in (1, -1):
            costs = [penalty_at(r, sign * i / 4) for i in range(60)]
            assert all(b >= a - 1e-9 for a, b in zip(costs, costs[1:]))
        assert heater_mw_for(r, 8) == pytest.approx(2 * heater_mw_for(r, 4))


def test_a_red_side_bias_is_unstable_above_its_power_limit():
    limit = red_side_power_limit(LATERAL)
    assert stiffness(LATERAL.with_(bus_mw=limit * 1.01), -BEST_X) < 0
    assert stiffness(LATERAL.with_(bus_mw=limit * 0.99), -BEST_X) > 0
    assert on_resonance_heating(LATERAL) == pytest.approx(1518.72)


def test_the_package_settles_at_its_swing_and_is_steepest_at_once():
    for p in (LIQUID, AIR):
        assert risen(p, 1e6) == pytest.approx(swing(p))
        assert ramp(p) > ramp(p, 1) > 0
        assert (risen(p, 1e-6)) / 1e-6 == pytest.approx(ramp(p), rel=1e-4)
    assert LIQUID.step_watts == pytest.approx(297.18)
    assert band(LIQUID) == pytest.approx(7.94, abs=0.01)
    assert band(AIR) == pytest.approx(27.83, abs=0.01)
    # Liquid's ramp is the steeper: a cold plate answers sooner.
    assert ramp(LIQUID) > ramp(AIR)


def test_a_heater_cannot_cool():
    hot, cold = hold(LATERAL, 0, 30), hold(LATERAL, 0, -30)
    assert hot.heater_mw == 0 and hot.unlocked_kelvin > 0 and not hot.flipped
    assert cold.heater_mw == LATERAL.heater_max and cold.unlocked_kelvin < 0
    inside = hold(LATERAL, 0, 5)
    assert inside.unlocked_kelvin == 0 and inside.penalty_db == 0


def test_reach_is_the_widest_band_with_no_ring_out_of_range():
    half = reach_kelvin(LATERAL) / 2
    assert all_lanes(LATERAL, half * 0.999).out_of_range == 0
    assert all_lanes(LATERAL, -half * 0.999).out_of_range == 0
    assert all_lanes(LATERAL, half * 1.01).out_of_range > 0


# --- the conclusion, written from the model ------------------------------------


def test_the_band_binds_and_watts_and_lag_do_not():
    budget = ringlock.BUDGET_W
    liquid, air = (mechanisms(LATERAL, p, budget) for p in (LIQUID, AIR))
    assert liquid.binding() == air.binding() == "reach"
    assert liquid.reach < 1 < air.reach
    assert liquid.watts == air.watts < 0.01
    assert max(liquid.lag, air.lag) < 0.01


def test_the_longer_heater_reverses_it():
    """The verdict says so, so it must be so."""
    air = mechanisms(Z_SHAPED, AIR, ringlock.BUDGET_W)
    assert air.reach < 1 and air.watts < 0.03
    assert "32 mW ring follows the air band whole" in RING_LOCK.verdict


def test_the_sweep_never_moves_the_conclusion_off_the_band():
    assert len(SWEEP) == 9
    for row in SWEEP:
        assert row.liquid_reach_share < 1 < row.air_reach_share
        assert row.watts_share < 0.01
        # 2.7 Hz would not do in the worst corner; 800 Hz would, six times over.
        slow, fast = ringlock.DEMONSTRATED_LOOP_HZ
        assert slow < row.loop_hz_needed < fast / 6


def test_where_the_liquid_build_would_run_out_too():
    """The estimate that matters, solved for: past about 0.050 K/W of cooler
    coupling liquid's band is as wide as the heaters' reach."""
    r = RING_LOCK
    assert r.liquid_sink_at_reach == pytest.approx(0.0498, abs=1e-4)
    assert r.air_sink_at_reach == pytest.approx(0.0229, abs=1e-4)
    at = LIQUID.with_(sink=sink_for_band(LIQUID, reach_kelvin(LATERAL)))
    assert band(at) == pytest.approx(reach_kelvin(LATERAL))
    # Which is past the whole range the estimate is given.
    assert r.liquid_sink_at_reach > ring_constants.CONSTANTS["sink_k_per_w_liquid"].high


def test_less_light_makes_the_same_drift_cost_more():
    rows = RING_LOCK.power_rows
    assert [r.air_out_of_range for r in rows] == [576] * 4
    assert [r.air_faded for r in rows] == [440, 335, 176, 0]
    assert [r.air_flipped for r in rows] == [29, 0, 0, 0]
    assert [r.flip_k for r in rows] == sorted(r.flip_k for r in rows)


def test_lag_formula():
    assert lag_kelvin(2.8, loop_hz=1) == pytest.approx(0.4456, abs=1e-4)
    assert loop_hz_needed(ramp(LIQUID), 0.435) == pytest.approx(2.54, abs=0.01)


# --- labels ---------------------------------------------------------------------


def test_every_constant_has_a_range_and_a_source():
    for key, c in ring_constants.CONSTANTS.items():
        assert c.low <= c.value <= c.high, key
        assert c.source, key
        assert c.source.startswith("estimate") == c.estimated, key
        assert c.url.startswith("https://") or c.estimated, key


def test_no_model_number_is_given_to_nvidia():
    for level in (1, 3, 5):
        body = client.get(f"/api/ring-lock?level={level}").json()
        assert "nvidia" in (body["summary"] + body["verdict"] + body["basis"]).lower()
    assert "NVIDIA publishes no Q" in RING_LOCK.basis


# --- the scenario ----------------------------------------------------------------


def test_the_thermal_trace():
    trace = simulate_thermal()
    assert_trace_invariants(trace, TraceProfile(phases=THERMAL_PHASES, anatomy=ANATOMY))
    assert_deterministic(simulate_thermal)
    for s in trace:
        assert s.thermal.liquid.lanes_flipped == 0
        assert s.thermal.liquid.lanes_out_of_range == 0
        assert s.thermal.liquid.ring_lock_margin_k > 14
        assert s.ports_up == 144 and s.pluggable_transceivers == 0
    by = {s.phase: s.thermal for s in trace}
    assert by["coldsoak"].air.lanes_out_of_range == 576
    assert by["hotsoak"].air.lanes_out_of_range == 576
    assert by["hotsoak"].air.worst_penalty_db == pytest.approx(0.757)
    assert by["coldsoak"].air.ring_lock_margin_k == pytest.approx(10.67)
    assert by["trafficstop"].liquid.lag_k == pytest.approx(0.011)
    assert by["fulltraffic"].liquid.kelvin == pytest.approx(2.97)


def test_only_the_thermal_scenario_carries_the_field():
    """The wire form of every other trace has no ``thermal`` key at all."""
    assert all("thermal" not in s.model_dump(by_alias=True) for s in simulate())
    for scenario in ("healthy", "laser-source-fails", "one-port-dark"):
        body = client.get(f"/api/lightpath?scenario={scenario}").json()
        assert all("thermal" not in s for s in body["trace"])
    body = client.get(f"/api/lightpath?scenario={THERMAL}").json()
    assert body["scenario"] == THERMAL
    assert all(s["thermal"]["air"]["lanesOutOfRange"] >= 0 for s in body["trace"])


def test_the_thermal_prose_is_leveled():
    at = {n: client.get(f"/api/lightpath?scenario=thermal&level={n}").json()["trace"]
          for n in (1, 3, 5)}
    for i in range(len(THERMAL_PHASES)):
        a, b, c = (at[n][i]["description"] for n in (1, 3, 5))
        assert len({a, b, c}) == 3 and len(a) > len(c)
