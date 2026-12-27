"""Full-trace invariants for the R860 feed engine: assert over the whole
simulate() trace, no HTTP layer. Pinned here: Dell's supply table cell for
cell, the build sums, the two power ledgers, and where each verdict flips."""

from __future__ import annotations

import re

import pytest

from app import build as builds
from app import engine, supplies
from app.anatomy import ANATOMY
from app.build import BUILDS, dc_watts, estimated_watts, sourced_watts, watts_at_dimm
from app.engine import arithmetic, build_rows, matrix, plans, processor_rows, simulate, supply_rows
from app.supplies import LINES, SUPPLIES, redundant, single_supply_watts
from twinkit import eightyplus
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "standby", "post", "light-build", "light-pull", "full-build",
    "full-pull-high", "low-line", "full-pull-low", "restored",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)


def _at(phase):
    (state,) = [s for s in simulate() if s.phase == phase]
    return state


def test_trace_invariants():
    trace = simulate()
    assert_trace_invariants(trace, PROFILE)
    assert_deterministic(simulate)
    assert not any("elapsed" in name for name in type(trace[0]).model_fields)
    assert len(plans()) == len(trace) == len(PHASE_ORDER)


def test_engine_and_its_models_are_pure():
    import app.restrictions

    for module in (engine, builds, supplies, app.restrictions):
        assert_engine_is_pure(module)


# --- Dell's supply table ------------------------------------------------------

#: Technical Guide A05, Table 32 (output), Table 19 (cords).
#: id: (high, low, peak high, peak low, cord)
GUIDE = {
    "1100": (1100, 1050, 1870, 1785, "C13"),
    "1400": (1400, 1050, 2380, 1785, "C13"),
    "1800": (1800, None, 3060, None, "C15"),
    "2400": (2400, 1400, 4080, 2380, "C19"),
    "2800": (2800, None, 4760, None, "C21"),
}


def test_the_supply_table_is_dells_cell_for_cell():
    rows = {r.id: r for r in supply_rows()}
    assert set(rows) == set(GUIDE)
    for sid, (high, low, peak_high, peak_low, cord) in GUIDE.items():
        r = rows[sid]
        assert (r.high_line_watts, r.low_line_watts, r.peak_high_watts, r.peak_low_watts, r.cord) == (
            high, low, peak_high, peak_low, cord), sid
        assert single_supply_watts(sid, "high") == high and single_supply_watts(sid, "low") == low
        # The catalog item printed the same table; this read agrees with it.
        assert r.voltage_range == ("200 to 240 V AC" if low is None else "100 to 240 V AC")
        for source in (r.voltage_source, r.high_line_source, r.low_line_source, r.cord_source):
            assert "Dell" in source and "2026-12-19" in source


def test_low_line_never_gives_more_and_the_two_largest_titaniums_are_refused():
    for sid, s in SUPPLIES.items():
        low = single_supply_watts(sid, "low")
        assert low is None or low <= s.rated_w
    assert [s for s in SUPPLIES if single_supply_watts(s, "low") is None] == ["1800", "2800"]
    for sid in ("1800", "2800"):
        verdict = redundant(1, sid, "low")
        assert not verdict.redundant and verdict.headroom_w is None and "not rated" in verdict.reason
    with pytest.raises(ValueError):
        single_supply_watts("1400", "medium")


def test_the_largest_low_line_supply_is_the_2400():
    assert supplies.largest_low_line().id == "2400"
    a = arithmetic()
    assert (a.largest_low_line_watts, a.full_processor_watts) == (1400, 1400)
    assert (a.supply_bays, a.sibling_supply_bays) == (2, 4)


def test_the_verdict_flips_at_the_rating_and_is_monotonic():
    for sid in SUPPLIES:
        for line in LINES:
            one = single_supply_watts(sid, line)
            if one is None:
                assert not any(redundant(w, sid, line).redundant for w in range(0, 3000, 100))
                continue
            assert redundant(one, sid, line).redundant and redundant(one, sid, line).headroom_w == 0
            assert not redundant(one + 1, sid, line).redundant
            verdicts = [redundant(w, sid, line).redundant for w in range(0, 3000, 25)]
            assert verdicts == sorted(verdicts, reverse=True)


# --- Builds -------------------------------------------------------------------


def test_the_build_sums():
    light, full = BUILDS["light"], BUILDS["full"]
    assert (sourced_watts(light), estimated_watts(light), dc_watts(light)) == (740, 486, 1226)
    assert (sourced_watts(full), estimated_watts(full), dc_watts(full)) == (1400, 888, 2288)
    for b in BUILDS.values():
        assert sum(p.watts for p in b.parts) == dc_watts(b) == sourced_watts(b) + estimated_watts(b)
        for p in b.parts:
            assert (p.tag == "source") == (p.id == "cpu"), p.id
            assert p.source.startswith("Intel" if p.tag == "source" else "estimate"), p.id


