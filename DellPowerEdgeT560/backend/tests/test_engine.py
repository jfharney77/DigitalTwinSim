"""Full-trace invariants for the T560 office-day engine (style of the other
twins): assert over the whole simulate() trace, no HTTP layer."""

from __future__ import annotations

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    BEYOND_CATEGORIES,
    CATEGORIES,
    CONTINUOUS_AMPS,
    MAX_ROOM_C,
    OFFICE_CATEGORIES,
    OFFICE_VOLTS,
    SUPPLY_EFFICIENCY,
    TRACE_COLUMN,
    TRACE_SUPPLY,
    acoustic_rows,
    category_for,
    category_for_pair,
    data_hall_requirements,
    low_line_watts,
    power_ratio,
    simulate,
    supply_fits_office_outlet,
    supply_rows,
    wall_amps_for,
    wall_watts_for,
)
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "off", "standby", "poweron", "post", "idle", "work", "warm", "cordpull",
    "settled",
]

PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)

KIND = {r.id: r.kind for r in ANATOMY.regions}
ROWS = {r.column: r for r in acoustic_rows()}
SUPPLIES = {r.name: r for r in supply_rows()}


def _phase(trace, phase):
    return next(s for s in trace if s.phase == phase)


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


# --- the hero counter ---------------------------------------------------------


def test_data_hall_requirements_is_zero_on_every_step():
    """The hero counter exists to be zero, and it is computed, not typed in:
    on every step it is the length of the list the four tests return for
    the numbers that step carries."""
    for s in simulate():
        needs = data_hall_requirements(
            supply=TRACE_SUPPLY,
            dc_watts=s.dc_watts,
            wall_volts=s.wall_volts,
            wall_amps=s.wall_amps,
            acoustic_category=s.acoustic_category,
            room_temp_c=s.room_temp_c,
        )
        assert s.requirements == needs, s.step
        assert s.data_hall_requirements == len(needs) == 0, s.step


def test_each_requirement_can_fire():
    """Not a constant: each of the four tests trips on its own input."""
    quiet = dict(
        supply="600 W", dc_watts=262, wall_volts=120, wall_amps=2.38,
        acoustic_category=1, room_temp_c=23,
    )
    assert data_hall_requirements(**quiet) == []
    # A supply that does not run at low line.
    assert data_hall_requirements(**{**quiet, "supply": "1800 W HLAC"}) == [
        "a 200-240 V circuit"
    ]
    # A load one derated supply cannot carry.
    assert data_hall_requirements(
        **{**quiet, "supply": "1400 W", "dc_watts": 1100}
    ) == ["a 200-240 V circuit"]
    # ...which the same supply carries on high line.
    assert data_hall_requirements(
        **{**quiet, "supply": "1400 W", "dc_watts": 1100, "wall_volts": 230,
           "wall_amps": 5.2}
    ) == []
    assert data_hall_requirements(**{**quiet, "wall_amps": 12.5}) == [
        "a circuit larger than 15 A"
    ]
    assert data_hall_requirements(**{**quiet, "acoustic_category": 4}) == [
        "a room nobody sits in"
    ]
    assert data_hall_requirements(**{**quiet, "acoustic_category": 3}) == []
    assert data_hall_requirements(**{**quiet, "room_temp_c": 36}) == [
        "conditioned air below 35 °C"
    ]


def test_dells_gpu_build_needs_three_things_an_office_lacks():
    """The counter-case, from Dell's own tables: the loudest acoustics column
    on 2,400 W supplies. Only the 1,600 W DC load is the twin's illustrative
    figure (two 300 W GPUs, two 225 W processors, and the rest)."""
    loud = ROWS["Hilltop"]
    assert loud.category == BEYOND_CATEGORIES and not loud.office
    dc = 1600
    wall = wall_watts_for(dc)
    needs = data_hall_requirements(
        supply="2400 W",
        dc_watts=dc,
        wall_volts=OFFICE_VOLTS,
        wall_amps=wall_amps_for(wall, OFFICE_VOLTS),
        acoustic_category=loud.category,
        room_temp_c=23,
    )
    assert needs == [
        "a 200-240 V circuit",
        "a circuit larger than 15 A",
        "a room nobody sits in",
    ]


