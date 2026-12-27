"""Trace invariants for the R7715 licence engine, and the domain claims: the
winner changes only at computed crossovers, the most cores win with no
licence, the fastest core wins at the top, and no winner fits the default
heat sink. The catalog item's estimate table is pinned beside the sourced one."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app import engine
from app.anatomy import ANATOMY
from app.engine import (
    ESTIMATE_AXIS,
    ESTIMATE_ID,
    ESTIMATE_PHASES,
    LIQUID_ID,
    SIGNATURE_PHASE,
    STORY_AXIS,
    STORY_ID,
    STORY_PHASES,
    TRACES,
    answer,
    best,
    cost_per_work,
    cost_year,
    crossovers,
    envelope,
    hardware,
    line,
    listed_price,
    per_core_rate,
    simulate,
    work,
)
from app.menu import CPU_BY_ID, LIQUID_COOLING_USD, MENU, STARTING_PRICE_USD
from app.models import Assumptions
from twinkit.testing import TraceProfile, assert_deterministic, assert_engine_is_pure, assert_trace_invariants

STORY = Assumptions()
LIQUID = Assumptions(liquid_over_limit=True)
ESTIMATE = Assumptions(model="cube-root", hardware="flat")
ALL = [STORY, LIQUID, ESTIMATE, Assumptions(model="cube-root"), Assumptions(hardware="flat"),
       Assumptions(years=1), Assumptions(years=7, energy_usd_per_kwh=0.15)]

assumptions = st.builds(
    Assumptions,
    model=st.sampled_from(["amd-clocks", "cube-root"]),
    hardware=st.sampled_from(["dell-listed", "flat"]),
    years=st.integers(1, 10),
    liquid_over_limit=st.booleans(),
    energy_usd_per_kwh=st.floats(0, 0.5),
)
licences = st.floats(0, 50_000)


@pytest.mark.parametrize("scenario,phases", [(STORY_ID, STORY_PHASES), (LIQUID_ID, STORY_PHASES),
                                             (ESTIMATE_ID, ESTIMATE_PHASES)])
def test_trace_invariants(scenario, phases):
    trace = simulate(scenario)
    assert_trace_invariants(trace, TraceProfile(phases=list(phases), anatomy=ANATOMY))
    assert [s.phase for s in trace] == list(phases)


def test_deterministic():
    assert_deterministic(simulate)
    assert_deterministic(lambda: simulate(ESTIMATE_ID))


def test_engine_is_pure():
    assert_engine_is_pure(engine)


def test_unknown_scenario_is_a_key_error():
    with pytest.raises(KeyError):
        simulate("no-such")


# --- the model's arithmetic ----------------------------------------------------

def test_listed_price_is_the_starting_price_plus_the_pages_difference():
    assert listed_price(CPU_BY_ID["9015"]) == STARTING_PRICE_USD == 11_899.01
    assert listed_price(CPU_BY_ID["9845"]) == 18_209.36
    assert listed_price(CPU_BY_ID["9175f"]) == 13_492.86
    assert hardware(CPU_BY_ID["9575f"], LIQUID) == pytest.approx(17_884.09 + LIQUID_COOLING_USD)
    assert hardware(CPU_BY_ID["9015"], LIQUID) == listed_price(CPU_BY_ID["9015"])  # 125 W: no liquid


def test_cost_per_work_from_first_principles():
    """9575F at $2,000: (17,884.09 / 4 + 64 x 2,000) / (64 x 4.5 GHz)."""
    c = CPU_BY_ID["9575f"]
    assert work(c, STORY) == pytest.approx(288.0)
    assert cost_year(c, 2000, STORY) == pytest.approx(17_884.09 / 4 + 128_000)
    assert cost_per_work(c, 2000, STORY) == pytest.approx((17_884.09 / 4 + 128_000) / 288.0)
    assert round(cost_per_work(c, 2000, STORY), 2) == 459.97


def test_cost_per_work_is_the_line():
    for a in ALL:
        for c in MENU:
            i, s = line(c, a)
            for licence in (0, 17.5, 300, 12_345):
                assert cost_per_work(c, licence, a) == pytest.approx(i + s * licence)


def test_the_slope_is_one_over_the_per_core_rate():
    for a in ALL:
        for c in MENU:
            assert line(c, a)[1] == pytest.approx(1 / per_core_rate(c, a))


def test_energy_is_tdp_all_year_and_off_by_default():
    c = CPU_BY_ID["9845"]
    assert engine.energy_year(c, STORY) == 0
    assert engine.energy_year(c, Assumptions(energy_usd_per_kwh=0.10)) == pytest.approx(0.390 * 8760 * 0.10)


# --- the sourced story ---------------------------------------------------------

def test_story_winners_along_the_axis():
    t = simulate()
    assert [s.licence_per_core_year for s in t] == list(STORY_AXIS)
    assert [s.best for s in t] == ["9845", "9845", "9655p", "9655p", "9575f", "9575f", "9575f", "9575f", "9175f"]


def test_story_crossovers_are_computed_and_pinned():
    got = [(c.licence_per_core_year, c.from_id, c.to_id) for c in crossovers(STORY)]
    assert got == [(14.92, "9845", "9655p"), (268.35, "9655p", "9575f"), (12617.1, "9575f", "9175f")]
    # By hand: where two lines meet.
    a, b = CPU_BY_ID["9575f"], CPU_BY_ID["9175f"]
    (ia, sa), (ib, sb) = line(a, STORY), line(b, STORY)
    assert (ib - ia) / (sa - sb) == pytest.approx(12617.1, abs=0.01)


def test_with_liquid_the_same_four_parts_win_a_little_later():
    got = [(c.licence_per_core_year, c.to_id) for c in crossovers(LIQUID)]
    assert got == [(16.99, "9655p"), (277.5, "9575f"), (13512.32, "9175f")]
    assert [s.best for s in simulate(LIQUID_ID)] == [s.best for s in simulate()]


def test_the_9845_wins_with_no_licence_and_an_f_part_at_the_top():
    t = simulate()
    assert t[0].best == "9845" and t[0].best_cost_per_work == 8.75
    assert t[0].fewest_fast_cores_cost_per_work == 46.34
    assert t[-1].best in engine.F_SERIES and t[-1].best == "9175f"


def test_the_licence_is_the_server_at_2000():
    s = next(x for x in simulate() if x.phase == SIGNATURE_PHASE)
    assert s.step == 6 and s.licence_per_core_year == 2000 and s.best == "9575f"
    assert s.licence_year_usd == 128_000 and s.hardware_year_usd == 4471.02
    assert s.cost_year_usd == 132_471.02 and s.licence_share_pct == 96.6
    assert s.label == "$2,000 a core: the licence is 96.6% of the yearly cost"
    assert s.cycle_cost == max(x.cycle_cost for x in simulate())


def test_on_clocks_alone_the_16_core_part_can_never_win_by_more_than_its_clock_edge():
    """The 9175F's line is flatter than the 9575F's by 4.55 / 4.5, and that is all."""
    few, f64 = CPU_BY_ID["9175f"], CPU_BY_ID["9575f"]
    edge = few.all_core_ghz / f64.all_core_ghz - 1
    assert edge == pytest.approx(0.0111, abs=1e-4)
    for licence in (15_000, 50_000, 1e6, 1e9):
        gain = cost_per_work(f64, licence, STORY) / cost_per_work(few, licence, STORY) - 1
        assert 0 < gain < edge
    t = simulate()
    assert t[7].best == "9575f" and t[7].fewest_fast_cores_cost_per_work > t[7].best_cost_per_work


def test_no_winner_at_any_licence_fits_the_default_heat_sink():
    for scenario in TRACES:
        assert not any(s.fits_default_heatsink for s in simulate(scenario)), scenario
    for a in ALL[:3]:
        assert all(cpu.tdp_w > 240 for _, cpu in envelope(a))
    assert {cpu.tdp_w for _, cpu in envelope(STORY)} == {390, 400, 320}


def test_each_step_carries_the_full_eighteen_row_table_with_one_winner():
    for scenario in TRACES:
        for s in simulate(scenario):
            assert [r.id for r in s.table] == [c.id for c in MENU]
            assert [r.id for r in s.table if r.best] == [s.best]
            assert min(r.cost_per_work for r in s.table) == s.best_cost_per_work
            win = next(r for r in s.table if r.best)
            assert round(win.hardware_year_usd + win.licence_year_usd + win.energy_year_usd, 2) == pytest.approx(
                s.cost_year_usd, abs=0.011)
            assert s.watts_per_core == round(s.best_tdp_w / s.best_cores, 2)


def test_only_the_estimate_trace_is_marked_an_estimate():
    assert not any(s.estimate for s in simulate()) and not any(s.estimate for s in simulate(LIQUID_ID))
    assert all(s.estimate for s in simulate(ESTIMATE_ID))
    assert engine.basis(ESTIMATE).estimate and not engine.basis(STORY).estimate
    assert any("cube-root" in e for e in engine.basis(ESTIMATE).estimates)
    assert any("$20,000" in e for e in engine.basis(ESTIMATE).estimates)
    # Even the sourced model says what is the twin's own.
    assert any("not a benchmark" in e for e in engine.basis(STORY).estimates)


# --- the catalog item's estimate, pinned as it was specified -------------------

def test_the_catalog_items_estimate_table_is_reproduced():
    """DCI-322's table: cube-root clocks, $20,000 hardware, four years, 60 W uncore."""
    t = simulate(ESTIMATE_ID)
    assert [s.licence_per_core_year for s in t] == list(ESTIMATE_AXIS) == [0, 60, 100, 130, 190, 550, 1000, 2000, 5000]
    assert [s.best for s in t] == ["9845", "9745", "9655p", "9575f", "9475f", "9175f", "9175f", "9175f", "9175f"]
    got = [(c.licence_per_core_year, c.to_id) for c in crossovers(ESTIMATE)]
    assert got == [(57.54, "9745"), (90.31, "9655p"), (127.87, "9575f"), (180.63, "9475f"), (549.16, "9175f")]
    # "At $2,000 ... about $913 ... against $1,596"; "at no licence ... $24.6 against ... $123.4".
    assert (t[7].fewest_fast_cores_cost_per_work, t[7].most_cores_cost_per_work) == (912.99, 1595.75)
    assert (t[0].most_cores_cost_per_work, t[0].fewest_fast_cores_cost_per_work) == (24.55, 123.38)
    # "9175F (16 c, 320 W, 20 W per core)".
    assert t[5].watts_per_core == 20.0