def test_memory_speed_and_capacity_follow_the_dimms():
    rows = {r.id: r for r in build_rows()}
    assert (rows["light"].dimms, rows["light"].dimms_per_channel, rows["light"].memory_speed_mts) == (32, 1, 4800)
    assert (rows["full"].dimms, rows["full"].dimms_per_channel, rows["full"].memory_speed_mts) == (64, 2, 4400)
    assert rows["full"].cores == 240 and rows["light"].cores == 96
    assert max(r.memory_gb for r in rows.values()) <= engine.MEMORY_TOTAL_GB


def test_the_card_estimate_sits_at_dells_ceiling():
    """Tables 46 and 47: cards above 25 W are not supported, air cooled."""
    for b in BUILDS.values():
        assert b.part("card").watts_each <= 25


def test_dimm_watts_are_the_estimate_that_matters():
    """The R760xs manual prints 7.7 W and 12 W for 64 GB RDIMMs. At the top
    of that range the full build leaves the 2,400 W supply behind."""
    light, full = BUILDS["light"], BUILDS["full"]
    assert watts_at_dimm(full, builds.DIMM_W) == 2288
    assert watts_at_dimm(light, 12) == 1354 and redundant(1354, "1400", "high").redundant
    assert watts_at_dimm(full, 12) == 2544
    assert not redundant(2544, "2400", "high").redundant and redundant(2544, "2800", "high").redundant
    assert watts_at_dimm(full, 7.7) == 2269
    assert "2,544" in " ".join(engine.NOTES) and "1,354" in " ".join(engine.NOTES)


def test_the_matrix_covers_every_build_supply_and_voltage():
    rows = matrix()
    assert len(rows) == len({(r.build, r.supply_id, r.line) for r in rows}) == 2 * 5 * 2
    holds = {(r.build, r.supply_id, r.line) for r in rows if r.redundant}
    assert holds == {
        ("light", "1400", "high"), ("light", "1800", "high"), ("light", "2400", "high"),
        ("light", "2800", "high"), ("light", "2400", "low"),
        ("full", "2400", "high"), ("full", "2800", "high"),
    }


def test_the_flip_scale_is_where_the_verdict_flips():
    for r in matrix():
        if r.estimate_scale_at_flip is None:
            assert not r.rated
            continue
        b = BUILDS[r.build]
        scale = builds.estimate_scale_at_flip(b, r.single_supply_watts)
        assert (scale >= 1) == r.redundant
        assert dc_watts(b, scale) == r.single_supply_watts
        if scale > 0:
            assert redundant(dc_watts(b, scale * 0.98), r.supply_id, r.line).redundant
            assert not redundant(dc_watts(b, scale * 1.02), r.supply_id, r.line).redundant
    full_low = next(r for r in matrix() if (r.build, r.supply_id, r.line) == ("full", "2400", "low"))
    assert full_low.estimate_scale_at_flip == 0  # TDP alone is the whole supply


def test_which_processors_leave_room_at_low_line():
    rows = {r.id: r for r in processor_rows()}
    assert len(rows) == 10
    assert all(r.four_watts == 4 * r.tdp_watts for r in rows.values())
    assert all(r.left_at_low_line_watts == 1400 - r.four_watts >= 0 for r in rows.values())
    assert [i for i, r in rows.items() if r.left_at_low_line_watts == 0] == ["8490H"]
    assert {i for i, r in rows.items() if r.light_parts_redundant_low} == {"6434H", "6418H", "6416H"}
    assert rows["8490H"].tdp_watts == BUILDS["full"].part("cpu").watts_each
    assert rows["6418H"].tdp_watts == BUILDS["light"].part("cpu").watts_each


# --- Wall draw ----------------------------------------------------------------


def test_dells_efficiency_targets_never_fall_below_the_80_plus_minimum():
    for sid, s in SUPPLIES.items():
        curve = builds.curve(sid, "high")
        assert eightyplus.points(curve) == list(s.targets), sid
        for x, y in eightyplus.certified(s.grade, "230v-redundant").items():
            assert dict(s.targets)[x] >= y, (sid, x)


def test_wall_watts_are_carried_watts_over_efficiency():
    for s in simulate():
        if s.carried_watts == 0:
            assert (s.wall_watts, s.efficiency_percent, s.wall_amps_per_feed) == (0, 0, 0)
            continue
        eff = builds.efficiency(s.supply_id, s.line, s.carried_watts / s.supplies_present)
        assert 0.89 <= eff <= 0.94
        assert s.wall_watts == round(s.carried_watts / eff) > s.carried_watts
        assert s.wall_amps_per_feed == pytest.approx(
            s.carried_watts / eff / s.supplies_present / s.feed_volts, abs=0.05)


