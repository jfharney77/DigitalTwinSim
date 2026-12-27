"""DCI-113 in the engine: the two-body breaker behind ``breaker_model``.

``"i2t"`` stays the default and every existing trace is unchanged (the golden
digests and ``test_neutral``'s pins hold that). Under ``"thermal"``: the IEC
60898-1 conventional currents, the live time-to-trip against the simulated
trip, the ``breaker-math`` step, and the pulsing train judged on RMS.
"""

from __future__ import annotations

import pytest

from app.constants import value as C
from app.engine import make_breaker, simulate
from app.leveling import leveled
from app.models import Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS, HEAVY_PHASE, _loads
from app.validation import validate
from twinkit import breaker as brk

VPF = C("phase_voltage_v") * C("power_factor")


def phase_a(multiple: float, preload_pct: float | None = 0.0, duration: int = 3600):
    """Phase A at ``multiple`` x 16 A from t = 0, split over eight slots."""
    w = multiple * 16 * VPF / 8
    cfg = HEAVY_PHASE.model_copy(update={
        "loads": _loads(*[(f"L{i}", w, "A") for i in range(8)]),
        "breaker_model": "thermal", "breaker_preload_pct": preload_pct,
    })
    return simulate(Scenario(config=cfg, duration_s=duration))


def test_the_constants_sit_inside_the_iec_bands():
    b = make_breaker()
    assert C("iec_conventional_non_trip") < b.ultimate < C("iec_conventional_trip")
    assert brk.trip_eta(b, (0.0, 0.0), C("iec_conventional_non_trip")) is None
    hot = brk.step(b, (0.0, 0.0), C("iec_conventional_non_trip"), C("iec_conventional_time_s"))
    for start in ((0.0, 0.0), hot):
        assert brk.trip_eta(b, start, C("iec_conventional_trip")) < C("iec_conventional_time_s")


def test_113_percent_holds_for_an_hour_from_cold():
    trace, _, summary = phase_a(1.13)
    assert summary.tripped_phases == [] and summary.first_trip_s is None
    assert trace[-1].trip_eta_s["A"] is None
    assert round(trace[-1].breaker_theta["A"] * 1.69, 4) == pytest.approx(1.2388, abs=2e-3)


@pytest.mark.parametrize("multiple,preload,expect", [
    (1.45, 0.0, 1341), (1.45, 88.73, 778), (2.0, 0.0, 106), (3.0, 99.0, 9),
])
def test_eta_equals_the_simulated_trip_within_a_tick(multiple, preload, expect):
    trace, _, summary = phase_a(multiple, preload)
    eta0 = trace[0].trip_eta_s["A"]
    assert summary.first_trip_s is not None
    # The ETA on tick 0 is counted after tick 0's step: trip on tick ceil(eta).
    assert abs(summary.first_trip_s - eta0) <= 1.0
    assert abs(summary.first_trip_s - expect) <= 2.0
    # And on every later tick the countdown agrees with the same trip.
    for s in trace[1:summary.first_trip_s]:
        assert abs(s.t + s.trip_eta_s["A"] - summary.first_trip_s) <= 1.0


def test_breaker_math_under_the_thermal_model():
    """89% steady, then 133% at t = 120: the two-body breaker holds about 40
    minutes, where the I2t accumulator trips at t = 197."""
    g = next(g for g in GUIDED_SCENARIOS if g.id == "breaker-math")
    sc = g.scenario.model_copy(deep=True)
    sc.duration_s = 3000
    sc.config = sc.config.model_copy(update={"breaker_model": "thermal"})
    trace, _, summary = simulate(sc)
    assert summary.first_trip_s == 2496          # 120 + 2,376 s
    assert trace[121].trip_eta_s["A"] == pytest.approx(2374.8, abs=0.1)
    _, _, i2t = simulate(g.scenario)
    assert i2t.tripped_phases == ["A"]


def test_pulsing_gpus_mean_against_rms():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "pulsing-gpus")
    trace, log, summary = simulate(g.scenario)
    assert summary.tripped_phases == []
    late = trace[-2]  # the window 1,140 to 1,199 s: 30 s high, 30 s low
    assert (late.mean_amps_60s["A"], late.rms_amps_60s["A"]) == (14.2, 15.16)
    assert summary.mean_over_continuous == ["A"] and summary.rms_over_continuous == ["A"]
    # The orbit's peak, as a fraction of the trip line: the closed form says
    # 0.987 / 1.69 = 0.584; the trace, settled from its preload, is within 0.01.
    peak = max(s.breaker_theta["A"] for s in trace[600:])
    assert peak == pytest.approx(0.987 / 1.69, abs=0.01)
    steady = brk.equilibrium(make_breaker(), 4 * 800 / VPF / 16)
    assert peak > sum(steady) / 1.69 + 0.1
    rule = next(v for v in validate(g.scenario) if v.rule_id == "breaker-rms")
    assert rule.level == "warning" and "89%" in rule.message and "95%" in rule.message
    text = leveled(g, 3).narration[0]
    for quoted in ("14.20 A", "15.16 A", "89%", "95%"):
        assert quoted in text


def test_i2t_is_the_default_and_carries_no_new_fields():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "breaker-math")
    trace, _, summary = simulate(g.scenario)
    assert "breakerTheta" not in trace[0].model_dump(by_alias=True)
    assert "firstTripS" not in summary.model_dump(by_alias=True)
    assert not any(v.rule_id == "breaker-rms" for v in validate(g.scenario))
