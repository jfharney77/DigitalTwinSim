"""The power swing on the DC bus (DCI-043): ``app/swing.py`` and the page's
presets.

The model's results are exact (a fixed point and crossings of exponentials).
They are checked here three ways that share no algebra with them: against a
forward-Euler integration that takes its energies from the powers, against
hand calculations and limiting cases, and against 100 random loads.
"""

from __future__ import annotations

import math
import random

import pytest
from fastapi.testclient import TestClient

import app.swing as swing_module
import app.swing_presets as presets_module
from app.engine import IDLE_BUSBAR_WATTS, RATED_BUSBAR_WATTS
from app.main import app as api
from app.swing import (
    Segment,
    SquareLoad,
    cap_farads,
    cap_volts,
    filter_start,
    full_swing_j,
    grid_pp_w,
    harmonics,
    harmonics_of,
    joules_per_farad,
    layer_swings_j,
    rainflow,
    rated_for_life_j,
    required_depth,
    sample,
    simulate,
    steady_state,
    storage_swing_j,
    tau_for_grid_pp,
    usable_fraction,
)
from app.swing_presets import (
    DEFAULT_PRESET,
    NVIDIA_SUPPLY_J,
    PRESET_IDS,
    TAUS,
    V_MAX,
    V_MIN,
    _PRESETS,
    swing_response,
)
from twinkit.testing import assert_engine_is_pure

client = TestClient(api)
STEP = SquareLoad(1_000_000.0, 300_000.0, 2.0, 0.75)
CHECKPOINT = SquareLoad(1_000_000.0, 300_000.0, 80.0, 0.75)
# The tolerance the spec asks for between the exact results and a simulation.
TOL = 0.005


def _rel(a: float, b: float) -> float:
    return abs(a - b) / max(abs(a), abs(b), 1e-12)


# --- purity and determinism ----------------------------------------------------


def test_both_modules_are_pure():
    assert_engine_is_pure(swing_module)
    assert_engine_is_pure(presets_module)


def test_the_response_is_deterministic():
    for preset in PRESET_IDS:
        assert swing_response(preset) == swing_response(preset)


# --- the rectangular wave by hand ----------------------------------------------


def test_the_load_is_the_engines_two_levels():
    info, segments, _, _ = _PRESETS[DEFAULT_PRESET]
    assert {s.watts for s in segments} == {float(RATED_BUSBAR_WATTS), float(IDLE_BUSBAR_WATTS)}
    assert STEP.delta_w == 700_000.0 and STEP.mean_w == 825_000.0


def test_harmonics_by_hand():
    """A_n = 2 dP / (n pi) |sin(n pi D)| at T = 2 s, D = 0.75."""
    got = harmonics(STEP, 4)
    assert [f for f, _ in got] == [0.5, 1.0, 1.5, 2.0]
    want = [
        2 * 700e3 / math.pi * math.sin(0.75 * math.pi),   # 315.1 kW
        2 * 700e3 / (2 * math.pi) * 1.0,                   # 222.8 kW
        2 * 700e3 / (3 * math.pi) * math.sin(0.25 * math.pi),  # 105.0 kW
        0.0,
    ]
    for (_, a), w in zip(got, want):
        assert abs(a - w) < 1e-6
    assert [round(a / 1e3, 1) for _, a in got] == [315.1, 222.8, 105.0, 0.0]


def test_the_general_fourier_integral_agrees_with_the_closed_form():
    for load in (STEP, CHECKPOINT, SquareLoad(5.0, 1.0, 3.0, 0.2)):
        for (f1, a1), (f2, a2) in zip(harmonics(load, 9), harmonics_of(load.segments(), 9)):
            assert f1 == pytest.approx(f2) and a1 == pytest.approx(a2, abs=1e-9 * load.delta_w)


def test_full_smoothing_by_hand():
    assert full_swing_j(STEP) == pytest.approx(262_500.0)        # 73 Wh
    assert full_swing_j(CHECKPOINT) == pytest.approx(10_500_000.0)  # 2.9 kWh
    # Largest at half duty: dP * T / 4.
    assert full_swing_j(SquareLoad(1.0, 0.0, 8.0, 0.5)) == pytest.approx(2.0)