# --- The trace ----------------------------------------------------------------


def test_both_power_ledgers_close_on_every_step():
    for s, plan in zip(simulate(), plans(), strict=True):
        assert s.carried_watts + s.spare_watts == s.offered_watts, s.step
        assert s.carried_watts + s.shortfall_watts == s.demand_watts, s.step
        assert s.offered_watts == s.supplies_present * s.single_supply_watts, s.step
        assert s.per_supply_watts <= s.single_supply_watts, s.step
        assert s.demand_watts == (s.build_watts if plan.running else 0), s.step
        assert s.sourced_watts + s.estimated_watts == s.build_watts, s.step
        assert s.redundant_at_this_voltage == (s.headroom_watts >= 0)
        assert s.redundant_at_this_voltage == redundant(s.build_watts, s.supply_id, s.line).redundant


def test_the_worked_numbers():
    got = {s.phase: (s.build_watts, s.per_supply_watts, s.spare_watts, s.shortfall_watts, s.headroom_watts)
           for s in simulate()}
    assert got["light-build"] == (1226, 613, 1574, 0, 174)
    assert got["light-pull"] == (1226, 1226, 174, 0, 174)
    assert got["full-build"] == (2288, 1144, 2512, 0, 112)
    assert got["full-pull-high"] == (2288, 2288, 112, 0, 112)
    assert got["low-line"] == (2288, 1144, 512, 0, -888)
    assert got["full-pull-low"] == (2288, 1400, 0, 888, -888)


def test_redundancy_is_lost_at_low_line_and_nowhere_else():
    assert [s.phase for s in simulate() if not s.redundant_at_this_voltage] == ["low-line", "full-pull-low"]


def test_only_the_feed_changes_between_the_full_build_and_the_low_line():
    """The server, its parts and its supplies are the same; what differs
    follows from the voltage."""
    a, b = _at("full-build").model_dump(), _at("low-line").model_dump()
    assert {k for k in a if a[k] != b[k]} == {
        "step", "phase", "label", "description", "line", "feed_volts", "single_supply_watts",
        "offered_watts", "spare_watts", "redundant_at_this_voltage", "headroom_watts",
        "survivor_load_percent", "efficiency_percent", "wall_watts", "wall_amps_per_feed",
    }
    assert b["shortfall_watts"] == 0  # it runs; nothing looks wrong
    c = _at("restored").model_dump()
    assert {k for k in a if a[k] != c[k]} == {"step", "phase", "label", "description"}


def test_a_pulled_supply_and_its_feed_go_dark_together():
    for s in simulate():
        lit = set(s.active_regions)
        assert {"psu-1", "feed-1"} <= lit
        assert ("psu-2" in lit) == ("feed-2" in lit) == (s.supplies_present == 2), s.step


def test_standby_lights_only_power_and_management():
    kinds = {r.id: r.kind for r in ANATOMY.regions}
    assert {kinds[r] for r in simulate()[0].active_regions} == {"power", "outlet", "management"}
    assert simulate()[0].processors_online == 0


def test_the_light_build_lights_one_bank_a_socket_and_the_full_build_both():
    def banks(s):
        return {r for r in s.active_regions if r.startswith("dimm-")}

    assert banks(_at("light-build")) == {f"dimm-{i}a" for i in range(1, 5)}
    assert len(banks(_at("full-build"))) == 8
    assert set(_at("restored").active_regions) == {r.id for r in ANATOMY.regions}


NUMBER = re.compile(r"(?<![\d.,-])(\d[\d,]*(?:\.\d+)?) ?(W\b|watts?\b|A\b)")


def test_every_wattage_in_the_prose_is_one_the_model_has():
    """The copy quotes watts and amps; each must be a figure of the step, its
    build, or Dell's supply table."""
    from app.leveling import registry

    table = {1050, 1100, 1400, 1800, 2400, 2800, 2380, 2 * 1400, 185, 350}
    for s in simulate():
        one = {
            s.build_watts, s.sourced_watts, s.estimated_watts, s.per_supply_watts, s.offered_watts,
            s.spare_watts, s.shortfall_watts, abs(s.headroom_watts), s.wall_watts, s.wall_amps_per_feed,
            1800 - s.build_watts, s.build_watts - 1800,
        } | table
        for level, text in registry()[s.description].items():
            for number, _ in NUMBER.findall(text):
                assert float(number.replace(",", "")) in one, (s.phase, level, number)


def test_the_shortfall_step_claims_only_what_dell_wrote():
    for phase in ("full-pull-low",):
        text = _at(phase).description
        assert "may be reduced" in text and "no amount" in text
        assert "2,380 W peak" in text and "no duration" in text
