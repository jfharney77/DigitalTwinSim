"""Full-trace invariants for the T160 branch-office-year engine (style of
the other twins): assert over the whole simulate() trace and over run() for
every build, no HTTP layer."""

from __future__ import annotations

import hashlib
import itertools
import json

import pytest

from app.anatomy import ANATOMY
from app.engine import (
    AMBIENT,
    BUILDS,
    CLOSET_C,
    CONSTANTS,
    DRIVE_SWAP_HOURS,
    HOURS_PER_YEAR,
    IDLE_HOURS_PER_YEAR,
    LOAD_IDLE,
    LOAD_WORK,
    ONE_DRIVE_BUILD,
    PHASES,
    PSU_SPECS,
    REPAIR,
    RESTORE_HOURS,
    TRACED_BUILD,
    WORK_HOURS_PER_YEAR,
    ambient_headroom,
    ambient_rows,
    build_problems,
    build_rows,
    efficiency,
    exposed_points,
    kwh_per_year,
    load_percent,
    needs_pcie_fan,
    psu_rows,
    run,
    simulate,
    wall_watts_for,
    year_kwh,
)
from app.models import Build
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PROFILE = TraceProfile(phases=PHASES, anatomy=ANATOMY, clock="elapsed_hours")
ROWS = {r.id: r for r in build_rows()}
OPTIONAL_AND_UNBOUGHT = {
    "drive-3", "cage-25", "fan-pcie", "boss", "dimm-3", "dimm-4", "pcie-1", "pcie-2",
}


def _phase(trace, phase):
    return next(s for s in trace if s.phase == phase)


def _by_phase(build):
    return {s["phase"]: s for s in run(build)}


def _every_valid_build():
    """Every combination of the build's fields that Dell's documents allow."""
    for psu, cls, drives, mirrored, boot, repair in itertools.product(
        PSU_SPECS, AMBIENT, (1, 2, 3), (False, True),
        ("data-drives", "single-drive", "boss"), REPAIR,
    ):
        build = Build(
            id="x", name="x", psu=psu, ambient_class=cls, data_drives=drives,
            mirrored=mirrored, boot=boot, repair=repair,
        )
        if not build_problems(build):
            yield build


def test_trace_invariants():
    """Steps from zero, phases in order and all reached, the clock advancing,
    only real regions lit, every step at least one cycle, and deterministic.
    The shared definitions live in twinkit.testing."""
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module)


def test_the_trace_is_about_fourteen_steps_and_is_the_traced_builds_run():
    trace = simulate()
    assert len(trace) == 14
    for state, row in zip(trace, run(TRACED_BUILD)):
        for key, value in row.items():
            assert getattr(state, key) == value, (state.phase, key)


# --- ledger 1: exposed single points -----------------------------------------


def test_the_supply_and_the_processor_are_exposed_on_every_step_of_every_build():
    """The spec's first invariant, held over every build Dell's documents
    allow and not only the six in the table: nothing brings the count below
    two, and the supply's entry never leaves the list."""
    count = 0
    for build in _every_valid_build():
        count += 1
        for s in run(build):
            assert s["exposed_single_points"] == len(s["exposed"])
            assert s["exposed_single_points"] >= 2
            assert "power supply" in s["exposed"] and "processor" in s["exposed"]
    assert count > 100


def test_the_count_is_computed_from_the_build_not_typed_in():
    def n(**kw):
        base = dict(id="x", name="x", psu="300W", ambient_class="A2",
                    data_drives=2, mirrored=True, boot="data-drives")
        return len(exposed_points(Build(**{**base, **kw})))

    assert n() == 2
    assert n(data_drives=1, mirrored=False) == 3
    assert n(data_drives=3, mirrored=False) == 5
    assert n(data_drives=3, mirrored=True) == 3       # the third drive is alone
    assert n(boot="single-drive") == 3                # a lone boot drive counts
    assert n(boot="boss") == 2                        # a mirrored boot module does not
    assert len(exposed_points(TRACED_BUILD, mirror_degraded=True)) == 3


def test_a_failed_mirror_drive_raises_the_count_until_the_rebuild_is_done():
    trace = simulate()
    counts = {s.phase: s.exposed_single_points for s in trace}
    assert counts["workday"] == 2
    assert counts["drivefail"] == counts["driveswap"] == counts["rebuild"] == 3
    assert counts["yearend"] == 2
    assert "the surviving mirror drive" in _phase(trace, "drivefail").exposed
    assert _phase(trace, "drivefail").array_state == "degraded"
    assert _phase(trace, "rebuild").array_state == "rebuilding"
    assert _phase(trace, "yearend").array_state == "optimal"
    assert all(s.exposed_one_drive == 3 for s in trace)