def test_grid_ripple_by_hand_at_tau_one_second():
    """a = e^-1.5, b = e^-0.5: 700 kW * (1-a)(1-b)/(1-ab) = 247.46 kW."""
    a, b = math.exp(-1.5), math.exp(-0.5)
    want = 700e3 * (1 - a) * (1 - b) / (1 - a * b)
    assert grid_pp_w(STEP, 1.0) == pytest.approx(want, rel=1e-12)
    assert round(want / 1e3, 1) == 247.5


def test_the_specs_tau_table():
    """Grid ripple and storage swing = tau x ripple, T = 2 s, D = 0.75."""
    want = {0.1: (695.3, 69.5), 1.0: (247.5, 247.5), 5.0: (52.4, 261.8), 30.0: (8.7, 262.5)}
    for tau, (pp_kw, kj) in want.items():
        assert round(grid_pp_w(STEP, tau) / 1e3, 1) == pp_kw
        assert round(storage_swing_j(STEP, tau) / 1e3, 1) == kj


def test_limits_of_the_ripple():
    # tau far longer than the period: ripple -> dP D (1-D) T / tau, swing -> full.
    for tau in (1e3, 1e5, 1e8):
        assert grid_pp_w(STEP, tau) == pytest.approx(full_swing_j(STEP) / tau, rel=3 / tau)
        assert storage_swing_j(STEP, tau) == pytest.approx(full_swing_j(STEP), rel=3 / tau)
    # tau far shorter than either part of the step: ripple -> dP, swing -> dP tau.
    for tau in (1e-2, 1e-3, 1e-5):
        assert grid_pp_w(STEP, tau) == pytest.approx(STEP.delta_w)
        assert storage_swing_j(STEP, tau) == pytest.approx(STEP.delta_w * tau)
    # No swing in the load, none anywhere.
    flat = SquareLoad(5.0, 5.0, 2.0, 0.4)
    assert grid_pp_w(flat, 1.0) == 0.0 and full_swing_j(flat) == 0.0


def test_the_ripple_never_exceeds_the_load_and_the_swing_never_exceeds_full():
    rng = random.Random(43)
    for _ in range(200):
        load = SquareLoad(rng.uniform(1, 9), rng.uniform(0, 1), rng.uniform(0.1, 100),
                          rng.uniform(0.02, 0.98))
        last = load.delta_w * 1.0000001
        for tau in (0.001, 0.01, 0.1, 1, 10, 100, 1000):
            pp = grid_pp_w(load, tau)
            assert 0 <= pp <= last          # falls as tau grows
            assert tau * pp <= full_swing_j(load) * (1 + 1e-9)
            last = pp * (1 + 1e-12)


def test_solving_for_tau_inverts_the_ripple():
    for target in (300e3, 50e3, 8.7494e3):
        tau = tau_for_grid_pp(STEP, target)
        assert grid_pp_w(STEP, tau) == pytest.approx(target, rel=1e-9)
    assert tau_for_grid_pp(STEP, grid_pp_w(STEP, 30.0)) == pytest.approx(30.0, rel=1e-9)
    with pytest.raises(ValueError):
        tau_for_grid_pp(STEP, STEP.delta_w)


# --- the exact steady state against the closed form and against Euler -----------


def test_the_general_solver_reproduces_the_closed_form():
    for load in (STEP, CHECKPOINT):
        for tau in (0.016, 0.1, 1.0, 5.0, 30.0, 400.0):
            ss = steady_state(load.segments(), (tau,))
            assert ss.grid_pp_w == pytest.approx(grid_pp_w(load, tau), rel=1e-10)
            assert ss.layers[0].swing_j == pytest.approx(tau * grid_pp_w(load, tau), rel=1e-10)
            assert ss.mean_w == pytest.approx(load.mean_w)


