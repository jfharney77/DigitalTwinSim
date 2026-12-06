"""The predictive-failure scenario (DCI-004): wear, noise, the trend detector,
the trace built from them, and the branch with no prediction.

Three kinds of check. The model against hand calculations and limiting cases
(``MODEL.md`` shows the same arithmetic). The scenario's invariants over the
whole trace. And a seed sweep that measures how often the detector is right,
with the definitions of a detection and a false alarm written down in
``prognostics.sweep``.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import engine as engine_module
from app import predictive as predictive_module
from app import prognostics as P
from app.anatomy import ANATOMY
from app.engine import SCENARIO_IDS, simulate_scenario
from app.leveling import variant_for
from app.main import app
from app.predictive import PHASES, prognosis, simulate_predictive_failure
from app.scenarios import SCENARIOS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

SCENARIO = "predictive-failure"
PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY)
SWEEP_SEEDS = range(250)


@pytest.fixture(scope="module")
def trace():
    return simulate_predictive_failure()


@pytest.fixture(scope="module")
def on():
    return P.run_server(prediction=True)


@pytest.fixture(scope="module")
def off():
    return P.run_server(prediction=False)


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


# --- the shared invariants, determinism, purity ----------------------------------


def test_trace_invariants(trace):
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(simulate_predictive_failure)
    assert [s.model_dump() for s in simulate_scenario(SCENARIO)] == [
        s.model_dump() for s in trace
    ]


def test_the_new_modules_are_as_pure_as_the_engine():
    for module in (engine_module, predictive_module, P):
        assert_engine_is_pure(module, also_ban=("math", "datetime", "secrets", "numpy"))


def test_same_seed_same_trace_and_another_seed_another_noise():
    a = simulate_predictive_failure(7)
    b = simulate_predictive_failure(7)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    c = simulate_predictive_failure(8)
    assert [s.health.fan.reading for s in a if s.day == 5] != [
        s.health.fan.reading for s in c if s.day == 5
    ]


def test_every_sweep_seed_plays_a_valid_trace():
    """The narrative is written for one order of events. Every seed the sweep
    uses produces it, and the invariants hold on each."""
    for seed in range(0, 250, 5):
        t = simulate_predictive_failure(seed)
        assert_trace_invariants(t, PROFILE)
        assert all(s.host_powered for s in t), seed


# --- the model against hand calculations ------------------------------------------


def test_fan_torque_balance_by_hand():
    # S = (1 + 0.05) / (1 - 0.8) = 5.25; phi_c = 5.25 (1 - 0.8 x 0.75) - 0.75^2
    assert P._fan_stall_ratio() == pytest.approx(5.25)
    assert P.fan_drag_from_speed(0.75) == pytest.approx(1.5375)
    assert P.fan_speed_ratio(0.0) == pytest.approx(1.0)
    assert P.fan_speed_ratio(1.0) == pytest.approx(0.75)
    # w = 0.5: phi = 0.05 + 1.4875 x 0.5 = 0.79375
    # u = (-4.2 + sqrt(4.2^2 + 4 (5.25 - 0.79375))) / 2 = (-4.2 + sqrt(35.465)) / 2
    assert P.fan_speed_ratio(0.5) == pytest.approx((-4.2 + math.sqrt(35.465)) / 2)
    assert P.fan_speed_ratio(0.5) == pytest.approx(0.8776, abs=1e-4)
    for w in (0.0, 0.1, 0.5, 0.9, 1.0):
        assert P.fan_wear_from_speed(P.fan_speed_ratio(w)) == pytest.approx(w, abs=1e-12)


def test_fan_speed_only_falls_as_wear_rises():
    speeds = [P.fan_speed_ratio(i / 100) for i in range(101)]
    assert all(a > b for a, b in zip(speeds, speeds[1:]))


def test_power_supply_by_hand():
    # DC: 1240 W + 6 fans x 15 W x 0.6^3 = 1240 + 19.44
    dc = P.nominal_dc_w()
    assert dc == pytest.approx(1259.44)
    share = dc / 2
    # eta0: between (0.5, 0.96) and (1.0, 0.91) at 629.72 / 1100 = 0.57247
    eta0 = 0.96 - (share / 1100 - 0.5) / 0.5 * 0.05
    assert P.psu_efficiency(share / 1100) == pytest.approx(eta0)
    assert eta0 == pytest.approx(0.952753, abs=1e-6)
    # Capacitor ripple current of a full-wave rectified sinusoid.
    k = math.sqrt(math.pi**2 / 8 - 1)
    assert P.C("psu_ripple_current_factor") == pytest.approx(k, abs=5e-5)
    # (0.4834 x 629.72 / 12)^2 x 0.0015 ohm x (3 - 1) = 1.93 W
    loss = (0.4834 * share / 12) ** 2 * 0.0015 * 2
    assert P.psu_extra_loss_at_failure(share) == pytest.approx(loss)
    assert loss == pytest.approx(1.9305, abs=1e-3)
    eta_end = share / (share / eta0 + loss)
    assert P.psu_worn_efficiency(1.0, share) == pytest.approx(eta_end)
    # A fraction of a percentage point, as the spec asks: about 0.28.
    assert 0.2 < (eta0 - eta_end) * 100 < 0.35
    for w in (0.0, 0.3, 1.0):
        assert P.psu_wear_from_efficiency(
            P.psu_worn_efficiency(w, share), share
        ) == pytest.approx(w, abs=1e-9)
    assert P.psu_ripple_mv(0.0) == 40 and P.psu_ripple_mv(1.0) == P.C("psu_ripple_limit_mv")
    assert P.psu_internal_c(1.0, share) == pytest.approx(45 + 8 * loss)


def test_copied_psu_curve_matches_the_thermal_twin_points():
    """The Titanium minimums the R760 thermal twin uses, point for point."""
    for load, eff in ((0.10, 0.90), (0.20, 0.94), (0.50, 0.96), (1.00, 0.91)):
        assert P.psu_efficiency(load) == pytest.approx(eff)
    assert P.psu_efficiency(0.35) == pytest.approx(0.95)


def test_wear_law_limits():
    spec = P.WearSpec(onset=8, duration=32)
    assert P.wear_fraction(0, spec, 3) == 0 and P.wear_fraction(8, spec, 3) == 0
    assert P.wear_fraction(24, spec, 3) == pytest.approx(0.125)  # half way, cubed
    assert P.wear_fraction(40, spec, 3) == pytest.approx(1.0)
    assert P.wear_fraction(1000, P.HEALTHY, 3) == 0
    # The knee: the last quarter of the life carries more than half the wear.
    assert 1 - P.wear_fraction(32, spec, 3) > 0.5


def test_least_squares_by_hand():
    slope, intercept = P.least_squares([0, 1, 2, 3, 4], [1, 3, 5, 7, 9])
    assert slope == pytest.approx(2) and intercept == pytest.approx(1)
    # Three points off a line: x 0,1,2 y 0,1,1 -> slope 1/2, intercept 1/6.
    slope, intercept = P.least_squares([0, 1, 2], [0, 1, 1])
    assert slope == pytest.approx(0.5) and intercept == pytest.approx(1 / 6)


def test_seeded_noise_is_deterministic_centred_and_unit_variance():
    a = P.gaussians(11, 1, 6000)
    assert a == P.gaussians(11, 1, 6000)
    assert a != P.gaussians(12, 1, 6000) and a != P.gaussians(11, 2, 6000)
    mean = sum(a) / len(a)
    var = sum((x - mean) ** 2 for x in a) / len(a)
    assert abs(mean) < 0.05 and abs(var - 1) < 0.06
    assert max(abs(x) for x in a) <= 6
    u = P.uniforms(3, 1, 6000)
    assert all(0 <= x < 1 for x in u) and abs(sum(u) / len(u) - 0.5) < 0.02


def test_every_constant_has_a_unit_and_a_source():
    for name, c in P.CONSTANTS.items():
        assert c.unit.strip(), name
        assert c.source.startswith(("estimate", "copied from", "derived", "https://")), name
        assert len(c.source) > 20, name


# --- limiting cases of the detector --------------------------------------------------


@pytest.mark.parametrize("kind,spec", [("fan", P.FAN_WEAR), ("psu", P.PSU_WEAR)])
def test_with_noise_off_the_projection_is_the_exact_crossing_day(kind, spec):
    run = P.run_part(kind, spec, seed=1, noise=False)
    fits = [d.fit for d in run.days if d.fit is not None]
    assert len(fits) > 10
    for fit in fits:
        assert fit.projected_day == pytest.approx(spec.failure_day, abs=1e-6)
    # The rule first holds on the day the crossing is seven days out, and the
    # alert needs it to hold twice.
    first = math.ceil(spec.failure_day - P.C("horizon_days"))
    assert run.alert_day == first + P.C("persist_days") - 1
    assert run.alert_fit.projected_day == pytest.approx(spec.failure_day, abs=1e-6)


@pytest.mark.parametrize("kind", ["fan", "psu"])
def test_a_flat_signal_never_alerts(kind):
    quiet = P.run_part(kind, P.HEALTHY, seed=1, noise=False)
    assert quiet.alert_day is None
    assert all(d.fit is None for d in quiet.days)
    for seed in range(40):
        noisy = P.run_part(kind, P.HEALTHY, seed=seed)
        assert noisy.alert_day is None, seed


def test_a_straight_ramp_is_projected_exactly():
    """The detector alone, on a wear index that is a straight line by
    construction: w = (d / 50) ^ beta crosses 1 on day 50."""
    for beta in (1.0, 2.0, 3.0):
        history = [(float(d), (d / 50) ** beta) for d in range(1, 31)]
        fit = P.trend(history, 30.0, beta, 0.0)
        assert fit.projected_day == pytest.approx(50, abs=1e-9)
        assert fit.days_to_limit == pytest.approx(20, abs=1e-9)
        assert not P.rule_met(fit)
    assert P.rule_met(P.trend([(float(d), d / 50) for d in range(34, 44)], 43.0, 1.0, 0.0))


def test_a_falling_or_too_short_history_gives_no_fit():
    falling = [(float(d), 0.9 - d / 100) for d in range(10)]
    assert P.trend(falling, 9.0, 1.0, 0.0) is None
    assert P.trend([(0.0, 0.2), (1.0, 0.3)], 1.0, 1.0, 0.0) is None
    # Readings inside the deadband are not used.
    inside = [(float(d), 0.02) for d in range(10)]
    assert P.trend(inside, 9.0, 1.0, 0.01) is None


# --- the scenario's invariants ------------------------------------------------------


def test_the_predictive_branch_never_reaches_the_hard_failure_state(trace, on):
    assert on.fan.failed_day is None and on.psu.failed_day is None
    assert on.outage_day is None
    for s in trace:
        assert s.host_powered is True and s.health.host_powered is True
        assert s.health.fan.status != "failed" and s.health.psu.status != "failed"
        assert s.health.alive_fans == 6 and s.health.alive_psus == 2
        assert s.health.fan.reading > prognosis().fan.limit_value
        assert s.health.psu.reading > prognosis().psu.limit_value


def test_every_alert_precedes_the_projected_and_the_real_failure(on, off):
    for with_trend, without, spec in (
        (on.fan, off.fan, P.FAN_WEAR),
        (on.psu, off.psu, P.PSU_WEAR),
    ):
        assert with_trend.alert_day is not None
        assert with_trend.alert_day < with_trend.alert_fit.projected_day
        assert with_trend.alert_fit.days_to_limit <= P.C("horizon_days")
        assert without.failed_day == math.ceil(spec.failure_day)
        assert with_trend.alert_day + 3 <= without.failed_day
        assert with_trend.alert_day < with_trend.swap_day < without.failed_day


def test_the_branch_without_prediction_reaches_the_hard_failure(trace, off):
    assert off.fan.alert_day is None and off.psu.alert_day is None
    assert off.fan.failed_day == 40 and off.psu.failed_day == 54
    assert off.outage_day == 54
    last = trace[-1].counterfactual
    assert last.host_powered is False and last.host_dc_watts == 0
    assert last.fan.status == "failed" and last.psu.status == "failed"
    powered = [s.counterfactual.host_powered for s in trace]
    assert powered == sorted(powered, reverse=True), "the host came back by itself"


def test_the_two_branches_read_the_same_until_the_first_swap(trace, on):
    for s in trace:
        if s.day < on.fan.alert_day:
            a, b = s.health, s.counterfactual
            assert a.fan.reading == b.fan.reading and a.psu.reading == b.psu.reading
            assert a.exhaust_celsius == b.exhaust_celsius


def test_a_swap_returns_the_reading_to_healthy_and_resets_the_history(trace, on):
    p = prognosis()
    for part, facts in (("fan", p.fan), ("psu", p.psu)):
        after = [getattr(s.health, part) for s in trace if s.day >= facts.swap_day]
        assert after[0].status == "replaced" and after[0].trend is None
        for h in after:
            assert abs(h.reading - facts.healthy_value) < 0.02 * facts.healthy_value
            assert h.trend is None


def test_trend_lines_end_on_the_limit_they_project(trace):
    p = prognosis()
    seen = 0
    for s in trace:
        for part, facts in ((s.health.fan, p.fan), (s.health.psu, p.psu)):
            if part.trend and part.projected_limit_day <= s.day + 30:
                seen += 1
                x, y = part.trend[-1]
                assert x == pytest.approx(part.projected_limit_day, abs=0.01)
                assert y == pytest.approx(facts.limit_value, rel=1e-3)
                assert part.days_to_limit == pytest.approx(
                    part.projected_limit_day - s.day, abs=0.011
                )
    assert seen > 10


def test_fan_loss_physics_is_the_thermal_twins(off):
    """After the seizure five fans move the air six moved: 6/5 of the duty,
    (6/5)^3 x 5/6 = 1.44 times the fan power, the same airflow."""
    before, after = off.days[0], off.days[45]
    assert after.alive_fans == 5 and after.duty_pct == pytest.approx(72)
    assert after.fan_power_w / before.fan_power_w == pytest.approx(1.44)
    assert after.airflow_cfm == pytest.approx(before.airflow_cfm)
    assert before.airflow_cfm == pytest.approx(22 * 6 * 0.6)
    assert P.duty_after_fan_loss(90, 5) == 100, "duty saturates"


def test_heat_and_power_balance_on_every_powered_day(on, off):
    for run in (on, off):
        for d in run.days:
            if not d.host_powered:
                assert d.dc_w == 0 and d.ac_w == 0 and d.exhaust_c == 22
                continue
            assert d.dc_w == pytest.approx(1240 + d.fan_power_w)
            m_dot = d.airflow_cfm * 0.000472 * 1.2
            assert d.exhaust_c == pytest.approx(22 + d.dc_w / (m_dot * 1005))
            # The wall supplies the load and the conversion loss, no less.
            eff = d.dc_w / d.ac_w
            assert 0.94 < eff < 0.953
            # A sagging fan moves less air, so the exhaust is never cooler
            # than on day 0 while six fans turn at the same duty.
            if d.alive_fans == 6:
                assert d.exhaust_c >= run.days[0].exhaust_c - 1e-9


def test_the_outage_is_an_overcurrent_trip(off):
    """One supply cannot carry this load: above 1.05 x 1100 W, as in the
    thermal twin's rule. That is why the second failure is an outage."""
    assert P.nominal_dc_w() > P.C("psu_trip_fraction") * P.C("psu_capacity_w")
    day_before = off.days[off.outage_day - 1]
    assert day_before.host_powered and day_before.alive_psus == 2