# --- ledger 2: downtime --------------------------------------------------------


def test_downtime_never_decreases_and_is_unplanned_plus_planned():
    for build in _every_valid_build():
        steps = run(build)
        for a, b in zip(steps, steps[1:]):
            assert b["downtime_hours"] >= a["downtime_hours"]
            assert b["elapsed_hours"] >= a["elapsed_hours"]
        for s in steps:
            assert s["downtime_hours"] == s["unplanned_downtime_hours"] + s["planned_downtime_hours"]
            if s["outage"] != "none":
                assert s["server_state"] in {"down", "off"} and s["wall_watts"] == 0


def test_the_psu_failure_step_ends_with_the_server_down_in_every_build():
    """The acceptance check: there is no build that rides through it."""
    for build in _every_valid_build():
        s = _by_phase(build)["psufail"]
        assert s["server_state"] == "down" and s["outage"] == "unplanned"
        assert s["wall_watts"] == 0 and s["dc_watts"] == 0
    assert all(r.psu_fault_down for r in ROWS.values())


def test_when_the_supply_fails_only_the_wall_socket_is_lit():
    """The picture of the signature step: the socket is live, everything
    behind it is dark, the management controller included."""
    s = _phase(simulate(), "psufail")
    assert s.active_regions == ["wall-outlet"]
    assert "idrac" not in s.active_regions and "psu" not in s.active_regions
    assert s.array_state == "optimal" and s.drives_healthy == 2   # the mirror did not help


def test_the_repair_dial_sets_the_outage():
    assert ROWS["as-traced"].psu_fault_hours == 24.0
    assert ROWS["spare-on-shelf"].psu_fault_hours == 1.0
    assert ROWS["second-server"].psu_fault_hours == 2.0
    four = _by_phase(TRACED_BUILD.model_copy(update={"repair": "four-hour"}))
    assert four["repaired"]["downtime_hours"] == 5.0
    for policy, (wait, work) in REPAIR.items():
        s = _by_phase(TRACED_BUILD.model_copy(update={"repair": policy}))
        assert s["waiting"]["downtime_hours"] == wait
        assert s["repaired"]["downtime_hours"] == wait + work


def test_a_drive_failure_is_an_outage_only_without_the_mirror():
    mirrored = _by_phase(TRACED_BUILD)
    alone = _by_phase(ONE_DRIVE_BUILD)
    assert mirrored["drivefail"]["server_state"] == "running"
    assert mirrored["drivefail"]["downtime_hours"] == mirrored["repaired"]["downtime_hours"]
    assert mirrored["driveswap"]["outage"] == "planned"
    assert mirrored["yearend"]["planned_downtime_hours"] == DRIVE_SWAP_HOURS
    assert alone["drivefail"]["server_state"] == "down"
    assert alone["rebuild"]["server_state"] == "down"
    assert alone["yearend"]["planned_downtime_hours"] == 0
    assert ROWS["one-drive"].drive_fault_hours == 23.0 + DRIVE_SWAP_HOURS + RESTORE_HOURS == 29.5
    assert ROWS["as-traced"].drive_fault_hours == 0.5
    assert ROWS["as-traced"].downtime_hours == 24.5
    assert ROWS["one-drive"].downtime_hours == 53.5


# --- ledger 3: wall watts and kWh ----------------------------------------------


def test_efficiency_is_dells_table_at_its_three_points():
    for psu, spec in PSU_SPECS.items():
        for share, want in zip((0.2, 0.5, 1.0), spec.targets):
            eff, published = efficiency(psu, round(spec.rated_watts * share))
            assert eff == pytest.approx(want) and published
    assert PSU_SPECS["300W"].targets == (82.0, 85.0, 82.0)
    assert PSU_SPECS["500W"].targets == (90.0, 92.0, 89.0)


def test_efficiency_between_points_is_a_straight_line_and_never_leaves_the_table():
    eff, published = efficiency("300W", 105)          # 35% load, halfway 20 -> 50
    assert eff == pytest.approx(83.5) and published
    eff, _ = efficiency("500W", 375)                  # 75% load, halfway 50 -> 100
    assert eff == pytest.approx(90.5)
    for psu, spec in PSU_SPECS.items():
        for dc in range(1, spec.rated_watts + 1):
            eff, _ = efficiency(psu, dc)
            assert min(spec.targets) <= eff <= max(spec.targets)
    with pytest.raises(ValueError):
        efficiency("300W", 301)


