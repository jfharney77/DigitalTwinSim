"""DCI-248: a load step on the rack loop under five pump strategies.

``app/transient.py`` is held three ways: to the DCI-248 spec's own tables
(pinned beside the real figures where they differ), to an independent
implementation that shares no code with it (``tools/ir7000_step_tables.py``:
forward Euler at 2 ms and a bisected history, where the backend integrates
each 10 ms step exactly and walks a queue of parcels), and to the twin's own
trace. ``spec_transient.md`` holds the derivation; its tables are that tool's
output and a test here fails if they drift."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.loadstep
import app.transient as T
from app.engine import simulate
from app.loadstep import COPY, SENSITIVITY, loadstep_response
from app.looprise import COOLANT_W_PER_LPM_K_EXACT
from app.main import app as api
from twinkit.testing import assert_deterministic, assert_engine_is_pure

REPO = Path(__file__).resolve().parents[3]
CLIENT = TestClient(api)


def _tool():
    path = REPO / "tools" / "ir7000_step_tables.py"
    spec = importlib.util.spec_from_file_location("ir7000_step_tables", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TOOL = _tool()
NUM = TOOL.numbers()
CHANGES = {sid: change for sid, _, change in SENSITIVITY}
RUNS = {s: T.simulate_step(s) for s in T.STRATEGIES}


PEAK_TOL_K = 0.01
TIME_TOL_S = 0.05


def close(run: T.StepRun, other: dict) -> None:
    """Backend and tool agree: peaks to 0.01 K, times to 0.05 s. The steps
    (10 ms exact, 2 ms Euler) leave about that much; see the convergence test."""
    assert run.peak_rise_k == pytest.approx(other["peak"], abs=PEAK_TOL_K), run.strategy
    assert run.seconds_above_limit == pytest.approx(other["above"], abs=TIME_TOL_S), run.strategy
    assert (run.settle_seconds is None) == (other["settle"] is None), run.strategy
    if run.settle_seconds is not None:
        assert run.settle_seconds == pytest.approx(other["settle"], abs=TIME_TOL_S), run.strategy
    # A run that rings to the end is compared by its peak: its last instant
    # is a phase, not a level.
    if run.settle_seconds is not None or run.strategy == T.HOLD:
        assert run.final_rise_k == pytest.approx(other["final"], abs=PEAK_TOL_K), run.strategy


# --- purity, determinism, and the twin's own figures -----------------------------


def test_the_modules_are_pure_and_deterministic():
    assert_engine_is_pure(T)
    assert_engine_is_pure(app.loadstep)
    assert_deterministic(lambda: T.simulate_step(T.FEEDFORWARD))


def test_the_loads_and_flows_are_the_trace_s_own():
    loaded = [(float(s.it_load_watts), float(s.flow_lpm)) for s in simulate() if s.it_load_watts]
    assert tuple(loaded) == T.TWIN_STEPS
    assert T.DEFAULT.w_per_lpm_k == COOLANT_W_PER_LPM_K_EXACT


def test_the_tool_typed_the_same_twin_figures():
    k = T.DEFAULT
    t = TOOL.TWIN
    assert t["steps"] == T.TWIN_STEPS
    assert (t["hot_litres"], t["copper_kg"], t["pipe_litres"], t["pump_lag_s"]) == (
        k.hot_litres, k.copper_kg, k.pipe_litres, k.pump_lag_s)
    assert (t["flow_min"], t["flow_max"], t["set_point_k"], t["limit_k"]) == (
        k.flow_min_lpm, k.flow_max_lpm, k.set_point_k, k.limit_k)
    assert (t["ramp_s"], t["step_at_s"], t["duration_s"], t["settle_band_k"]) == (
        k.ramp_s, k.step_at_s, k.duration_s, k.settle_band_k)
    assert t["delays_s"] == T.TELEMETRY_DELAYS_S
    assert t["light_step_w"] == T.CASES[T.CASE_LIGHT]
    # The tool types Dow's row; the backend reads the shared table.
    assert TOOL.W_PER_LPM_K == pytest.approx(k.w_per_lpm_k, rel=1e-4)
    assert TOOL.COPPER_CP == T.COPPER_J_PER_KG_K
    assert NUM["checks"]["capacity"] == pytest.approx(k.capacity_j_per_k, rel=1e-4)


# --- the linearisation and the tuning rule ----------------------------------------


def test_the_linearisation_matches_the_tool_and_the_spec_s_ranges():
    for (q, f), other in zip(T.TWIN_STEPS, NUM["linear"]):
        t = T.simc(q, f)
        assert t.gain_k_per_lpm == pytest.approx(other["gain"], rel=1e-3)
        assert t.tau_s == pytest.approx(other["tau"], rel=1e-3)
        assert t.pipe_dead_s == pytest.approx(other["deadPipe"], rel=1e-9)
        assert t.kc_lpm_per_k == pytest.approx(other["kc"], rel=1e-3)
        assert t.ti_s == pytest.approx(other["ti"], rel=1e-3)
    light, mid, full = (T.simc(q, f) for q, f in T.TWIN_STEPS)
    # The spec's table, to its own rounding: gain -0.112 / -0.045 / -0.026,
    # tau 30.2 / 12.1 / 6.9 s, pipe dead time 5.3 / 2.1 / 1.2 s.
    assert [round(t.gain_k_per_lpm, 3) for t in (light, mid, full)] == [0.112, 0.045, 0.026]
    assert [round(t.tau_s, 1) for t in (light, mid, full)] == [30.2, 12.1, 6.9]
    assert [round(t.pipe_dead_s, 1) for t in (light, mid, full)] == [5.3, 2.1, 1.2]
    assert light.gain_k_per_lpm / full.gain_k_per_lpm == pytest.approx(4.4, abs=0.05)
    # The spec gave K_c 22.2 and 70.6, tau_I 31.0 and 7.8; the rule gives:
    assert (round(light.kc_lpm_per_k, 1), round(light.ti_s, 1)) == (22.1, 31.2)
    assert (round(full.kc_lpm_per_k, 1), round(full.ti_s, 1)) == (69.8, 7.9)
    assert light.kc_lpm_per_k == pytest.approx(22.2, rel=0.01)
    assert full.kc_lpm_per_k == pytest.approx(70.6, rel=0.02)


def test_the_gain_is_the_slope_of_the_steady_rise():
    """k = d(Q/cF)/dF, checked by a finite difference."""
    c = T.DEFAULT.w_per_lpm_k
    for q, f in T.TWIN_STEPS:
        slope = (q / (c * (f + 0.01)) - q / (c * (f - 0.01))) / 0.02
        assert -slope == pytest.approx(T.simc(q, f).gain_k_per_lpm, rel=1e-6)


# --- the main table ----------------------------------------------------------------


def test_every_strategy_agrees_with_the_independent_tool():
    for other in NUM["main"]:
        close(RUNS[other["strategy"]], other)


def test_the_main_table_s_figures_and_the_spec_s_beside_them():
    got = {s: (round(r.peak_rise_k, 2), round(r.seconds_above_limit, 1)) for s, r in RUNS.items()}
    assert got == {
        T.HOLD: (44.23, 284.8),
        T.PI_LIGHT: (18.81, 19.1),
        T.PI_FULL: (17.22, 6.9),
        T.FEEDFORWARD: (12.31, 0.0),
        T.FULL: (10.08, 0.0),
    }
    # The spec: 18.34 K / 18.5 s, 16.70 K / 5.6 s, 12.27 K / 0 s. The two PI
    # figures differ for a known reason: see
    # test_the_spec_s_figures_come_from_its_delay_rule.
    assert RUNS[T.FEEDFORWARD].peak_rise_k == pytest.approx(12.27, abs=0.05)
    assert RUNS[T.HOLD].heads_for_k == pytest.approx(44.2, abs=0.05)
    assert round(RUNS[T.PI_LIGHT].settle_seconds, 1) == 175.4      # spec: 172.9
    assert round(RUNS[T.PI_FULL].settle_seconds, 1) == 30.1        # spec: 28.3
    assert round(RUNS[T.FEEDFORWARD].settle_seconds, 1) == 11.2    # spec: 10.9
    assert RUNS[T.HOLD].settle_seconds is None


def test_the_spec_s_figures_come_from_its_delay_rule():
    """The spec reads the sensor 60 V_p / F(now) seconds back and clamps the
    integrator. The tool run that way lands on the spec's own numbers, so the
    half kelvin is the delay rule, not an error in either implementation."""
    spec = {("full", T.PI_LIGHT): (18.34, 172.9), ("full", T.PI_FULL): (16.70, 28.3),
            ("light", T.PI_LIGHT): (10.76, 28.8), ("light", T.PI_FULL): (13.24, None)}
    assert {(r["case"], r["strategy"]) for r in NUM["scratch"]} == set(spec)
    for r in NUM["scratch"]:
        peak, settle = spec[r["case"], r["strategy"]]
        assert r["peak"] == pytest.approx(peak, abs=0.02)
        assert (r["settle"] is None) == (settle is None)
        if settle is not None:
            assert r["settle"] == pytest.approx(settle, rel=0.02)
    # Plug flow is later than that rule while the flow rises, so it peaks higher.
    full = {r["strategy"]: r["peak"] for r in NUM["scratch"] if r["case"] == "full"}
    for strategy, peak in full.items():
        assert 0.4 < RUNS[strategy].peak_rise_k - peak < 0.6


@pytest.mark.parametrize("strategy,kw", [
    (T.PI_LIGHT, {}), (T.PI_FULL, {}), (T.FEEDFORWARD, {}), (T.PI_FULL, {"q1": 75_000.0}),
])
def test_both_implementations_converge_on_one_answer(strategy, kw, monkeypatch):
    """The pinned figures are not an artefact of a step size: refining either
    implementation closes the gap between them."""
    # The big step peaks in the first minute; the ringing builds for longer.
    duration = 300.0 if kw else 60.0
    k = T.DEFAULT._replace(duration_s=duration)
    monkeypatch.setitem(TOOL.TWIN, "duration_s", duration)
    served = T.simulate_step(strategy, k=k, **kw).peak_rise_k
    monkeypatch.setattr(T, "DT_S", 0.001)
    monkeypatch.setattr(T, "SAMPLE_EVERY", 1000)
    fine = T.simulate_step(strategy, k=k, **kw).peak_rise_k
    other = TOOL.run(strategy, dt=0.0005, **kw)["peak"]
    assert fine == pytest.approx(other, abs=0.001)
    assert abs(served - fine) < PEAK_TOL_K


def test_the_headline_ordering():
    peaks = [RUNS[s].peak_rise_k for s in (T.FULL, T.FEEDFORWARD, T.PI_FULL, T.PI_LIGHT, T.HOLD)]
    assert peaks == sorted(peaks)
    limit = T.DEFAULT.limit_k
    assert RUNS[T.FEEDFORWARD].peak_rise_k < limit < RUNS[T.PI_FULL].peak_rise_k
    assert RUNS[T.FEEDFORWARD].seconds_above_limit == RUNS[T.FULL].seconds_above_limit == 0


def test_pump_power_before_the_step_follows_the_cube_of_flow():
    assert 1 / RUNS[T.HOLD].pump_power_ratio_before == pytest.approx((395 / 90) ** 3)
    assert round(1 / RUNS[T.HOLD].pump_power_ratio_before, 1) == 84.5     # spec: "1/85"
    assert round(1 / RUNS[T.FEEDFORWARD].pump_power_ratio_before, 1) == 83.2
    assert RUNS[T.FULL].pump_power_ratio_before == 1.0


# --- conservation and the hand checks ---------------------------------------------


@pytest.mark.parametrize("strategy", T.STRATEGIES)
def test_energy_is_conserved_over_the_run(strategy):
    """Heat in = heat carried away + heat stored in the lump, to far better
    than the spec's 0.1 %. The heat carried away is summed by the trapezoid
    rule, not derived from the update, so this is a real check."""
    assert abs(RUNS[strategy].energy_residual) < 1e-6
    assert abs(next(r for r in NUM["main"] if r["strategy"] == strategy)["energyResidual"]) < 1e-3


def test_held_flow_follows_the_closed_form():
    k = T.DEFAULT
    after = k.step_at_s + k.ramp_s
    for s in RUNS[T.HOLD].samples:
        if s.t >= after:
            assert s.rise_k == pytest.approx(T.held_flow_rise(s.t - after), abs=1e-5)
    assert T.held_flow_rise(1e6) == pytest.approx(RUNS[T.HOLD].heads_for_k)


def test_no_feedback_tuning_acts_before_the_dead_time_is_over():
    """Until warm coolant reaches the sensor the two PI runs are the same
    run, whatever their gains, and the rise has already reached the limit."""
    k = T.DEFAULT
    dead = 60.0 * k.pipe_litres / RUNS[T.PI_LIGHT].flow_before_lpm
    light, full = RUNS[T.PI_LIGHT].samples, RUNS[T.PI_FULL].samples
    for a, b in zip(light, full):
        if a.t <= k.step_at_s + dead:
            assert a.measured_rise_k == pytest.approx(k.set_point_k, abs=1e-9)
            assert (a.rise_k, a.flow_lpm) == pytest.approx((b.rise_k, b.flow_lpm), abs=1e-9)
    # The tool probes the rise at that instant at full resolution: 15.05 K.
    at_dead = next(r for r in NUM["main"] if r["strategy"] == T.PI_LIGHT)["riseAtDeadTime"]
    assert k.limit_k <= at_dead < k.limit_k + 0.1
    line, exact = T.dead_time_growth_k()
    assert (round(line, 2), round(exact, 2)) == (6.03, 5.53)      # spec: "about 6.0 K"
    assert exact < line
    assert line == pytest.approx(NUM["checks"]["deadTimeGrowthLinear"], rel=1e-3)
    assert exact == pytest.approx(NUM["checks"]["deadTimeGrowthExact"], rel=1e-3)


def test_feedforward_overshoot_is_under_the_pump_lag_bound():
    bound = T.feedforward_lag_bound_k()
    assert round(bound, 2) == 2.26                               # spec: "about 2.3 K"
    bare = T.simulate_step(T.FEEDFORWARD, tel_delay_s=0.0, trim=False)
    over = bare.peak_rise_k - T.DEFAULT.set_point_k
    assert 0 < over < bound
    assert round(over, 2) == 1.49
    assert bare.peak_rise_k == pytest.approx(NUM["checks"]["ffNoTrimNoDelayPeak"], abs=0.02)
    # A slower pump can only make it worse.
    slow = T.simulate_step(T.FEEDFORWARD, tel_delay_s=0.0, trim=False,
                           k=T.DEFAULT._replace(pump_lag_s=4.0))
    assert slow.peak_rise_k > bare.peak_rise_k


# --- telemetry delay, light load, sensitivity --------------------------------------


def test_the_peak_grows_with_telemetry_delay_and_crosses_between_two_and_five_seconds():
    runs = [T.simulate_step(T.FEEDFORWARD, tel_delay_s=d) for d in T.TELEMETRY_DELAYS_S]
    for run, other in zip(runs, NUM["sweep"]):
        close(run, other)
    peaks = [round(r.peak_rise_k, 2) for r in runs]
    assert peaks == sorted(peaks) == [11.55, 11.88, 12.31, 13.18, 15.79]
    # Spec: 11.53 at 0.1 s, 12.27 at 1 s, 15.73 with 3.4 s above at 5 s.
    assert [r.seconds_above_limit > 0 for r in runs] == [False, False, False, False, True]
    assert round(runs[-1].seconds_above_limit, 1) == 3.6


def test_full_load_gains_ring_at_light_load():
    light = T.CASES[T.CASE_LIGHT]
    runs = {s: T.simulate_step(s, q1=light) for s in (T.PI_LIGHT, T.PI_FULL, T.FEEDFORWARD)}
    for other in NUM["light"]:
        close(runs[other["strategy"]], other)
    assert round(runs[T.PI_LIGHT].peak_rise_k, 2) == 10.77      # spec: 10.76
    assert round(runs[T.PI_LIGHT].settle_seconds, 1) == 29.3    # spec: 28.8
    assert round(runs[T.PI_FULL].peak_rise_k, 2) == 12.83       # spec: 13.24
    assert runs[T.PI_FULL].settle_seconds is None               # spec: not settled at 290 s
    # Ringing, not drift: the flow reverses direction many times.
    flows = [s.flow_lpm for s in runs[T.PI_FULL].samples if s.t > 20]
    turns = sum(
        (b - a) * (c - b) < 0 for a, b, c in zip(flows, flows[1:], flows[2:])
    )
    assert turns >= 10
    assert runs[T.FEEDFORWARD].settle_seconds == 0.0


def test_sensitivity_keeps_the_order_and_feedforward_never_crosses():
    answer = loadstep_response()
    assert len(answer.sensitivity) == len(NUM["sensitivity"]) == 6
    for row, other in zip(answer.sensitivity, NUM["sensitivity"]):
        for mine, theirs in ((row.feedback, "pi"), (row.feedback_full, "piFull"),
                             (row.feedforward, "ff")):
            # 0.005 more than PEAK_TOL_K: the served peak is rounded.
            assert mine.peak_rise_k == pytest.approx(other[theirs]["peak"], abs=PEAK_TOL_K + 0.005)
            assert mine.seconds_above_limit == pytest.approx(other[theirs]["above"], abs=0.1)
        assert row.feedforward.peak_rise_k < T.DEFAULT.limit_k
        # The order of the strategies is what the page says survives.
        full_flow = T.simulate_step(T.FULL, k=T.DEFAULT._replace(**CHANGES[row.id])).peak_rise_k
        assert (full_flow < row.feedforward.peak_rise_k < row.feedback_full.peak_rise_k
                < row.feedback.peak_rise_k)
    # The spec said feedback crosses in four of six; its own table has five
    # peaks over 15 K (C doubled: 14.9). Here it crosses in all six.
    assert answer.feedback_crossings == 6
    assert answer.feedforward_crossings == 0
    # "Whatever its tuning" in the spec's headline does not survive: tuned at
    # full load, feedback stays just under the line in two of the six.
    assert answer.feedback_full_crossings == 4
    assert {r.id for r in answer.sensitivity if not r.feedback_full.seconds_above_limit} == {
        "capacity-double", "pipe-4"}
    assert [r.feedback_full.peak_rise_k for r in answer.sensitivity] == [
        22.18, 14.04, 14.66, 21.61, 16.35, 18.4]
    assert [r.feedback.peak_rise_k for r in answer.sensitivity] == [
        24.14, 15.14, 15.92, 23.34, 17.69, 20.29]
    assert [r.feedforward.peak_rise_k for r in answer.sensitivity] == [
        13.97, 11.28, 12.24, 12.32, 11.46, 13.5]


# --- the document and the served answers -------------------------------------------


def test_the_document_s_tables_are_the_tool_s_output():
    assert TOOL.main(["--check"]) == 0, "python3 tools/ir7000_step_tables.py --write"


def test_the_endpoint_serves_a_sample_a_second_and_the_summary():
    body = CLIENT.get("/api/transient").json()
    assert (body["strategy"], body["case"], body["telemetryDelayS"]) == ("feedforward", "full", 1.0)
    assert len(body["samples"]) == 301
    assert body["samples"][0] == {
        "t": 0.0, "heatWatts": 60000.0, "flowLpm": 90.47, "riseK": 10.0, "measuredRiseK": 10.0}
    assert body["summary"]["peakRiseK"] == 12.31
    assert body["limitK"] == 15.0 and body["setPointK"] == 10.0
    held = CLIENT.get("/api/transient?strategy=hold").json()
    assert held["summary"]["settleSeconds"] is None
    assert held["samples"][0]["flowLpm"] == held["samples"][-1]["flowLpm"] == 90.0


def test_unknown_choices_are_404s():
    assert CLIENT.get("/api/transient?strategy=bang-bang").status_code == 404
    assert CLIENT.get("/api/transient?case=huge").status_code == 404
    assert CLIENT.get("/api/transient?telemetryDelay=3").status_code == 404
    for strategy in T.STRATEGIES:
        for case in T.CASES:
            assert CLIENT.get(f"/api/transient?strategy={strategy}&case={case}").status_code == 200


def test_every_constant_says_where_it_came_from():
    body = CLIENT.get("/api/loadstep").json()
    origins = {c["id"]: c["origin"] for c in body["constants"]}
    assert origins["coolant"] == "table"
    assert {origins[i] for i in ("load-before", "load-after", "flow-before", "flow-full")} == {"twin"}
    for cid in ("hot-volume", "copper", "capacity", "pipe", "pump-lag", "flow-min",
                "flow-max", "set-point", "limit", "ramp"):
        assert origins[cid] == "estimate", cid
    assert [s["strategy"] for s in body["comparison"]] == list(T.STRATEGIES)
    assert [s["id"] for s in body["pageCopy"]["strategies"]] == list(T.STRATEGIES)


def test_the_copy_reads_at_five_levels_and_never_claims_dell_s_controller():
    seen = set()
    for level in (1, 2, 3, 4, 5):
        body = CLIENT.get(f"/api/loadstep?level={level}").json()
        copy = body["pageCopy"]
        seen.add(copy["intro"])
        assert "Dell" in copy["caveat"] and "estimate" in copy["caveat"].lower()
        # Numbers do not move with the level.
        assert body["comparison"] == CLIENT.get("/api/loadstep").json()["comparison"]
    assert len(seen) == 5
    assert COPY.intro == CLIENT.get("/api/loadstep?level=3").json()["pageCopy"]["intro"]


def test_the_bring_up_trace_is_untouched():
    """The new routes add nothing to the thermal answer."""
    body = CLIENT.get("/api/thermal").json()
    assert set(body) == {"trace", "viz", "pageCopy"}
    assert [s["flowLpm"] for s in body["trace"] if s["itLoadWatts"]] == [90, 225, 395]