# --- the seed sweep ---------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["fan", "psu"])
def test_seed_sweep_detection_lead_time_and_false_alarms(kind):
    """At least 95% of failing parts are caught three or more days ahead, and
    fewer than 5% of parts that will not fail get an alert. A false alarm is
    an alert on day d for a part whose true failure is later than d + 14 days
    or never comes; a failing part alerted that early is counted too."""
    r = P.sweep(SWEEP_SEEDS, kind)
    assert r.failing == len(SWEEP_SEEDS) and r.non_failing == 2 * len(SWEEP_SEEDS)
    detection = r.detected / r.failing
    false_rate = r.false_alarms / r.non_failing
    premature_rate = r.premature / r.failing
    print(
        f"\n{kind}: detected {r.detected}/{r.failing} = {detection:.1%} with lead >= 3 days "
        f"(lead min {min(r.lead_days):.2f}, mean {sum(r.lead_days) / len(r.lead_days):.2f}, "
        f"max {max(r.lead_days):.2f} days); missed {r.missed}; "
        f"false alarms {r.false_alarms}/{r.non_failing} = {false_rate:.1%}; "
        f"premature {r.premature}/{r.failing} = {premature_rate:.1%}"
    )
    assert detection >= 0.95
    assert min(r.lead_days) >= 3
    assert false_rate < 0.05
    assert premature_rate < 0.05