def test_below_twenty_percent_the_figure_is_held_and_flagged():
    """Dell's table is blank below 20% load. The engine holds the 20%
    figure and says so; it does not invent a lower one."""
    for psu, spec in PSU_SPECS.items():
        first = round(spec.rated_watts * 0.2)
        assert efficiency(psu, first - 1) == (spec.targets[0], False)
        assert efficiency(psu, 1) == (spec.targets[0], False)
        assert efficiency(psu, first)[1] is True


def test_the_500_w_supply_at_twelve_percent_load_by_hand():
    """The spec's check: at 12% load the yearly kWh comes from the stated
    class figure. 60 W / 0.90 = 66.7 W, 67 W to the watt; 67 W for 8,760 h
    is 586.9 kWh."""
    assert load_percent("500W", 60) == pytest.approx(12.0)
    assert efficiency("500W", 60) == (90.0, False)
    assert wall_watts_for("500W", 60) == 67 == round(60 / 0.90)
    assert kwh_per_year(67) == 587 == round(67 * 8.76)
    # and the 300 W unit at the same load sits on its first published point
    assert load_percent("300W", 60) == pytest.approx(20.0)
    assert efficiency("300W", 60) == (82.0, True)
    assert wall_watts_for("300W", 60) == 73 == round(60 / 0.82)
    assert kwh_per_year(73) == 639


def test_wall_watts_cover_dc_watts_on_every_step_of_every_build():
    for build in _every_valid_build():
        for s in run(build):
            assert s["dc_watts"] == s["standby_watts"] + s["host_watts"] + s["peripheral_watts"]
            assert s["wall_watts"] == s["dc_watts"] + s["conversion_loss_watts"]
            assert s["wall_watts"] >= s["dc_watts"]
            assert (s["wall_watts"] == 0) == (s["dc_watts"] == 0)
            if s["dc_watts"]:
                assert s["wall_watts"] > s["dc_watts"]
                assert s["wall_watts"] == round(s["dc_watts"] * 100 / efficiency(build.psu, s["dc_watts"])[0])
            assert s["kwh_per_year"] == round(s["wall_watts"] * HOURS_PER_YEAR / 1000)


def test_the_traced_loads_sit_where_the_readme_says():
    """Idle is the 300 W unit's first published point and office hours is
    the 500 W unit's, which is why those two illustrative loads were chosen."""
    assert sum(LOAD_IDLE) == 60 and sum(LOAD_WORK) == 100
    idle, work = _phase(simulate(), "idle"), _phase(simulate(), "workday")
    assert (idle.load_percent, idle.efficiency_percent, idle.wall_watts) == (20.0, 82.0, 73)
    assert (work.load_percent, work.efficiency_percent, work.wall_watts) == (33.3, 83.3, 120)
    assert idle.efficiency_published and work.efficiency_published
    assert not _phase(simulate(), "standby").efficiency_published
    assert load_percent("500W", 100) == 20.0


def test_the_duty_weighted_year_by_hand():
    assert WORK_HOURS_PER_YEAR + IDLE_HOURS_PER_YEAR == HOURS_PER_YEAR == 8760
    assert year_kwh("300W") == round((2080 * 120 + 6680 * 73) / 1000) == 737
    assert year_kwh("500W") == round((2080 * 111 + 6680 * 67) / 1000) == 678
    assert year_kwh("300W", servers=2) == round((2080 * 120 + 6680 * 73 + 8760 * 73) / 1000) == 1377
    supplies = {r.id: r for r in psu_rows()}
    assert supplies["300W"].year_kwh == 737 and not supplies["300W"].year_kwh_is_best_case
    assert supplies["500W"].year_kwh == 678 and supplies["500W"].year_kwh_is_best_case
    assert supplies["500W"].idle_published is False and supplies["500W"].work_published is True
    assert ROWS["second-server"].year_kwh == 1377


# --- ledger 4: ambient headroom ------------------------------------------------


def test_headroom_is_the_class_limit_minus_the_room_on_every_step():
    for build in BUILDS:
        for s in run(build):
            assert s["ambient_limit_c"] == AMBIENT[build.ambient_class][1]
            assert s["ambient_headroom_c"] == s["ambient_limit_c"] - s["room_temp_c"]
            assert s["in_spec"] == (s["ambient_headroom_c"] >= 0)


