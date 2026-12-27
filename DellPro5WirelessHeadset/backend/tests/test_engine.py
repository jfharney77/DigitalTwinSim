"""Full-trace invariants for the WL527 pack engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The numbers on a state are computed by the engine from ``pack.py``; every
test here recomputes them from Dell's figures and the stated assumptions
typed out again below, never from the value it is checking.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import pack
from app.anatomy import ANATOMY
from app.engine import LOADS_ALL, figures, simulate
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = ["new", "week", "first-year", "warranty", "faded", "swap", "renewed"]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY, region_fields=("flow_regions",))

# Dell's figures and the twin's assumptions, typed out a second time.
RATED = 750.0
HOURS = {"listen_anc_off_h": 95.0, "listen_anc_on_h": 60.0, "talk_anc_off_h": 55.0, "talk_anc_on_h": 35.0}
WEEK_MAH = 20 * RATED / 35 + 20 * RATED / 60
CYCLES_A_YEAR = WEEK_MAH / RATED * 52
CYCLE_RATE = 0.0004 * CYCLES_A_YEAR
AGE_RATE = 0.025
YEARS_TO_80 = 0.20 / (CYCLE_RATE + AGE_RATE)


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the default life, as a digest. Prose is left
    out so a copy edit does not move it; a change to any figure or lit region
    does."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        rows.append(d)
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "4f294e8e3f58f9c54b89796b0f1e26eab6cfaba114c8eaf7d8fd8639243e2711"


# --- the one idea ---------------------------------------------------------


def test_no_headset_is_replaced_for_a_battery():
    """The hero claim: the pack count moves and the headset count does not."""
    trace = simulate()
    assert all(s.headsets_replaced == 0 for s in trace)
    assert [s.packs_fitted for s in trace] == [1, 1, 1, 1, 1, 1, 1, 2]


def test_the_swap_takes_out_a_pack_at_eighty_percent_and_the_next_step_is_a_new_pack():
    by_phase = {s.phase: s for s in simulate()}
    faded, swap, renewed = by_phase["faded"], by_phase["swap"], by_phase["renewed"]
    assert faded.capacity_pct == pytest.approx(80.0, abs=1e-3)
    assert swap.capacity_mah == faded.capacity_mah
    assert set(swap.active_regions) == {"spare-pack", "pack"} == set(swap.flow_regions)
    assert (renewed.capacity_mah, renewed.cycles_used, renewed.pack_years) == (RATED, 0, 0)
    assert renewed.headset_years > faded.headset_years > 4


def test_the_swap_is_the_longest_step():
    trace = simulate()
    longest = max(trace, key=lambda s: s.cycle_cost)
    assert longest.phase == "swap"
    assert sum(1 for s in trace if s.cycle_cost == longest.cycle_cost) == 1


# --- the ledger -------------------------------------------------------------


def test_the_capacity_ledger_closes_on_every_step():
    for s in simulate():
        assert s.rated_mah == RATED
        assert s.capacity_mah + s.cycle_fade_mah + s.calendar_fade_mah == pytest.approx(RATED, abs=2e-3), s.step
        assert s.capacity_pct == pytest.approx(100 * s.capacity_mah / RATED, abs=1e-3)


def test_each_loss_is_the_assumed_rate_times_the_packs_age():
    for s in simulate():
        years = s.pack_years
        assert s.cycle_fade_mah == pytest.approx(RATED * CYCLE_RATE * years, abs=0.05), s.step
        assert s.calendar_fade_mah == pytest.approx(RATED * AGE_RATE * years, abs=0.05), s.step
        assert s.cycles_used == pytest.approx(CYCLES_A_YEAR * years, abs=0.05), s.step


def test_run_times_are_dells_hours_scaled_by_capacity_left():
    for s in simulate():
        for field, hours in HOURS.items():
            assert getattr(s, field) == pytest.approx(hours * s.capacity_mah / RATED, abs=0.01), (s.step, field)
    first = simulate()[0]
    assert [getattr(first, f) for f in HOURS] == list(HOURS.values())


def test_capacity_only_falls_until_the_swap():
    trace = simulate()
    before = [s.capacity_mah for s in trace if s.phase != "renewed"]
    assert before == sorted(before, reverse=True)
    assert trace[-1].capacity_mah > trace[-2].capacity_mah


# --- the spec's pinned figures, as recomputed ------------------------------------


def test_the_week_is_679_mah_and_about_47_cycles_a_year():
    assert WEEK_MAH == pytest.approx(678.57, abs=0.01)
    assert WEEK_MAH / RATED == pytest.approx(0.905, abs=0.001)
    assert CYCLES_A_YEAR == pytest.approx(47.05, abs=0.01)
    week = next(s for s in simulate() if s.phase == "week")
    assert week.cycles_used == pytest.approx(WEEK_MAH / RATED, abs=0.01)


def test_eighty_percent_comes_at_about_four_and_a_half_years():
    assert YEARS_TO_80 == pytest.approx(4.564, abs=0.001)
    faded = next(s for s in simulate() if s.phase == "faded")
    assert faded.pack_years == pytest.approx(YEARS_TO_80, abs=1e-3)
    assert faded.elapsed_days == pytest.approx(YEARS_TO_80 * 365, abs=0.01)
    assert faded.listen_anc_off_h == pytest.approx(76.0, abs=0.01)
    assert faded.talk_anc_on_h == pytest.approx(28.0, abs=0.01)


def test_age_takes_more_than_cycling_on_every_step_of_the_default_week():
    for s in simulate():
        if s.pack_years > 0:
            assert s.calendar_fade_mah > s.cycle_fade_mah, s.step
    faded = next(s for s in simulate() if s.phase == "faded")
    share = faded.calendar_fade_mah / (faded.calendar_fade_mah + faded.cycle_fade_mah)
    assert share == pytest.approx(0.5705, abs=1e-3)


def test_the_pack_outlives_the_warranty():
    by_phase = {s.phase: s for s in simulate()}
    assert by_phase["warranty"].pack_years == pack.WARRANTY_YEARS == 3
    assert by_phase["warranty"].capacity_pct == pytest.approx(86.854, abs=1e-3)
    assert by_phase["warranty"].in_warranty and not by_phase["faded"].in_warranty
    assert by_phase["faded"].headset_years > pack.WARRANTY_YEARS


# --- the map ----------------------------------------------------------------------


def test_flow_regions_are_lit_and_include_the_pack():
    for s in simulate():
        assert set(s.flow_regions) <= set(s.active_regions), s.step
        assert "pack" in s.flow_regions, s.step


def test_charging_lights_the_port_and_never_the_loads():
    charging = [s for s in simulate() if s.charging]
    assert len(charging) == 1
    assert set(charging[0].flow_regions) == {"usb-c", "pack"}
    assert not set(LOADS_ALL) & set(charging[0].active_regions)


def test_the_spare_pack_is_lit_only_at_the_swap():
    assert [s.phase for s in simulate() if "spare-pack" in s.active_regions] == ["swap"]


# --- whose numbers ---------------------------------------------------------------


def test_every_figure_says_whose_it_is_and_the_estimates_are_marked_assumed():
    by_id = {f.id: f for f in figures()}
    assert {f.basis for f in by_id.values()} == {"dell", "derived", "assumed"}
    for fid in ("capacity", "replaceable", "listen-off", "listen-on", "talk-off", "talk-on",
                "fast-charge", "full-charge", "warranty", "chemistry"):
        assert by_id[fid].basis == "dell", fid
    for fid in ("ma-listen-off", "ma-listen-on", "ma-talk-off", "ma-talk-on"):
        assert by_id[fid].basis == "derived", fid
    for fid in ("week", "week-mah", "cycles", "cycle-fade", "calendar-fade", "end-of-life", "years",
                "hours-at-end"):
        assert by_id[fid].basis == "assumed", fid
    assert by_id["ma-listen-off"].value == "7.9 mA"
    assert by_id["ma-talk-on"].value == "21.4 mA"
    assert by_id["years"].value == "about 4.6"


def test_the_prose_quotes_the_numbers_the_engine_computes():
    by_phase = {}
    for s in simulate():
        by_phase.setdefault(s.phase, s)
    assert "95.6" in by_phase["first-year"].label and "47" in by_phase["first-year"].label
    assert "86.9" in by_phase["warranty"].label
    assert "about 679 mAh" in by_phase["week"].description
    assert "about 215 cycles" in by_phase["faded"].description
    assert "7.9, 13.6, 12.5 and 21.4 mA" in by_phase["new"].description


def test_every_step_that_states_a_fade_says_it_is_an_estimate():
    for s in simulate():
        if s.pack_years >= 1:
            assert any(w in s.description for w in ("estimate", "assum", "twin's")), s.step


def test_the_swap_step_states_no_price_and_no_procedure():
    swap = next(s for s in simulate() if s.phase == "swap")
    assert "Battery Replaceable" in swap.description and "HB727" in swap.description
    assert "no price" in swap.description and "$" not in swap.description