def test_the_sweep_population_is_what_it_claims():
    for seed in SWEEP_SEEDS:
        for kind in ("fan", "psu"):
            specs = P.sweep_specs(seed, kind)
            assert specs["failing"].failure_day < P.N_DAYS - 1
            assert specs["flat"].onset is None
            assert specs["slow"].failure_day > P.N_DAYS + 2 * P.C("horizon_days")


# --- prose, sources, the wire -----------------------------------------------------------


def test_every_step_is_leveled_and_free_of_em_dashes(trace):
    for s in trace:
        texts = {level: variant_for(s.description, level) for level in (1, 3, 5)}
        assert len({*texts.values()}) == 3, f"step {s.step}"
        assert len(texts[1]) > len(texts[3]) > len(texts[5]), f"step {s.step}"
        for text in (*texts.values(), s.label, s.log_entry or ""):
            assert "—" not in text and "–" not in text, f"step {s.step}"


def test_the_scenario_cites_dell_and_says_what_is_illustrative():
    assert SCENARIO_IDS[-1] == SCENARIO
    info = next(s for s in SCENARIOS if s.id == SCENARIO)
    assert info.phases == PHASES
    assert len(info.sources) >= 5
    assert all(src.url.startswith("https://www.dell.com/") for src in info.sources)
    assert "Illustrative" in info.basis and "Not found" in info.basis
    assert "MODEL.md" in info.basis
    assert "—" not in info.basis + info.summary + info.intro
    assert "illustrat" in prognosis().basis.lower()