def test_the_closet_puts_the_a2_build_out_of_spec_and_the_a4_build_in():
    """The acceptance check: the same room temperature, two verdicts."""
    a2, a4 = _by_phase(TRACED_BUILD)["closet"], _by_phase(next(b for b in BUILDS if b.id == "closet-a4"))["closet"]
    assert a2["room_temp_c"] == a4["room_temp_c"] == CLOSET_C == 38
    assert (a2["ambient_headroom_c"], a2["in_spec"]) == (-3, False)
    assert (a4["ambient_headroom_c"], a4["in_spec"]) == (7, True)
    rows = {r.ambient_class: r for r in ambient_rows()}
    assert [rows[c].closet_headroom_c for c in ("A2", "A3", "A4")] == [-3, 2, 7]
    assert [rows[c].closet_in_spec for c in ("A2", "A3", "A4")] == [False, True, True]
    assert ambient_headroom("A3", 38) == 2
    # The closet is the only step of the traced year that is out of spec.
    assert [s.phase for s in simulate() if not s.in_spec] == ["closet"]


def test_dells_ambient_limits():
    assert AMBIENT == {"A2": (10, 35), "A3": (5, 40), "A4": (5, 45)}


def test_boss_cannot_be_ordered_for_a_hot_room():
    """Dell: BOSS-N1 is not supported in an A3 or A4 environment."""
    for cls in ("A3", "A4"):
        build = TRACED_BUILD.model_copy(update={"ambient_class": cls, "boot": "boss"})
        assert build_problems(build)
        with pytest.raises(ValueError):
            run(build)
    assert not build_problems(TRACED_BUILD.model_copy(update={"boot": "boss"}))
    assert all(not build_problems(b) for b in BUILDS)


def test_the_pcie_fan_follows_dells_thermal_matrix_note():
    assert not needs_pcie_fan(TRACED_BUILD)
    assert needs_pcie_fan(TRACED_BUILD.model_copy(update={"boot": "boss"}))
    assert needs_pcie_fan(TRACED_BUILD.model_copy(update={"boot": "single-drive"}))


# --- the comparison table and the prose ---------------------------------------


def test_the_table_has_the_traced_build_first_and_the_floor_is_two():
    rows = build_rows()
    assert [r.id for r in rows] == [b.id for b in BUILDS]
    assert rows[0].traced and sum(r.traced for r in rows) == 1
    assert ROWS["all-doubled"].exposed_single_points == 2
    assert ROWS["all-doubled"].exposed == ["power supply", "processor"]
    assert ROWS["one-drive"].exposed_single_points == 3
    assert min(r.exposed_single_points for r in rows) == 2


def test_only_parts_the_traced_build_has_are_ever_lit():
    for s in simulate():
        assert not OPTIONAL_AND_UNBOUGHT & set(s.active_regions), s.phase
    assert "drive-2" not in _phase(simulate(), "drivefail").active_regions


def test_every_constant_says_where_it_came_from():
    assert len(CONSTANTS) >= 12
    for c in CONSTANTS:
        assert c.unit and c.source
        if c.estimated:
            assert c.source.startswith("estimate"), c.name
        else:
            assert c.source.startswith("https://"), c.name
    assert any(not c.estimated for c in CONSTANTS) and any(c.estimated for c in CONSTANTS)


def test_the_labels_and_prose_quote_the_engines_own_numbers():
    trace = simulate()
    by = {s.phase: s for s in trace}
    assert f"{by['workday'].wall_watts} W at the wall" in by["workday"].label
    assert "38 °C" in by["closet"].label and "3 °C over" in by["closet"].label
    assert "23 hours" in by["waiting"].label and by["waiting"].downtime_hours == 23.0
    assert "24 hours" in by["repaired"].label and by["repaired"].downtime_hours == 24.0
    assert "24.5 hours" in by["yearend"].label and by["yearend"].downtime_hours == 24.5
    assert "639 kWh" in by["idle"].description and by["idle"].kwh_per_year == 639
    assert "67 W" in by["idle"].description
    assert "737 kWh" in by["yearend"].description and "59 kWh" in by["yearend"].description
    assert year_kwh("300W") - year_kwh("500W") == 59
    assert "29.5 hours" in by["drivefail"].description
    for phase in ("standby", "poweron", "post", "idle", "workday", "closet", "waiting"):
        assert "illustrative" in by[phase].description, phase
    assert "one AC cabled power supply unit" in by["psufail"].description


def test_the_numeric_trace_is_pinned():
    """Everything the course or a lab may quote. If this moves, say which
    numbers moved. The two region lists DCI-231 added are left out, so the
    digest still proves that no earlier number moved."""
    added = {"exposed_regions", "failed_regions"}
    rows = [
        {k: v for k, v in s.model_dump().items()
         if k not in {"label", "description"} | added}
        for s in simulate()
    ]
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == "20ec470dbad516eeae08351be4fc3a307f8c695d55b6e0228d191c33506c57ac"