# --- the electrical ledger ----------------------------------------------------


def test_the_dc_ledger_closes_on_every_step():
    for s in simulate():
        assert s.standby_watts + s.host_watts + s.peripheral_watts == s.dc_watts, s.step


def test_the_wall_ledger_closes_on_every_step():
    """Wall watts are DC watts over the supply efficiency; the two supplies'
    inputs sum to them exactly; and all of it is heat in the room."""
    for s in simulate():
        assert s.wall_watts == wall_watts_for(s.dc_watts), s.step
        assert s.wall_watts == round(s.dc_watts / SUPPLY_EFFICIENCY), s.step
        assert s.supply_a_watts + s.supply_b_watts == s.wall_watts, s.step
        assert s.room_heat_watts == s.wall_watts, s.step
        assert s.wall_watts >= s.dc_watts, s.step


def test_amperes_are_watts_over_volts_and_fit_the_circuit():
    trace = simulate()
    for s in trace:
        if s.wall_volts == 0:
            assert s.wall_amps == 0 and s.wall_watts == 0, s.step
            continue
        assert s.wall_volts == OFFICE_VOLTS
        assert s.wall_amps == pytest.approx(s.wall_watts / s.wall_volts, abs=0.006), s.step
        assert s.wall_amps <= CONTINUOUS_AMPS, s.step
        assert s.circuit_headroom_amps == pytest.approx(
            CONTINUOUS_AMPS - s.wall_amps, abs=0.006
        ), s.step
    # The day's sustained draw is a small share of the circuit.
    assert max(s.wall_amps for s in trace) < CONTINUOUS_AMPS / 4


def test_one_supply_could_always_carry_the_build_at_low_line():
    """1+1 redundancy is real only if one supply is enough, at the voltage
    the wall actually gives."""
    assert low_line_watts(TRACE_SUPPLY) == 600
    for s in simulate():
        assert s.dc_watts <= low_line_watts(TRACE_SUPPLY), s.step


def test_the_cord_pull_moves_the_load_and_not_the_total():
    trace = simulate()
    i = next(i for i, s in enumerate(trace) if s.phase == "cordpull")
    before, pulled, after = trace[i - 1], trace[i], trace[i + 1]
    assert before.supplies_carrying == 2 and pulled.supplies_carrying == 1
    assert pulled.supply_a_watts == 0
    assert pulled.supply_b_watts == pulled.wall_watts == before.wall_watts
    assert pulled.wall_amps == before.wall_amps
    assert "psu-1" not in pulled.active_regions
    assert "psu-2" in pulled.active_regions
    # The server never notices: the same load, the same regions otherwise.
    assert pulled.dc_watts == before.dc_watts
    assert set(before.active_regions) - set(pulled.active_regions) == {"psu-1"}
    # And the cord comes back.
    assert after.supplies_carrying == 2 and after.supply_a_watts > 0
    assert "psu-1" in after.active_regions
    # It is the only step on one supply.
    assert [s.supplies_carrying for s in trace] == [0, 2, 2, 2, 2, 2, 2, 1, 2]


def test_supplies_share_when_both_have_a_cord():
    for s in simulate():
        if s.supplies_carrying == 2:
            assert abs(s.supply_a_watts - s.supply_b_watts) <= 1, s.step


def test_standby_wakes_only_the_management_controller():
    s = _phase(simulate(), "standby")
    assert s.dc_watts == s.standby_watts > 0
    assert s.host_watts == 0 and s.peripheral_watts == 0 and s.fan_percent == 0
    assert {KIND[r] for r in s.active_regions} == {"outlet", "power", "management"}


# --- the acoustic ledger ------------------------------------------------------