def test_the_steady_state_is_a_fixed_point():
    """Start the filter at ``filter_start`` and one period later it is back."""
    info, segments, _, _ = _PRESETS["step-and-checkpoint"]
    for tau in TAUS:
        y0 = y = filter_start(segments, tau)
        for seg in segments:
            y = seg.watts + (y - seg.watts) * math.exp(-seg.seconds / tau)
        assert y == pytest.approx(y0, rel=1e-12)


def test_the_three_layer_table_pinned():
    """Exact values. The spec's draft table came from a 1 ms Euler run, which
    is coarse for a 16 ms time constant: its capacitor row read 10.5 kJ and
    656 kW where the exact figures are dP*tau = 11.2 kJ and dP = 700 kW."""
    step = steady_state(STEP.segments(), TAUS)
    cap, sc, bat = step.layers
    assert round(step.grid_pp_w / 1e3, 1) == 8.7
    assert (round(cap.swing_j / 1e3, 1), round(cap.peak_w / 1e3)) == (11.2, 700)
    assert (round(sc.swing_j / 1e3), round(sc.peak_w / 1e3)) == (248, 563)
    assert (round(bat.swing_j / 1e3), round(bat.peak_w / 1e3)) == (38, 84)
    ck = steady_state(CHECKPOINT.segments(), TAUS)
    cap, sc, bat = ck.layers
    assert round(ck.grid_pp_w / 1e3) == 317
    assert (round(cap.swing_j / 1e3, 1), round(cap.peak_w / 1e3)) == (11.2, 700)
    assert (round(sc.swing_j / 1e6, 2), round(sc.peak_w / 1e3)) == (1.11, 662)
    assert (round(bat.swing_j / 1e6, 2), round(bat.peak_w / 1e3)) == (8.54, 520)


def test_the_capacitor_layer_by_hand():
    """16 ms is far shorter than either part of the step, so the fast filter
    settles: swing = dP * tau = 700 kW * 16 ms = 11.2 kJ, peak = dP."""
    cap = steady_state(STEP.segments(), TAUS).layers[0]
    assert cap.swing_j == pytest.approx(700e3 * 0.016, rel=1e-9)
    assert cap.peak_w == pytest.approx(700e3, rel=1e-9)


@pytest.mark.parametrize("preset", PRESET_IDS)
def test_every_preset_matches_an_euler_simulation(preset):
    _, segments, _, _ = _PRESETS[preset]
    exact = steady_state(segments, TAUS)
    euler = simulate(segments, TAUS, dt_s=TAUS[0] / 40)
    assert _rel(exact.grid_pp_w, euler.grid_pp_w) < TOL
    for layer, swing, peak in zip(exact.layers, euler.layer_swing_j, euler.layer_peak_w):
        assert _rel(layer.swing_j, swing) < TOL, layer.kind
        assert _rel(layer.peak_w, peak) < TOL, layer.kind
    # The layers and the grid account for the load at every step,
    assert abs(euler.residual_j) < 1e-6 * exact.total_swing_j
    # and no layer gains or loses energy over a period (1e-6 of its swing).
    for layer, net in zip(exact.layers, euler.layer_net_j):
        assert abs(net) < 1e-6 * layer.swing_j, layer.kind


def _random_load(rng: random.Random) -> tuple[Segment, ...]:
    return tuple(
        Segment(rng.uniform(0.2, 1.5), rng.uniform(0.0, 1e6))
        for _ in range(rng.randint(2, 4))
    )


def test_one_hundred_random_loads_match_the_simulation():
    rng = random.Random(2026)
    for case in range(100):
        segments = _random_load(rng)
        t1 = rng.uniform(0.05, 0.3)
        taus = (t1, t1 * rng.uniform(3, 10), t1 * rng.uniform(30, 100))
        exact = steady_state(segments, taus)
        euler = simulate(segments, taus, dt_s=t1 / 300)
        assert _rel(exact.grid_pp_w, euler.grid_pp_w) < TOL, case
        for layer, swing, peak in zip(exact.layers, euler.layer_swing_j, euler.layer_peak_w):
            assert _rel(layer.swing_j, swing) < TOL, (case, layer.kind)
            assert _rel(layer.peak_w, peak) < TOL, (case, layer.kind)