def test_the_estimate_and_the_sourced_clocks_disagree_about_the_16_core_part():
    """The item's headline, $550, against AMD's clocks and Dell's prices: about $12,600."""
    est = crossovers(ESTIMATE)[-1].licence_per_core_year
    real = crossovers(STORY)[-1].licence_per_core_year
    assert (est, real) == (549.16, 12617.1) and real / est > 20
    few, f64 = CPU_BY_ID["9175f"], CPU_BY_ID["9575f"]
    assert per_core_rate(few, ESTIMATE) / per_core_rate(f64, ESTIMATE) == pytest.approx(1.4516, abs=1e-4)
    assert per_core_rate(few, STORY) / per_core_rate(f64, STORY) == pytest.approx(1.0111, abs=1e-4)


# --- properties ----------------------------------------------------------------

def _brute(licence: float, a: Assumptions) -> float:
    return min((hardware(c, a) / a.years + c.cores * licence + engine.energy_year(c, a))
               / (c.cores * per_core_rate(c, a)) for c in MENU)


@settings(max_examples=150, deadline=None)
@given(a=assumptions, licence=licences)
def test_best_is_the_minimum_of_the_formula_written_out_again(a, licence):
    assert cost_per_work(best(licence, a), licence, a) == pytest.approx(_brute(licence, a))