def test_the_route_serves_the_scenario_with_its_prognosis(client):
    r = client.get(f"/api/bringup?scenario={SCENARIO}")
    assert r.status_code == 200
    body = r.json()
    assert_viz(body)
    p = body["prognosis"]
    assert (p["fan"]["alertDay"], p["fan"]["swapDay"], p["fan"]["counterfactualFailureDay"]) == (35, 37, 40)
    assert (p["psu"]["alertDay"], p["psu"]["swapDay"], p["psu"]["counterfactualFailureDay"]) == (49, 51, 54)
    assert p["counterfactualOutageDay"] == 54
    assert p["fan"]["limitValue"] == 7200 and p["fan"]["healthyValue"] == 9600
    states = body["trace"]
    assert len(states) == 65 and states[0]["phase"] == "baseline"
    assert all(s["hostPowered"] is True for s in states)
    assert states[-1]["counterfactual"]["hostPowered"] is False
    novice = client.get(f"/api/bringup?scenario={SCENARIO}&level=1").json()
    assert novice["trace"][0]["description"] != states[0]["description"]
    assert [s["health"] for s in novice["trace"]] == [s["health"] for s in states]
    assert novice["prognosis"] == p


def test_the_other_scenarios_carry_none_of_it(client):
    for query in ("", "?scenario=firmware-update-rollback"):
        body = client.get("/api/bringup" + query).json()
        assert "prognosis" not in body
        for s in body["trace"]:
            assert not {"day", "health", "counterfactual"} & set(s)


def test_the_scenario_is_listed_and_an_unknown_one_is_still_a_404(client):
    listed = client.get("/api/scenarios").json()
    assert [s["id"] for s in listed] == list(SCENARIO_IDS)
    assert listed[2]["name"] == "Predictive failure" and listed[2]["sources"]
    assert client.get("/api/bringup?scenario=predictive").status_code == 404