def test_one_hundred_random_square_loads_match_the_closed_forms():
    rng = random.Random(7)
    for case in range(100):
        load = SquareLoad(rng.uniform(2e5, 1e6), rng.uniform(0, 2e5), rng.uniform(0.5, 4),
                          rng.uniform(0.1, 0.9))
        t1 = rng.uniform(0.05, 0.2)
        taus = (t1, t1 * rng.uniform(4, 10), t1 * rng.uniform(40, 100))
        euler = simulate(load.segments(), taus, dt_s=t1 / 300)
        assert _rel(grid_pp_w(load, taus[-1]), euler.grid_pp_w) < TOL, case
        for want, got in zip(layer_swings_j(load, taus), euler.layer_swing_j):
            assert _rel(want, got) < TOL, case


# --- the tau identity, any piecewise-constant load ------------------------------


def test_the_tau_identity_holds_for_arbitrary_loads_in_simulation():
    """One storage behind one filter: its energy swing, integrated from its
    power step by step, is tau times the grid's peak-to-peak."""
    rng = random.Random(11)
    for case in range(40):
        segments = _random_load(rng)
        tau = rng.uniform(0.1, 20.0)
        euler = simulate(segments, (tau,), dt_s=min(tau, 0.2) / 200)
        assert _rel(euler.layer_swing_j[0], tau * euler.grid_pp_w) < 1e-3, case
        exact = steady_state(segments, (tau,))
        assert exact.layers[0].swing_j == pytest.approx(tau * exact.grid_pp_w, rel=1e-12)


def test_all_the_storage_together_swings_tau_g_times_the_grid_ripple():
    """E_cap + E_supercap + E_battery = const - tau_g * y_g, so the three
    layers taken together obey the same identity, and their separate swings
    add up to at least that (layers pass energy between themselves)."""
    for preset in PRESET_IDS:
        _, segments, _, _ = _PRESETS[preset]
        ss = steady_state(segments, TAUS)
        times = [ss.period_s * i / 4000 for i in range(4000)]
        samples = sample(segments, TAUS, times)
        total = [sum(s.layer_j) for s in samples]
        assert max(total) - min(total) == pytest.approx(ss.total_swing_j, rel=2e-3)
        assert ss.total_swing_j == pytest.approx(TAUS[-1] * ss.grid_pp_w, rel=1e-12)
        assert sum(layer.swing_j for layer in ss.layers) >= ss.total_swing_j * (1 - 1e-9)


def test_layer_powers_sum_to_load_minus_grid_at_every_sample():
    for preset in PRESET_IDS:
        _, segments, _, _ = _PRESETS[preset]
        ss = steady_state(segments, TAUS)
        for s in sample(segments, TAUS, [ss.period_s * i / 997 for i in range(997)]):
            assert sum(s.layer_w) == pytest.approx(s.load_w - s.grid_w, abs=1e-6)
            assert all(e >= 0 for e in s.layer_j)
            assert ss.grid_min_w - 1e-6 <= s.grid_w <= ss.grid_max_w + 1e-6


def test_energy_closes_over_a_period():
    """The grid supplies exactly the load's energy: mean grid = mean load."""
    for preset in PRESET_IDS:
        _, segments, _, _ = _PRESETS[preset]
        ss = steady_state(segments, TAUS)
        n = 20_000
        grid = sum(s.grid_w for s in sample(segments, TAUS, [ss.period_s * (i + 0.5) / n for i in range(n)])) / n
        assert grid == pytest.approx(ss.mean_w, rel=1e-6)


def test_samples_agree_with_the_solvers_extremes():
    _, segments, _, _ = _PRESETS["step-and-checkpoint"]
    ss = steady_state(segments, TAUS)
    samples = sample(segments, TAUS, [ss.period_s * i / 40_000 for i in range(40_000)])
    for n, layer in enumerate(ss.layers):
        assert max(s.layer_j[n] for s in samples) == pytest.approx(layer.swing_j, rel=2e-3)
        assert max(abs(s.layer_w[n]) for s in samples) == pytest.approx(layer.peak_w, rel=1e-3)