@settings(max_examples=60, deadline=None)
@given(a=assumptions)
def test_best_changes_only_at_the_computed_crossovers(a):
    env = envelope(a)
    starts = [x for x, _ in env]
    assert starts == sorted(starts) and starts[0] == 0
    # Strictly inside each segment the envelope's part is the winner.
    for (x0, cpu), nxt in zip(env, env[1:] + [(None, None)]):
        x1 = nxt[0] if nxt[0] is not None else max(2 * x0, x0 + 1000.0)
        if x1 - x0 < 1e-6:
            continue
        mid = (x0 + x1) / 2
        assert cost_per_work(cpu, mid, a) == pytest.approx(_brute(mid, a))
    # A dense walk finds no winner the envelope does not name, and no change away from a crossover.
    top = max(starts[-1] * 1.5, 1000.0)
    grid = [top * i / 400 for i in range(401)]
    winners = [best(x, a).id for x in grid]
    named = [cpu.id for _, cpu in env]
    seen = [w for i, w in enumerate(winners) if i == 0 or w != winners[i - 1]]
    assert [w for w in seen if w in named] == seen
    assert seen == [n for n in named if n in seen]


@settings(max_examples=60, deadline=None)
@given(a=assumptions, lo=licences, hi=licences)
def test_the_lower_envelope_never_falls_as_the_licence_rises(a, lo, hi):
    lo, hi = sorted((lo, hi))
    assert _brute(lo, a) <= _brute(hi, a) + 1e-9


@settings(max_examples=60, deadline=None)
@given(a=assumptions)
def test_with_no_licence_the_most_work_per_fixed_dollar_wins(a):
    fixed = lambda c: hardware(c, a) / a.years + engine.energy_year(c, a)  # noqa: E731
    top = max(MENU, key=lambda c: work(c, a) / fixed(c))
    assert cost_per_work(best(0, a), 0, a) == pytest.approx(cost_per_work(top, 0, a))


@settings(max_examples=60, deadline=None)
@given(a=assumptions)
def test_for_a_large_licence_the_highest_per_core_rate_wins(a):
    fastest = max(per_core_rate(c, a) for c in MENU)
    assert per_core_rate(best(1e12, a), a) == pytest.approx(fastest)
    assert per_core_rate(envelope(a)[-1][1], a) == pytest.approx(fastest)


def test_slopes_strictly_fall_along_the_envelope():
    for a in ALL:
        slopes = [line(cpu, a)[1] for _, cpu in envelope(a)]
        assert slopes == sorted(slopes, reverse=True) and len(set(slopes)) == len(slopes)


def test_answer_is_the_table_the_lines_and_the_crossovers_for_any_assumptions():
    a = Assumptions(years=3, energy_usd_per_kwh=0.1)
    got = answer(500, a)
    assert got.best == best(500, a).id == "9575f"
    assert [x.id for x in got.lines if x.on_envelope] == [c.id for c in MENU if c.id in {p.id for _, p in envelope(a)}]
    assert got.crossovers == crossovers(a)
    assert sum(r.best for r in got.table) == 1
    assert all(r.energy_year_usd > 0 for r in got.table)