def test_sound_figures_are_dells_for_the_quietest_column():
    """Every sound figure in the trace is a cell of Dell's table for one
    column; nothing is interpolated."""
    trace = simulate()
    row = ROWS[TRACE_COLUMN]
    idle, work, warm = (_phase(trace, p) for p in ("idle", "work", "warm"))
    assert (idle.sound_bels, idle.sound_dba) == (row.idle_bels, row.idle_dba) == (4.3, 35)
    assert (work.sound_bels, work.sound_dba) == (row.operating_bels, row.operating_dba) == (4.4, 36)
    assert warm.sound_bels == row.warm_idle_bels == 5.0 and warm.room_temp_c == 28
    assert idle.sound_mode == "idle" and work.sound_mode == "operating"
    for s in trace:
        if s.sound_bels is not None:
            assert s.sound_bels in {row.idle_bels, row.operating_bels, row.warm_idle_bels}


def test_no_sound_figure_is_invented():
    """Where Dell publishes no figure the twin shows none: standby, start-up
    and POST carry no bels, no dB(A) and no category."""
    for s in simulate():
        if s.sound_mode in {"silent", "unpublished"}:
            assert s.sound_bels is None and s.sound_dba is None, s.step
            assert s.acoustic_category == 0, s.step
        else:
            assert s.sound_bels is not None and s.sound_dba is not None, s.step
            assert s.acoustic_category == category_for(s.sound_mode, s.sound_bels), s.step
    trace = simulate()
    assert trace[0].sound_mode == "silent"
    assert {s.phase for s in trace if s.sound_mode == "unpublished"} == {
        "standby", "poweron", "post",
    }


def test_the_day_never_leaves_dells_office_categories():
    cats = [s.acoustic_category for s in simulate() if s.acoustic_category]
    assert cats and set(cats) <= OFFICE_CATEGORIES
    assert set(cats) == {1, 2}, "the warm room should cost one category"


def test_idle_in_a_warm_room_is_louder_than_working_in_a_cool_one():
    """The surprise Dell's table holds: the room moves the sound more than
    the work does."""
    trace = simulate()
    work, warm = _phase(trace, "work"), _phase(trace, "warm")
    assert warm.host_watts < work.host_watts
    assert warm.room_temp_c > work.room_temp_c
    assert warm.sound_bels > work.sound_bels
    assert warm.fan_percent > work.fan_percent
    assert work.acoustic_category == 1 and warm.acoustic_category == 2
    assert power_ratio(warm.sound_bels, work.sound_bels) == pytest.approx(3.98, abs=0.01)
    assert power_ratio(5.0, 4.3) == pytest.approx(5.01, abs=0.01)
    assert warm.room_temp_c <= MAX_ROOM_C


def test_fans_are_the_only_thing_that_makes_the_sound():
    """A figure exists only when the fans turn, and the fans turn whenever
    the host draws power."""
    fans = {r.id for r in ANATOMY.regions if r.kind == "cooling"}
    room = {r.id for r in ANATOMY.regions if r.kind == "room"}
    for s in simulate():
        if s.host_watts > 0:
            assert s.fan_percent > 0 and fans <= set(s.active_regions), s.step
            # Moving air means the room is part of the machine.
            assert room <= set(s.active_regions), s.step
        else:
            assert s.fan_percent == 0 and not fans & set(s.active_regions), s.step
            assert not room & set(s.active_regions), s.step
        if s.sound_bels is not None:
            assert s.fan_percent > 0, s.step


# --- the published tables -----------------------------------------------------


def test_category_limits_are_dells_and_ordered():
    assert [(c.category, c.idle_max_bels, c.operating_max_bels) for c in CATEGORIES] == [
        (1, 4.7, 5.0), (2, 5.1, 5.4), (3, 5.5, 5.8), (4, 6.9, 7.1), (5, 7.5, 7.7),
    ]
    assert "Office" in CATEGORIES[0].name and "Office" in CATEGORIES[1].name
    assert "Data Center" in CATEGORIES[3].name and "Data Center" in CATEGORIES[4].name


def test_category_arithmetic():
    assert category_for("idle", 4.7) == 1
    assert category_for("idle", 4.8) == 2
    assert category_for("operating", 5.0) == 1
    assert category_for("operating", 7.7) == 5
    assert category_for("operating", 7.8) == BEYOND_CATEGORIES
    # A pair has to meet both limits.
    assert category_for_pair(4.3, 4.4) == 1
    assert category_for_pair(4.8, 4.9) == 2
    assert category_for_pair(5.7, 5.0) == 4