# --- what each layer must be -----------------------------------------------------


def test_the_capacitor_window_by_hand():
    # 840^2 - 760^2 = 128,000, so one farad holds 64,000 J in the window.
    assert joules_per_farad(760.0, 840.0) == pytest.approx(64_000.0)
    assert cap_farads(11_200.0, 760.0, 840.0) == pytest.approx(0.175)
    assert usable_fraction(760.0, 840.0) == pytest.approx(1 - (760 / 840) ** 2)
    # A capacitor run down to half its voltage has given up three quarters.
    assert usable_fraction(0.5, 1.0) == 0.75
    with pytest.raises(ValueError):
        joules_per_farad(840.0, 760.0)


def test_the_bus_voltage_stays_in_the_window_and_touches_both_ends():
    for preset in PRESET_IDS:
        body = swing_response(preset)
        volts = [s.bus_volts for s in body.samples]
        assert min(volts) >= V_MIN - 0.01 and max(volts) <= V_MAX + 0.01
        assert min(volts) == pytest.approx(V_MIN, abs=0.5)
        assert max(volts) == pytest.approx(V_MAX, abs=0.5)
        cap = body.layers[0]
        # A larger capacitor keeps the swing inside a narrower band.
        assert cap_volts(cap.swing_joules, 2 * cap.farads, V_MIN) < V_MAX


def test_a_droop_controlled_bus_gives_the_same_time_constant():
    """Independent check of the capacitor layer (MODEL_SWING.md, section 6).
    If the upstream source raises its power by k watts per volt of sag, the
    linearised bus is first order with tau = C * V / k. With the window
    carrying the whole swing, k = dP / dV, and C from the energy window:
    tau = (dP * tau_1 / (V * dV)) * V / (dP / dV) = tau_1."""
    cap = swing_response(DEFAULT_PRESET).layers[0]
    d_v = V_MAX - V_MIN
    k = STEP.delta_w / d_v
    v_mid = (V_MAX + V_MIN) / 2
    assert cap.farads * v_mid / k == pytest.approx(TAUS[0], rel=1e-3)


def test_supply_counts_are_the_swing_over_nvidias_figure():
    cap = swing_response(DEFAULT_PRESET).layers[0]
    assert cap.supplies_if_usable == math.ceil(cap.swing_joules / NVIDIA_SUPPLY_J) == 10
    assert cap.supplies_if_total == 52
    assert cap.stored_at_v_max_joules == pytest.approx(0.5 * 0.175 * 840**2)


def test_rainflow_counts():
    # A plain swing: one full cycle of its range per period.
    assert sum(n for _, n in rainflow((5.0, 0.0))) == 1.0
    assert {r for r, _ in rainflow((5.0, 0.0))} == {5.0}
    # A big cycle with two small ones riding on it.
    cycles = rainflow((10.0, 4.0, 6.0, 0.0, 3.0, 1.0))
    assert sum(n for r, n in cycles if r == 10.0) == 1.0
    assert sorted(r for r, n in cycles if n == 1.0 and r < 10.0) == [2.0, 2.0]
    assert rainflow((3.0,)) == []
    # Rotating the period does not change the count.
    a = sorted(rainflow((10.0, 4.0, 6.0, 0.0, 3.0, 1.0)))
    b = sorted(rainflow((0.0, 3.0, 1.0, 10.0, 4.0, 6.0)))
    assert sum(n for _, n in a) == sum(n for _, n in b)
    assert max(r for r, _ in a) == max(r for r, _ in b)


