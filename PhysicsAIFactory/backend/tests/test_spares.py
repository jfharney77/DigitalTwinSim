"""TI-083: a counted spare pool. Left unset the engine is as it was (the
golden digests and the frontend fixture pin that); set, units are conserved,
spares cost money and watts, and the Poisson arithmetic matches the spec."""

from __future__ import annotations

import pytest

from app import engine
from app.constants import value as C
from app.engine import simulate
from app.main import _run
from app.models import ResilienceBlock, Scenario, SimEvent, SiteEnv, SoftErrorBlock
from app.presets import FACTORY, FRONTIER_LLM, GUIDED_SCENARIOS
from app.spares import expected_short, mean_in_repair, p_more_than, spares_report
from app.validation import validate
from twinkit.testing import assert_engine_is_pure


def _sc(spares: int | None, *, unit: int = 1, repair_h: int = 24, mw: float = 5.0,
        events=(), **res) -> Scenario:
    """The default build with a generous budget, so idle spares never cap it."""
    cfg = FACTORY.model_copy(update={
        "facility": FACTORY.facility.model_copy(update={"mw_budget": mw}),
        "resilience": ResilienceBlock(spare_gpus=spares, spare_unit_gpus=unit,
                                      repair_h=repair_h, **res),
    })
    return Scenario(config=cfg, job=FRONTIER_LLM, duration_h=720, events=list(events))


def test_spares_module_is_pure():
    from app import spares
    assert_engine_is_pure(spares)


def test_the_default_repair_time_is_the_engines():
    assert ResilienceBlock().repair_h == engine.REPAIR_H


def test_unset_is_left_off_the_wire():
    out = _run(Scenario(config=FACTORY, job=FRONTIER_LLM, duration_h=200))
    dumped = out.model_dump(by_alias=True)
    assert "spares" not in dumped
    assert "spareShortfallH" not in dumped["summary"]
    assert "sparesFree" not in dumped["trace"][-1]
    assert set(FACTORY.resilience.model_dump(by_alias=True)) == {
        "checkpointIntervalMin", "restartMin", "gpuMtbfH"}


def test_the_poisson_numbers():
    mean = mean_in_repair(576, 24, 50000)
    assert round(mean, 3) == 0.276
    assert [round(p_more_than(k, mean), 3) for k in (0, 1, 2)] == [0.242, 0.032, 0.003]
    assert expected_short(0, mean) == pytest.approx(mean)
    brute = sum((n - 2) * (p_more_than(n - 1, mean) - p_more_than(n, mean))
                for n in range(3, 30))
    assert expected_short(2, mean) == pytest.approx(brute)


@pytest.mark.parametrize("spares,unit,events", [
    (0, 1, ()),
    (2, 1, ()),
    (8, 4, ()),
    (6, 4, ()),                                    # a remainder that never swaps
    (16, 1, (SimEvent(at_h=300, action="fail-gpus", value=144),)),
    (0, 8, (SimEvent(at_h=80, action="fail-gpus", value=4000),)),   # mid-install
])
def test_units_are_conserved_on_every_tick(spares, unit, events):
    # A short MTBF and a long repair, so failures overlap.
    trace, _, _ = simulate(_sc(spares, unit=unit, repair_h=100, gpu_mtbf_h=2000,
                               events=events))
    for s in trace:
        assert s.spares_free >= 0 and s.gpus_in_repair >= 0, s.t_h
        assert s.gpus_online + s.gpus_in_repair + s.spares_free == s.gpus_installed + spares, s.t_h


def test_a_large_pool_makes_todays_tokens_and_none_makes_fewer():
    today = simulate(_sc(None))[2]
    large = simulate(_sc(72))[2]
    none = simulate(_sc(0))[2]
    assert large.tokens_total_b == today.tokens_total_b
    assert large.spare_shortfall_h == 0
    assert none.tokens_total_b < today.tokens_total_b
    assert none.spare_shortfall_h > 0
    assert none.failures == today.failures


def test_one_spare_covers_evenly_spaced_failures():
    """576 GPUs at 50,000 h fail every 86.8 h and repair in 24 h: the trace
    never has two in repair, unlike the Poisson picture."""
    trace, log, summary = simulate(_sc(1))
    assert max(s.gpus_in_repair for s in trace) == 1
    assert summary.spare_shortfall_h == 0
    assert any("spare swapped in" in e.message for e in log)


def test_spares_cost_capex_and_idle_watts():
    today, _, _ = simulate(_sc(None))
    with_72, _, _ = simulate(_sc(72))
    cfg = _sc(72).config
    peak = cfg.compute.gpu_peak_w
    idle_mw = 72 * C("gpu_idle_fraction") * peak / 1e6
    hour = 400   # training, no unit in repair in either run
    assert with_72[hour].spares_free == 72
    assert with_72[hour].gpu_mw - today[hour].gpu_mw == pytest.approx(idle_mw, abs=2e-4)
    s = with_72[hour]
    assert s.gpu_mw + s.fabric_mw + s.storage_mw + s.other_mw == pytest.approx(s.it_mw, abs=3e-4)
    assert s.facility_mw == pytest.approx(s.it_mw * s.pue, abs=3e-4)
    # 72 spares are a ninth rack's worth of capex: cost so far, less energy.
    def capex_usd(trace) -> float:
        return trace[hour].cost_usd_m * 1e6 - sum(
            x.facility_mw * 1000 * cfg.costs.usd_per_kwh for x in trace[:hour + 1])

    assert capex_usd(with_72) / capex_usd(today) == pytest.approx(9 / 8, rel=0.002)


def test_idle_spares_count_against_the_budget():
    # A budget today's build just fits in; 72 idling spares do not.
    budget = round(max(s.facility_mw for s in simulate(_sc(None))[0]) + 0.005, 3)
    assert not any(s.power_capped for s in simulate(_sc(None, mw=budget))[0])
    trace, _, _ = simulate(_sc(72, mw=budget))
    assert any(s.power_capped for s in trace)
    assert all(s.facility_mw <= budget + 1e-4 for s in trace)


def test_a_soft_error_crash_takes_no_spare():
    soft = SoftErrorBlock(enabled=True, site=SiteEnv(altitude_m=3094))
    sc = _sc(0)
    sc = sc.model_copy(update={"config": sc.config.model_copy(update={"soft_errors": soft})})
    _, log, summary = simulate(sc)
    pulled = sum("no free spare" in e.message for e in log)
    assert 0 < pulled < summary.failures


def test_the_table():
    r = spares_report(_sc(2))
    assert [x.units for x in r.rows] == [0, 1, 2, 3, 4]
    assert [round(x.p_short, 3) for x in r.rows[:3]] == [0.242, 0.032, 0.003]
    assert r.rows[0].run_shortfall_h > 0
    assert all(x.run_shortfall_h == 0 for x in r.rows[1:])
    # Carrying on short, a spare never pays at these estimates; if the job
    # stops while short, buying stops paying after a few.
    assert r.best_units_continue == 0
    assert 1 <= r.best_units_wait <= 3
    waits = [x.wait_usd_per_mtok for x in r.rows]
    assert waits[0] > waits[1] > min(waits)
    assert spares_report(_sc(None)) is None


def test_a_stranded_remainder_is_warned():
    assert any(v.rule_id == "spares" for v in validate(_sc(6, unit=4)))
    assert not any(v.rule_id == "spares" for v in validate(_sc(8, unit=4)))


def test_default_scenarios_never_count_spares():
    assert all(g.scenario.config.resilience.spare_gpus is None for g in GUIDED_SCENARIOS)