def test_the_acoustics_table_is_dells_and_the_verdicts_follow():
    assert [
        (r.column, r.idle_bels, r.operating_bels, r.warm_idle_bels, r.hot_max_bels)
        for r in acoustic_rows()
    ] == [
        ("Minimum", 4.3, 4.4, 5.0, 6.2),
        ("Basic", 4.4, 4.7, 5.0, 6.4),
        ("Mainstream", 4.8, 4.9, 5.1, 7.4),
        ("Feature Rich", 4.9, 5.3, 5.3, 6.1),
        ("Hilltop", 5.7, 8.6, 6.1, 8.6),
    ]
    assert [r.category for r in acoustic_rows()] == [1, 1, 2, 2, BEYOND_CATEGORIES]
    assert [r.office for r in acoustic_rows()] == [True, True, True, True, False]
    # The spread across one model: about sixteen thousand times the power.
    assert power_ratio(8.6, 4.4) == pytest.approx(15849, rel=0.001)


def test_the_supply_table_is_dells_and_the_wall_sorts_it():
    assert {n: (r.high_line_watts, r.low_line_watts, r.low_line_amps) for n, r in SUPPLIES.items()} == {
        "600 W": (600, 600, 7.1),
        "700 W HLAC": (700, None, None),
        "800 W": (800, 800, 9.2),
        "1100 W": (1100, 1050, 12.0),
        "1400 W": (1400, 1050, 12.0),
        "1800 W HLAC": (1800, None, None),
        "2400 W": (2400, 1400, 16.0),
        "2800 W HLAC": (2800, None, None),
    }
    fits = {n for n, r in SUPPLIES.items() if r.office_outlet}
    assert fits == {"600 W", "800 W", "1100 W", "1400 W"}
    for name, row in SUPPLIES.items():
        assert (row.office_outlet, row.reason) == supply_fits_office_outlet(name)
        if row.low_line_watts is not None:
            assert row.low_line_watts <= row.high_line_watts
    # The cords tell the same story: the ones that fit use a desktop PC's.
    assert {SUPPLIES[n].cord for n in fits} == {"C13"}
    assert SUPPLIES["2400 W"].cord == "C19"


# --- shape --------------------------------------------------------------------


def test_office_hours_are_the_longest_stage():
    trace = simulate()
    max_cost = max(s.cycle_cost for s in trace)
    longest = [s for s in trace if s.cycle_cost == max_cost]
    assert len(longest) == 1
    assert longest[0].phase == "work"
    # It is also the longest in illustrative minutes: eight hours.
    spans = {b.step: b.elapsed_minutes - a.elapsed_minutes for a, b in zip(trace, trace[1:])}
    assert max(spans, key=lambda k: spans[k]) == longest[0].step
    assert spans[longest[0].step] == 480


def test_twinned_regions_light_together():
    """Two processors, four memory banks, eight fans, the room's two sides:
    where one is lit so are the rest. The supplies are the deliberate
    exception, on the cord-pull step only."""
    groups = [
        [r.id for r in ANATOMY.regions if r.kind == kind]
        for kind in ("cpu", "cooling", "memory", "room", "power")
    ]
    for s in simulate():
        if s.phase == "cordpull":
            continue
        active = set(s.active_regions)
        for group in groups:
            lit = active & set(group)
            assert not lit or lit == set(group), (s.step, sorted(lit))


def test_the_empty_card_slots_stay_dark():
    """The Near Desk build has nothing in its PCIe slots, and the drawing
    says so on every step."""
    for s in simulate():
        assert "slots" not in s.active_regions, s.step
    last = simulate()[-1]
    assert set(last.active_regions) == {r.id for r in ANATOMY.regions} - {"slots"}


def test_the_room_stays_inside_the_operating_range():
    for s in simulate():
        assert 10 <= s.room_temp_c <= MAX_ROOM_C, s.step