def test_the_nested_preset_counts_its_steps_and_its_checkpoint():
    _, segments, _, _ = _PRESETS["step-and-checkpoint"]
    ss = steady_state(segments, TAUS)
    for layer in ss.layers[:2]:
        cycles = rainflow(layer.turning_j)
        # Thirty steps per period; the largest cycle is the layer's swing.
        assert sum(n for _, n in cycles) == 30.0, layer.kind
        assert max(r for r, _ in cycles) == pytest.approx(layer.swing_j, rel=1e-9)
    battery = rainflow(ss.layers[2].turning_j)
    assert max(r for r, _ in battery) == pytest.approx(ss.layers[2].swing_j, rel=1e-9)
    # The slow layer does not reverse on every step once it is charging hard.
    assert 1.0 <= sum(n for _, n in battery) <= 30.0


def test_required_depth_by_hand():
    """T = 2 s: 43,200 cycles a day, 157.68 million in ten years.
    k = 2:   sqrt(5000 / 1.5768e8)        = 0.563%
    k = 1.5: (5000 / 1.5768e8)^(2/3)      = 0.100%"""
    assert 86_400 / 2 * 365 * 10 == 157_680_000
    assert required_depth(5000, 2.0, 2.0, 10) == pytest.approx(math.sqrt(5000 / 157_680_000))
    assert round(100 * required_depth(5000, 2.0, 2.0, 10), 3) == 0.563
    assert round(100 * required_depth(5000, 1.5, 2.0, 10), 3) == 0.100
    # Few enough cycles and the layer may be cycled fully.
    assert required_depth(5000, 2.0, 86_400.0, 10) == 1.0


def test_miner_sizing_reduces_to_swing_over_depth_for_one_cycle():
    swing = steady_state(STEP.segments(), TAUS).layers[2].swing_j
    for k in (2.0, 1.5):
        want = swing / required_depth(5000, k, 2.0, 10)
        got = rated_for_life_j([(swing, 1.0)], 2.0, 5000, k, 10)
        assert got == pytest.approx(want, rel=1e-12)
    battery = swing_response(DEFAULT_PRESET).layers[2]
    assert round(battery.rated_for_life_joules / 1e6, 1) == 6.8      # 1.9 kWh
    assert round(battery.rated_for_life_alt_joules / 1e6) == 38
    # The exponent moves the answer more than fivefold.
    assert battery.rated_for_life_alt_joules > 5 * battery.rated_for_life_joules


def test_miner_sizing_uses_exactly_one_life():
    cycles = [(4.0, 1.0), (1.0, 12.0), (0.5, 0.5)]
    for k in (1.5, 2.0, 3.0):
        rated = rated_for_life_j(cycles, 10.0, 5000, k, 10)
        damage = 10 * (365 * 86_400 / 10.0) * sum(n * (r / rated) ** k for r, n in cycles) / 5000
        assert damage == pytest.approx(1.0, rel=1e-12)
    # Never rated below the deepest cycle.
    assert rated_for_life_j([(4.0, 1.0)], 1e9, 5000, 2.0, 10) == 4.0


def test_each_cycled_layers_rating_is_the_larger_requirement():
    for preset in PRESET_IDS:
        for layer in swing_response(preset).layers[1:]:
            assert layer.rated_joules == max(layer.rated_for_energy_joules, layer.rated_for_life_joules)
            assert layer.rated_for_energy_joules == pytest.approx(layer.swing_joules / layer.depth_limit, abs=0.2)
            assert layer.binding in ("energy", "cycle life")
            assert layer.implied_c_rate == pytest.approx(
                layer.peak_watts / (layer.rated_joules / 3600), abs=0.01)


# --- the endpoint -----------------------------------------------------------------


def test_the_endpoint_serves_every_preset_and_refuses_an_unknown_one():
    default = client.get("/api/swing").json()
    assert default["preset"]["id"] == DEFAULT_PRESET
    assert [p["id"] for p in default["presets"]] == list(PRESET_IDS)
    for preset in PRESET_IDS:
        body = client.get(f"/api/swing?preset={preset}").json()
        assert body["preset"]["id"] == preset
        assert body["periodSeconds"] == pytest.approx(sum(s["seconds"] for s in body["segments"]))
        times = [s["t"] for s in body["samples"]]
        assert times == sorted(times) and len(set(times)) == len(times)
        assert times[-1] < body["periodSeconds"] * body["periodsShown"]
        for s in body["samples"]:
            layers = s["capacitorWatts"] + s["supercapacitorWatts"] + s["batteryWatts"]
            assert layers == pytest.approx(s["loadWatts"] - s["gridWatts"], abs=0.3)
        assert body["totalSwingJoules"] == pytest.approx(
            body["gridTauSeconds"] * body["gridPpWatts"], rel=1e-4)
        assert body["totalSwingJoules"] <= body["fullSwingJoules"]
    assert client.get("/api/swing?preset=nope").status_code == 404


