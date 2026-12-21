"""Full-trace invariants for the MDA20 fitting engine: assert over the whole
simulate() trace, no HTTP layer. The test names state the claims.

The counts and moments on a state are computed by the engine's state machine,
so every test here recomputes them from the per-arm list (``state.arms``)
through ``arm.py``, never from the figure it is checking.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from app import arm
from app.anatomy import ANATOMY
from app.engine import (
    DESK_MM,
    LIMIT_LABEL,
    MONITOR,
    OFFERED,
    SHIPPED_SETTING_KG,
    TWIN_OF,
    bounds,
    figures,
    fit_table,
    simulate,
)
from twinkit.mount import RECORDS
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)

PHASE_ORDER = [
    "clamped", "mount", "tension", "swing", "second", "reach", "swap",
    "retension", "limit", "refused",
]
PROFILE = TraceProfile(phases=PHASE_ORDER, anatomy=ANATOMY)
#: The two steps where the tension is deliberately left wrong.
WRONG_TENSION = {"mount": "rises", "swap": "sinks"}


def _by_phase(phase):
    return [s for s in simulate() if s.phase == phase]


def test_trace_invariants():
    assert_trace_invariants(simulate(), PROFILE)
    assert_deterministic(simulate)


def test_engine_is_pure():
    import app.engine as engine_module

    assert_engine_is_pure(engine_module, also_ban=("random",))


def test_the_default_trace_is_pinned():
    """Every number and id of the session, as a digest. Prose is left out so
    a copy edit does not move it; a change to any load, torque, moment or lit
    region does."""
    rows = []
    for s in simulate():
        d = s.model_dump(by_alias=True)
        d.pop("description")
        if d["offered"]:
            for c in d["offered"]["checks"]:
                c.pop("text")
            d["offered"].pop("printed")
        rows.append(d)
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    assert digest == PINNED, digest


PINNED = "7ddb2795890fe33a9498def46595e9373800755a297b5f8c55baf8979f34209b"


# --- the one idea -----------------------------------------------------------


def test_no_monitor_drifts_on_any_settled_step():
    """The hero claim, recomputed per arm through arm.py."""
    for s in simulate():
        drifting = [
            a.id for a in s.arms
            if a.monitor is not None and arm.drift(a.mass_kg, a.setting, a.theta_deg) != "holds"
        ]
        assert s.monitors_drifting == len(drifting), s.step
        assert s.settled == (not drifting)
        if s.phase not in WRONG_TENSION:
            assert drifting == [], (s.step, drifting)


def test_exactly_the_two_wrong_tension_steps_drift_and_in_opposite_directions():
    trace = simulate()
    unsettled = [s for s in trace if s.monitors_drifting > 0]
    assert [s.phase for s in unsettled] == ["mount", "swap"]
    for s in unsettled:
        assert s.monitors_drifting == 1 and not s.settled
        left = s.arms[0]
        assert left.drift == WRONG_TENSION[s.phase]
    rises, sinks = unsettled
    assert rises.arms[0].net_torque_nm > 1.0 and sinks.arms[0].net_torque_nm < -1.0
    assert rises.arms[0].setting_kg == SHIPPED_SETTING_KG > rises.arms[0].mass_kg
    assert sinks.arms[0].setting_kg == MONITOR.panel_kg < sinks.arms[0].mass_kg == 10.0


def test_setting_the_tension_is_what_stops_each_drift():
    """Between a wrong-tension step and the next, only the setting changes."""
    trace = simulate()
    for wrong, fixed in [(1, 2), (7, 8)]:
        a, b = trace[wrong].arms[0], trace[fixed].arms[0]
        assert trace[fixed].phase in ("tension", "retension")
        assert (a.monitor, a.mass_kg, a.theta_deg, a.reach_m) == (b.monitor, b.mass_kg, b.theta_deg, b.reach_m)
        assert a.setting_kg != b.setting_kg == b.mass_kg
        assert a.drift != "holds" and b.drift == "holds" and b.net_torque_nm == 0.0


def test_the_mounted_ledger_closes_on_every_step():
    for s in simulate():
        mounted = sum(1 for a in s.arms if a.monitor is not None)
        assert s.monitors_mounted == mounted
        assert s.monitors_mounted == s.monitors_holding + s.monitors_drifting, s.step
        for a in s.arms:
            assert (a.drift == "empty") == (a.monitor is None)


def test_every_load_is_inside_dells_range_and_every_setting_inside_the_screws():
    for s in simulate():
        for a in s.arms:
            assert arm.LOAD_MIN_KG <= a.setting_kg <= arm.LOAD_MAX_KG
            assert a.setting == pytest.approx(arm.setting_for(a.setting_kg))
            assert 1.0 <= a.anchor_offset <= arm.range_ratio() + 1e-3
            if a.monitor is not None:
                assert arm.LOAD_MIN_KG <= a.mass_kg <= arm.LOAD_MAX_KG


def test_each_arms_torques_are_arm_pys():
    for s in simulate():
        for a in s.arms:
            assert a.weight_torque_nm == pytest.approx(arm.weight_torque(a.mass_kg, a.theta_deg), abs=1e-4)
            assert a.spring_torque_nm == pytest.approx(arm.spring_torque(a.setting, a.theta_deg), abs=1e-4)
            assert a.hold_band_kg == pytest.approx(arm.hold_band_kg(a.theta_deg), abs=1e-4)
            if a.monitor is not None:
                assert a.net_torque_nm == pytest.approx(a.spring_torque_nm - a.weight_torque_nm, abs=2e-4)
                assert len(a.curve) == 9
                for p in a.curve:
                    assert p.weight_nm == pytest.approx(arm.weight_torque(a.mass_kg, p.theta_deg), abs=1e-3)
                    assert p.spring_nm == pytest.approx(arm.spring_torque(a.setting, p.theta_deg), abs=1e-3)
            else:
                assert a.curve == [] and a.mass_kg == 0


# --- the swing --------------------------------------------------------------


def test_the_swing_reaches_both_ends_of_travel_and_holds_at_both():
    top, bottom = _by_phase("swing")
    assert top.arms[0].theta_deg == pytest.approx(arm.swing_deg(), abs=1e-3)
    assert bottom.arms[0].theta_deg == pytest.approx(-arm.swing_deg(), abs=1e-3)
    assert round(top.arms[0].theta_deg, 1) == 32.1
    for s in (top, bottom):
        assert s.arms[0].drift == "holds" and s.monitors_drifting == 0
        assert s.arms[0].hold_band_kg > arm.hold_band_kg(0)
    # Weight torque is smaller at the ends than level, and the spring's with it.
    level = _by_phase("tension")[0].arms[0]
    assert top.arms[0].weight_torque_nm < level.weight_torque_nm
    assert top.arms[0].spring_torque_nm == pytest.approx(top.arms[0].weight_torque_nm, abs=1e-4)


def test_the_arm_is_level_on_every_step_outside_the_swing():
    for s in simulate():
        if s.phase != "swing":
            assert all(a.theta_deg == 0 for a in s.arms), s.step


# --- the desk ---------------------------------------------------------------


def test_the_clamp_ledger_closes_on_every_step():
    for s in simulate():
        left, right = s.arms
        mon = arm.monitor_moment(left.mass_kg, right.mass_kg, left.reach_m, right.reach_m)
        own = arm.arm_moment(left.reach_m, right.reach_m)
        assert s.monitor_moment_nm == pytest.approx(mon, abs=1e-3)
        assert s.arm_moment_nm == pytest.approx(own, abs=1e-3)
        assert s.pole_moment_nm == pytest.approx(s.monitor_moment_nm + s.arm_moment_nm, abs=1e-9)
        assert s.clamp_force_n == pytest.approx(arm.clamp_force(s.pole_moment_nm), abs=0.06)


def test_two_u2724d_at_full_reach_load_the_clamp_with_59_2_nm():
    (s,) = _by_phase("reach")
    assert [a.monitor for a in s.arms] == ["U2724D", "U2724D"]
    assert all(a.reach_m == 0.55 and a.mass_kg == 4.49 for a in s.arms)
    assert round(s.pole_moment_nm, 1) == 59.2
    assert (round(s.monitor_moment_nm, 1), round(s.arm_moment_nm, 1)) == (48.5, 10.8)


def test_both_arms_at_dells_limit_load_the_clamp_with_118_7_nm_and_1_19_kn():
    (s,) = _by_phase("limit")
    assert [a.mass_kg for a in s.arms] == [10.0, 10.0]
    assert [a.monitor for a in s.arms] == [LIMIT_LABEL, LIMIT_LABEL]
    assert all(a.setting == 1.0 and a.drift == "holds" for a in s.arms)
    assert round(s.pole_moment_nm, 1) == 118.7
    assert round(s.clamp_force_n / 1000, 2) == 1.19
    assert s.pole_moment_nm == max(t.pole_moment_nm for t in simulate())


def test_the_moment_never_falls_as_the_session_adds_load_and_reach():
    moments = [s.pole_moment_nm for s in simulate()]
    assert moments == sorted(moments)
    assert moments[0] > 0, "the empty arms already weigh on the clamp"
    assert simulate()[0].monitor_moment_nm == 0


def test_pulling_forward_doubles_the_moment_and_changes_no_balance():
    (before,), (after,) = _by_phase("second"), _by_phase("reach")
    assert after.pole_moment_nm == pytest.approx(2 * before.pole_moment_nm, abs=2e-3)
    assert [a.drift for a in before.arms] == [a.drift for a in after.arms] == ["holds", "holds"]


def test_the_desk_is_the_same_30_mm_desk_throughout_and_inside_the_quoted_limit():
    assert {s.desk_mm for s in simulate()} == {DESK_MM} == {30.0}
    assert arm.desk_fits(DESK_MM)


# --- the refusal ------------------------------------------------------------


def test_the_39_inch_monitor_is_refused_on_size_alone():
    (s,) = _by_phase("refused")
    row = s.offered
    assert row.model == OFFERED.model == "AW3926QW" and row.twin == "DellAlienwareOLED39"
    assert row.verdict == "out"
    passes = {c.id: c.passes for c in row.checks}
    assert passes == {"size": False, "vesa": True, "weight": True}
    assert (row.panel_kg, row.diagonal_in) == (7.76, 38.9)
    assert row.source_url.startswith("https://www.dell.com/") and row.read_on == "2026-12-17"


def test_offering_a_monitor_mounts_nothing():
    trace = simulate()
    before, after = trace[-2], trace[-1]
    assert after.phase == "refused"
    assert [a.model_dump() for a in after.arms] == [a.model_dump() for a in before.arms]
    assert after.pole_moment_nm == before.pole_moment_nm
    assert all(s.offered is None for s in trace[:-1])


# --- the tables served beside the trace -------------------------------------


def test_the_fit_table_covers_every_mount_record_and_matches_arm_fits():
    rows = {r.model: r for r in fit_table()}
    assert list(rows) == list(RECORDS)
    for model, record in RECORDS.items():
        row = rows[model]
        assert row.verdict == arm.fits(record).verdict
        assert row.panel_kg == record.panel_kg and row.diagonal_in == record.diagonal_in
        assert row.source_url == record.source_url and row.printed == record.printed
        assert row.twin == TWIN_OF.get(model, "")
    assert rows["U2724D"].verdict == "fits" and rows["U2724D"].twin == ""
    assert rows["U3225QE"].size_limits_disagree and rows["U3225QE"].verdict == "fits-by-one-limit"
    assert rows["UP3221Q"].vesa == "not stated on the page read"


def test_every_twin_named_in_the_fit_table_carries_that_record():
    """The fit table reads the same records the monitor twins carry."""
    import importlib.util
    import pathlib

    repo = pathlib.Path(__file__).resolve().parents[3]
    for model, twin in TWIN_OF.items():
        path = repo / twin / "backend" / "app" / "mount.py"
        spec = importlib.util.spec_from_file_location(f"_arm_reads_{twin}", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        assert RECORDS[model] in mod.MOUNTS.values(), (model, twin)


def test_the_figures_table_keeps_the_three_kinds_apart():
    rows = {r.id: r for r in figures()}
    assert {r.status for r in rows.values()} == {"read", "quoted", "estimate"}
    assert {i for i, r in rows.items() if r.status == "quoted"} == {"height", "depth", "clamp", "grommet"}
    assert {i for i, r in rows.items() if r.status == "estimate"} == {
        "upper-arm", "friction", "reach", "arm-mass", "plate"}
    assert rows["size-table"].value == "19 to 27 in." and rows["size-text"].value == "19 to 34 in."
    assert rows["load-min-text"].value == "4.8 lb" and rows["load-min-table"].value.startswith("4.90 lb")
    for r in rows.values():
        assert r.source.strip() and r.printed.strip(), r.id


def test_the_bounds_are_the_pinned_values():
    values = {b.id: b.value for b in bounds()}
    assert values == {
        "range": "4.55 to 1",
        "band": "±0.408 kg",
        "swing": "±32.1°",
        "pair": "59.2 N·m",
        "worst": "118.7 N·m",
        "clamp": "1.19 kN",
    }
    assert all(b.formula.strip() for b in bounds())


# --- the prose says whose number is whose -----------------------------------


def test_every_step_that_quotes_an_estimate_says_so():
    for s in simulate():
        text = s.description
        if "N·m" in text and s.phase in ("reach", "limit"):
            assert "estimate" in text, s.step
        if s.phase in ("reach", "limit"):
            assert "does not claim a desk will or will not carry" in text, s.step


def test_the_steps_that_name_the_spring_say_it_is_not_dells_stated_design():
    mount, tension = _by_phase("mount")[0], _by_phase("tension")[0]
    assert "not Dell's stated design" in mount.description
    assert "the mechanism is the twin's model" in tension.description
    assert "invented for the example" in mount.description


def test_the_refusal_shows_both_of_dells_size_limits():
    (s,) = _by_phase("refused")
    assert "27 in." in s.description and "34 in." in s.description


def test_the_session_mounts_the_u2724d_at_dells_weight():
    assert MONITOR.model == "U2724D" and MONITOR.panel_kg == 4.49
    first = _by_phase("mount")[0].arms[0]
    assert (first.monitor, first.mass_kg) == ("U2724D", 4.49)
