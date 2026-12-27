"""DCI-088 in the engine: harmonics behind ``RackConfig.harmonics``.

The engine sums the neutral with real closed forms (triplens add, the rest
scale the fundamental phasor sum); ``twinkit.harmonics.neutral`` does it with
complex numbers, order by order. They must agree on every tick, and the spec's
worked tables must come out of the trace.
"""

from __future__ import annotations

import pytest

import app.presets  # noqa: F401  (registers the Explain prose)
from app.engine import harmonic_profile, simulate
from app.leveling import leveled
from app.models import Scenario
from app.presets import BALANCED, EXPLAINS, GUIDED_SCENARIOS, _loads
from app.validation import validate
from twinkit import harmonics as hx


def run(watts, mode="pf-consistent", duration=10):
    loads = []
    for p, w in zip("ABC", watts):
        while w > 0:
            take = min(2000, w)
            loads.append((f"{p}{len(loads)}", take, p))
            w -= take
    cfg = BALANCED.model_copy(update={"loads": _loads(*loads), "harmonics": mode,
                                      "breaker_amps": 32})
    return simulate(Scenario(config=cfg, duration_s=duration))


def test_off_is_the_default_and_carries_no_new_fields():
    trace, _, _ = simulate(Scenario(config=BALANCED, duration_s=10))
    row = trace[0].model_dump(by_alias=True)
    assert "neutralRmsAmps" not in row and "thdPct" not in row


def test_the_profiles():
    shape, cos1, conflict = harmonic_profile("pf-consistent")
    assert round(hx.thd(shape) * 100, 1) == 20.3 and cos1 == 1.0 and not conflict
    assert abs(hx.true_pf(shape, cos1) - 0.98) < 1e-12
    shape, cos1, conflict = harmonic_profile("class-d-limit")
    assert round(hx.thd(shape) * 100, 1) == 94.7 and cos1 == 1.0 and conflict


# The spec's pf-consistent table: phase watts -> phase amps (unchanged from
# today), today's neutral, the RMS neutral, and its fundamental / 3rd parts.
PF_TABLE = [
    ((700, 600, 700), (3.11, 2.66, 3.11), 0.44, 1.545, 0.435, 1.458),
    ((600, 600, 600), (2.66, 2.66, 2.66), 0.00, 1.334, 0.000, 1.312),
    ((1000, 1000, 1000), (4.44, 4.44, 4.44), 0.00, 2.223, 0.000, 2.187),
    ((2000, 1000, 1000), (8.87, 4.44, 4.44), 4.44, 5.284, 4.348, 2.916),
]


@pytest.mark.parametrize("watts,amps,today,rms,fund,third", PF_TABLE)
def test_the_pf_consistent_table(watts, amps, today, rms, fund, third):
    s = run(watts)[0][0]
    assert (s.phase_a_amps, s.phase_b_amps, s.phase_c_amps) == amps
    assert s.neutral_amps == today
    assert s.neutral_rms_amps == rms
    assert s.neutral_fundamental_amps == fund
    shape, cos1, _ = harmonic_profile("pf-consistent")
    i1 = [w / (230 * cos1) for w in watts]
    per_order = hx.neutral(tuple({h: r * i for h, r in shape.items()} for i in i1))
    assert round(per_order[3], 3) == third


def test_the_class_d_limit_reaches_root_3():
    s = run((600, 600, 600), mode="class-d-limit")[0][0]
    assert s.neutral_rms_amps == 6.221
    assert s.neutral_vs_phase == pytest.approx(1.7316, abs=1e-4)
    assert s.k_factor == 13.73 and s.true_pf == pytest.approx(0.726, abs=5e-4)
    rules = {v.rule_id: v.level for v in validate(Scenario(config=BALANCED.model_copy(
        update={"harmonics": "class-d-limit"})))}
    assert rules["harmonics-pf"] == "warning" and rules["neutral"] == "warning"


@pytest.mark.parametrize("mode", ["pf-consistent", "class-d-limit"])
def test_engine_neutral_is_the_complex_sum_on_every_tick(mode):
    g = next(g for g in GUIDED_SCENARIOS if g.id == "balance-the-phases")
    sc = g.scenario.model_copy(deep=True)
    sc.config = sc.config.model_copy(update={"harmonics": mode})
    trace, _, _ = simulate(sc)
    shape, cos1, _ = harmonic_profile(mode)
    for s in trace:
        watts = (s.phase_a_w, s.phase_b_w, s.phase_c_w)
        spectra = tuple({h: r * w / (230 * cos1) for h, r in shape.items()} for w in watts)
        assert abs(hx.neutral_rms(spectra) - s.neutral_rms_amps) <= 0.0006 + 1e-9
        # Phase amps never move: the breakers see what they always saw.
        assert s.phase_a_amps == round(s.phase_a_w / 225.4, 2)


def test_the_guided_scenario_quotes_its_trace():
    g = next(g for g in GUIDED_SCENARIOS if g.id == "the-neutral-that-should-be-zero")
    s = simulate(g.scenario)[0][-1]
    assert (s.neutral_amps, s.neutral_rms_amps, round(s.neutral_triplen_amps, 2),
            s.thd_pct, s.phase_a_amps) == (0.44, 1.545, 1.48, 20.3, 3.11)
    text = leveled(g, 3).narration[0]
    for quoted in ("0.44 A", "1.545 A", "1.48 A", "20.3%", "3.11 A"):
        assert quoted in text


def test_the_explain_entry_states_the_three_facts_and_the_label():
    entry = next(e for e in EXPLAINS if e.id == "harmonics")
    std = leveled(entry, 3).explanation
    assert "Fact 1" in std and "Fact 2" in std and "Fact 3" in std
    novice = leveled(entry, 1).explanation
    assert "not what any Dell supply draws" in novice