def test_the_samples_show_each_layers_full_swing_and_peak():
    """What the page draws reaches what the tables state."""
    for preset in PRESET_IDS:
        body = client.get(f"/api/swing?preset={preset}").json()
        for layer in body["layers"]:
            key = layer["kind"]
            top = max(s[f"{key}Joules"] for s in body["samples"])
            peak = max(abs(s[f"{key}Watts"]) for s in body["samples"])
            assert top == pytest.approx(layer["swingJoules"], rel=0.02), (preset, key)
            assert peak == pytest.approx(layer["peakWatts"], rel=0.05), (preset, key)


def test_the_page_says_whose_numbers_are_whose():
    body = client.get("/api/swing").json()
    assert [p["basis"] for p in body["provenance"]] == ["nvidia", "twin", "illustrative"]
    nvidia, twin, illustrative = (p["text"] for p in body["provenance"])
    assert "30%" in nvidia and "100 ms" in nvidia and "1,200 J" in nvidia
    assert "not re-read" in nvidia
    assert "cycle-life" in illustrative and "not NVIDIA's design" in illustrative
    assert "not NVIDIA's design" in body["intro"] or "not\nNVIDIA's design" in body["intro"]
    assert len(body["limits"]) >= 4


def test_the_prose_is_leveled_and_has_no_em_dash():
    bodies = {lv: client.get(f"/api/swing?level={lv}").json() for lv in (1, 3, 5)}
    for key in ("intro", "introTitle"):
        assert len({b[key] for b in bodies.values()}) == 3
    assert len(bodies[1]["intro"]) > len(bodies[3]["intro"]) > len(bodies[5]["intro"])
    for body in bodies.values():
        text = repr(body["intro"]) + repr(body["preset"]) + repr([l["note"] for l in body["layers"]])
        assert "—" not in text
    # Numbers do not depend on the reading level.
    assert bodies[1]["samples"] == bodies[5]["samples"]
    assert bodies[1]["gridPpWatts"] == bodies[5]["gridPpWatts"]


def test_the_power_path_trace_is_untouched_by_the_new_route():
    """The digest test in test_scenarios.py pins the trace; this pins that
    the swing route adds nothing to the power-path response."""
    assert "samples" not in client.get("/api/powerpath").json()


def test_the_catalog_quotes_the_models_numbers():
    """The energy-storage options quote the twin's own figures next to
    NVIDIA's; they are computed at import from the same model, never typed."""
    from app.catalog import CATALOG

    cat = next(c for c in CATALOG if c.id == "energy-storage")
    opts = {o.id: o.details for o in cat.options}
    ss = steady_state(_PRESETS["training-step"][1], TAUS)
    cap, sc, _ = ss.layers
    assert f"{cap.swing_j / 1e3:.1f} kJ" in opts["rack-capacitors"]
    assert "0.175 F" in opts["rack-capacitors"]
    assert f"{sc.swing_j / 1e3:.0f} kJ" in opts["supercapacitors"]
    assert "illustrative" in opts["rack-capacitors"]


def test_the_static_build_enumerates_every_preset():
    """docs/STATIC_HOSTING.md: a query parameter the builder cannot list
    needs frontend/static.json, or the hosted page 404s on that preset."""
    import json
    from pathlib import Path

    static = json.loads((Path(__file__).parents[2] / "frontend" / "static.json").read_text())
    assert sorted(static["params"]["preset"]) == sorted(PRESET_IDS)
