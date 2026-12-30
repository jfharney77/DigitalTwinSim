"""Three device-class rows: the Dell 16 Plus 2-in-1 (DCI-317), the Pro Max 14
Premium (DCI-292) and the Pro 14 Essential (DCI-287).

Each block pins the catalog item's figures beside what the engine gives, and
says where the two part company.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import constants as constants_module
from app import d16p, devices, pmp14, pv14, sheets
from app.constants import POSTURE_RULES, value as C
from app.engine import (
    capped_clock,
    render_rate_pct,
    simulate,
    sink_available_w,
    skin_ceiling_w,
    skin_resistance,
    thermal_budget_w,
)
from app.main import app
from app.models import DeviceConfig, Environment, Scenario, SimEvent, Workload
from app.presets import (
    CONFIG_PRESETS,
    D16P_2IN1,
    GUIDED_SCENARIOS,
    OFFICE,
    PM14_130W,
    PMP14_1000_130W,
    PMP14_2000_100W,
    PMP14_2000_130W,
    PV14_30W,
    PV14_45W,
    PV14_65W,
    PV14_100W,
    STRESS,
    TURBO,
)
from app.validation import validate
from twinkit.testing import assert_engine_is_pure

BY_ID = {g.id: g for g in GUIDED_SCENARIOS}
PRESETS = {p.id: p for p in CONFIG_PRESETS}


def run(scenario: Scenario):
    return simulate(scenario)


# --- shared ------------------------------------------------------------------

@pytest.mark.parametrize("module", [sheets, devices, d16p, pmp14, pv14])
def test_the_new_modules_are_pure(module):
    assert_engine_is_pure(module)


@pytest.mark.parametrize("sheet", list(devices.SHEETS.values()), ids=list(devices.SHEETS))
def test_every_figure_names_its_source_and_estimates_say_so(sheet):
    for name, f in sheet.facts.items():
        assert f.source.strip(), name
        if f.estimated:
            assert f.source.startswith("estimate"), name
        elif sheet.id == "charge-curve":
            # Dell's two times, read when the rule became the default.
            assert "read 2026-12-29" in f.source, name
        elif f.source.startswith("quoted, not re-read"):
            # A figure a page refused to serve on the build day (DCI-305,
            # 282, 297): it says who read it and when, and is never worded
            # as read today.
            assert "read 2026-12-19" not in f.source, name
            assert "2026-12-1" in f.source, name
        else:
            assert "read 2026-12-19" in f.source, name
            assert any(s in f.source for s in ("dell.com", "Intel", "NVIDIA")), name
    assert sheet.not_published and sheet.notes
    assert set(sheet.preset_ids) <= set(PRESETS)
    assert sheet.scenario_id in BY_ID
    assert BY_ID[sheet.scenario_id].scenario.config == PRESETS[sheet.preset_ids[0]].config


def test_unset_rows_leave_older_bodies_and_traces_alone():
    """The new fields are absent from the wire while unset, and a config that
    sets none of them runs as it did."""
    body = Scenario().model_dump(by_alias=True)
    for key in ("restW", "chassisBudgetW", "convertible", "shellAreaMm2", "gpuCores",
                "sinkMinW", "sinkMaxW"):
        assert key not in body["config"], key
    assert "posture" not in body["environment"]
    assert "posture" not in SimEvent(at_s=1, action="unplug").model_dump(by_alias=True)
    trace, _, _ = run(Scenario(duration_s=30))
    step = trace[5].model_dump(by_alias=True)
    for key in ("posture", "postureBudgetW", "touchedMaterial", "governingLimit",
                "gpuClockPct", "renderRatePct", "adapterAvailableW"):
        assert key not in step, key


def test_the_devices_route():
    c = TestClient(app)
    r = c.get("/api/devices").json()
    assert [d["id"] for d in r["devices"]] == list(devices.SHEETS)
    assert set(r["postureRules"]) == set(POSTURE_RULES)
    for d in r["devices"]:
        assert d["notPublished"] and d["facts"] and d["tables"]
    labels = {k: f["label"] for d in r["devices"] for k, f in d["facts"].items()}
    assert labels["cpuBaseW"] == "CPU base" and labels["rtx2000PriceUsd"] == "RTX PRO 2000 price"
    assert labels["chargingCeilingW"] == "Charging ceiling" and labels["priceGbp"] == "Price"
    names = {p["id"] for p in c.get("/api/presets/configs").json()}
    for d in r["devices"]:
        assert set(d["presetIds"]) <= names
    assert {d["scenarioId"] for d in r["devices"]} <= {s["id"] for s in c.get("/api/scenarios").json()}


# --- DCI-317: the posture sets the watts ---------------------------------------

def test_dci317_the_first_pass_table():
    """17 / 17 / 17 / 11.9 / 9.4 W, the factors named as estimates."""
    want = {"desk": 17.0, "tent": 17.0, "stand": 17.0, "lap": 11.9, "tablet-held": 9.35}
    for posture, w in want.items():
        assert d16p.posture_budget_w(posture) == pytest.approx(w)
        assert thermal_budget_w(D16P_2IN1, Environment(posture=posture)) == pytest.approx(w)
        assert POSTURE_RULES[posture].estimated and "estimate" in POSTURE_RULES[posture].source
    assert round(d16p.posture_budget_w("tablet-held"), 1) == 9.4          # the item's "9.4 W"
    assert d16p.posture_budget_w("tablet-held") - d16p.F("cpu_min_assured_w") == pytest.approx(1.35)
    assert d16p.floor_factor() == pytest.approx(8 / 17)                   # the item's 0.47
    assert POSTURE_RULES["lap"].budget_factor == C("on_lap_budget_factor")


def test_dci317_first_touch_caps_from_the_material_rows():
    """46 °C first touch, skin at 33 °C: about 46.6 °C on aluminium and 77 °C
    on ABS (76.6 by the table's rows)."""
    al = d16p.surface_at_first_touch_cap(d16p.material_effusivity("aluminium"))
    abs_ = d16p.surface_at_first_touch_cap(d16p.material_effusivity("abs"))
    assert al == pytest.approx(46.64, abs=0.01)
    assert abs_ == pytest.approx(76.59, abs=0.01)
    assert round(abs_) == 77


def test_dci317_the_preset_states_only_what_dell_states():
    cfg = D16P_2IN1
    assert (cfg.cpu_pl1_w, cfg.cpu_pl2_w, cfg.battery_wh) == (17, 37, 64)
    assert cfg.convertible and cfg.shell.underside == "aluminium"
    assert cfg.shell.palm_rest == "not-stated"      # "plastic", polymer not named
    assert d16p.FACTS["adapter_w"].estimated and d16p.FACTS["desk_budget_w"].estimated
    assert not [v for v in validate(Scenario(config=cfg)) if v.level == "error"]


def test_dci317_fold_it_back():
    g = BY_ID["fold-it-back"]
    trace, log, _ = run(g.scenario)
    at = {t: trace[t] for t in (100, 200, 400, 590)}
    assert [at[t].posture for t in at] == ["desk", "tent", "tablet-held", "lap"]
    assert [at[t].governing_limit for t in at] == [
        "base-power", "base-power", "posture-budget", "posture-budget"]
    assert [at[t].cpu_power_w for t in at] == [17.0, 17.0, 9.4, 11.9]
    assert at[400].cpu_power_w >= d16p.F("cpu_min_assured_w")
    assert at[400].touched_material == "aluminium" and at[100].touched_material is None
    assert at[400].pl_state == "budget-limited" and at[100].pl_state == "pl1"
    # The step text names the touched material and says the factor is an estimate.
    held = next(e for e in log if e.t == 240)
    assert "aluminium base cover" in held.message and "an estimate" in held.message
    # The skin cap never acts here, and the trace says which limit does.
    assert max(s.skin_temp_c for s in trace) < C("skin_cap_c") - 15
    assert {v.rule_id: v.level for v in validate(g.scenario)}["posture"] == "warning"


@pytest.mark.parametrize("posture", sorted(POSTURE_RULES))
def test_dci317_lowering_a_factor_never_raises_sustained_power(posture, monkeypatch):
    def sustained(factor: float) -> float:
        rule = POSTURE_RULES[posture]._replace(budget_factor=factor)
        monkeypatch.setitem(constants_module.POSTURE_RULES, posture, rule)
        trace, _, _ = run(Scenario(
            config=D16P_2IN1, workload=Workload(cpu_pct=58),
            environment=Environment(posture=posture), duration_s=120,
        ))
        return trace[-1].cpu_power_w

    factors = [1.0, 0.9, 0.8, 0.7, 0.6, 0.55, 0.5, 0.47, 0.4, 0.3]
    watts = [sustained(f) for f in factors]
    assert all(b <= a for a, b in zip(watts, watts[1:])), watts
    # Below Intel's floor the allocator still leaves the CPU its 8 W.
    assert watts[-1] == 8.0


def test_dci317_on_lap_is_the_lap_posture_and_a_clamshell_cannot_fold():
    lap_bool, _, _ = run(Scenario(config=D16P_2IN1, workload=Workload(cpu_pct=58),
                                  environment=Environment(on_lap=True), duration_s=120))
    lap_post, _, _ = run(Scenario(config=D16P_2IN1, workload=Workload(cpu_pct=58),
                                  environment=Environment(posture="lap"), duration_s=120))
    same = lambda tr: [s.model_dump(exclude={"posture", "posture_budget_w", "touched_material",
                                             "governing_limit"}) for s in tr]
    assert same(lap_bool) == same(lap_post)
    assert lap_bool[0].posture is None and lap_post[0].posture == "lap"
    # set-on-lap stays as an alias inside a posture run.
    alias, _, _ = run(Scenario(config=D16P_2IN1, environment=Environment(posture="desk"),
                               duration_s=20, events=[SimEvent(at_s=10, action="set-on-lap", value=1)]))
    assert alias[5].posture == "desk" and alias[15].posture == "lap"
    clam = Scenario(environment=Environment(posture="tent"))
    assert {v.rule_id: v.level for v in validate(clam)}["posture"] == "error"
    assert "posture" not in {v.rule_id for v in validate(Scenario())}


# --- DCI-292: the shell sets the watts -----------------------------------------

def test_dci292_footprints_and_the_ceiling_ratio():
    assert pmp14.area_mm2() == pytest.approx(65_990, abs=1)
    assert pmp14.reference_area_mm2() == pytest.approx(71_145, abs=1)
    assert C("skin_area_ref_mm2") == 71_145
    assert pmp14.ceiling_ratio() == pytest.approx(0.928, abs=0.001)
    assert 1 - pmp14.ceiling_ratio() == pytest.approx(0.072, abs=0.001)      # "7.2 % smaller"
    # The engine's ceiling is the same ratio, at any room temperature.
    for ambient in (22.0, 35.0):
        assert skin_ceiling_w(PMP14_1000_130W, ambient) / skin_ceiling_w(PM14_130W, ambient) == (
            pytest.approx(pmp14.ceiling_ratio(), abs=2e-4))
    assert skin_resistance(PM14_130W) == C("skin_r_th")


def test_dci292_capped_throughput():
    """1.17 +/- 0.01 for 3,328 against 2,560 cores at a = 2.5 while both are
    capped; 1.30 when neither is; 1.14 and 1.19 at a = 2 and 3."""
    n1, n2 = pmp14.F("rtx1000_cores"), pmp14.F("rtx2000_cores")
    assert (n1, n2) == (2560, 3328)
    assert pmp14.capped_lead(n2, n1) == pytest.approx(1.17, abs=0.01)
    assert pmp14.uncapped_lead(n2, n1) == pytest.approx(1.30)
    assert pmp14.capped_lead(n2, n1, 2.0) == pytest.approx(1.14, abs=0.005)
    assert pmp14.capped_lead(n2, n1, 3.0) == pytest.approx(1.19, abs=0.005)
    # The engine's rule, at any equal power under both ceilings...
    for p in (20.0, 38.0, 50.0, 88.0):
        assert render_rate_pct(n2, p) / render_rate_pct(n1, p) == pytest.approx(1.1705, abs=1e-3)
    # ...and with each card at its own clock ceiling.
    full1, full2 = pmp14.full_clock_w(n1), pmp14.full_clock_w(n2)
    assert (round(full1, 1), round(full2, 1)) == (88.5, 115.0)
    assert capped_clock(n1, full1) == capped_clock(n2, full2) == 1.0
    assert render_rate_pct(n2, full2) / render_rate_pct(n1, full1) == pytest.approx(1.30)
    assert render_rate_pct(n1, 500.0) == 100.0
    # $300 for 17 points.
    assert pmp14.F("rtx2000_price_usd") - pmp14.F("rtx1000_price_usd") == 300
    assert pmp14.dollars_per_point() == pytest.approx(17.6, abs=0.1)


def test_dci292_the_presets_differ_only_where_they_say():
    a, b, c = PMP14_1000_130W, PMP14_2000_130W, PMP14_2000_100W
    diff = lambda x, y: {k for k in DeviceConfig.model_fields if getattr(x, k) != getattr(y, k)}
    assert diff(a, b) == {"gpu_cores"}
    assert diff(b, c) == {"charger_w"}
    assert diff(a, PM14_130W) == {"shell_area_mm2", "gpu_cores"}
    assert pmp14.F("rtx2000_min_w") <= a.gpu_tgp_w <= pmp14.F("rtx_max_w")
    assert pmp14.FACTS["gpu_configured_w"].estimated


def test_dci292_same_watts_wider_chip():
    g = BY_ID["same-watts-wider-chip"]
    assert g.compare_preset_id == "pmp14-2000-130w" and g.scenario.environment.ambient_c == 35
    t1, _, _ = run(g.scenario)
    t2, _, _ = run(g.scenario.model_copy(update={"config": PMP14_2000_130W}))
    ref, _, _ = run(g.scenario.model_copy(update={"config": PM14_130W}))
    # After five minutes both are skin-limited on the same GPU watts.
    for a, b in zip(t1[300:], t2[300:]):
        assert a.pl_state == b.pl_state == "skin-limited"
        assert abs(a.gpu_power_w - b.gpu_power_w) <= 1.0
        assert 1.15 <= b.render_rate_pct / a.render_rate_pct <= 1.19
    assert (t1[-1].gpu_power_w, t1[-1].render_rate_pct, t2[-1].render_rate_pct) == (38.0, 71.3, 83.5)
    # The smaller shell reaches the cap sooner than the Pro Max 14's.
    first = lambda tr: next(s.t for s in tr if s.pl_state == "skin-limited")
    assert (first(t1), first(ref)) == (266, 419)
    # What the item expected and the engine does not give: the clamped
    # machines do not rest in the footprint ratio, because the governor has
    # hysteresis and each rests below its own ceiling.
    heat = lambda tr: sum(s.system_power_w for s in tr[450:]) / len(tr[450:])
    assert heat(t1) / heat(ref) == pytest.approx(0.86, abs=0.01)
    assert heat(t1) < float(skin_ceiling_w(PMP14_1000_130W, 35.0))


def test_dci292_in_a_22_degree_room_the_skin_cap_does_not_bind():
    """The item's headline does not hold in this model at 22 °C: the system
    settles at 113 W against a skin ceiling of 223 W, and the adapter is the
    nearer limit."""
    for cfg in (PMP14_2000_130W, PMP14_2000_100W):
        trace, _, _ = run(Scenario(config=cfg, workload=STRESS, duration_s=900))
        assert not any(s.pl_state == "skin-limited" for s in trace)
        assert trace[-1].system_power_w == 113.1
    assert skin_ceiling_w(PMP14_2000_130W, 22.0) == pytest.approx(222.6, abs=0.1)
    small, _, _ = run(Scenario(config=PMP14_2000_100W, workload=STRESS, duration_s=300))
    assert small[-1].battery_discharge_w == pytest.approx(13.1)      # plugged in, and draining


# --- DCI-287: the charger in the drawer ------------------------------------------

SPEC_TABLE_MIN = {   # the catalog item's table, minutes from 10 to 80 %
    27: (1.8 * 60, 2.1 * 60, 5.4 * 60),
    30: (1.6 * 60, 1.8 * 60, 3.8 * 60),
    45: (58, 63, 91),
    65: (48, 52, 69),
    100: (48, 52, 69),
}


def test_dci287_the_charge_table():
    for charger, want in SPEC_TABLE_MIN.items():
        got = [pv14.minutes_to_pct(charger, w) for w in (6.0, 9.0, 20.0)]
        for g, w in zip(got, want):
            # The item assumed no limit from the pack; at 0.8 of 54 Wh per hour
            # (DCI-305) it takes 43.2 W at most, so its 48 min is 52.5 here.
            w = max(w, 52.5)
            # The item gives hours to one decimal below 45 W: 3 minutes each way.
            assert g == pytest.approx(w, abs=3.0 if charger < 45 else 1.0), (charger, got)
    assert pv14.minutes_to_pct(65, 9) == pv14.minutes_to_pct(100, 9)
    assert pv14.minutes_to_pct(20, 9) is None
    assert pv14.minutes_to_pct(30, 9) == pytest.approx(108.0)
    # The item's "from 45 to 65 W saves 10 to 22 minutes" is 5.7 at idle, where
    # the pack's own rate binds, and still 22.0 at 20 W.
    assert pv14.minutes_to_pct(45, 6) - pv14.minutes_to_pct(65, 6) == pytest.approx(5.7, abs=0.05)
    assert pv14.minutes_to_pct(45, 20) - pv14.minutes_to_pct(65, 20) == pytest.approx(22.0, abs=0.05)


def test_dci287_the_window_in_the_engine():
    assert [sink_available_w(PV14_30W, w) for w in (20.0, 27.0, 30.0, 53.0, 65.0, 100.0)] == [
        0.0, 27.0, 30.0, 53.0, 53.0, 53.0]
    assert sink_available_w(DeviceConfig(), 240.0) == 240.0
    for cfg in (PV14_30W, PV14_45W, PV14_65W, PV14_100W):
        assert (cfg.sink_min_w, cfg.sink_max_w, cfg.battery_wh) == (27, 53, 54)
        assert (cfg.cpu_pl1_w, cfg.cpu_pl2_w) == (15, 55)


def _charge_run(cfg, workload, seconds):
    return run(Scenario(config=cfg, workload=workload,
                        environment=Environment(start_charge_pct=10), duration_s=seconds))[0]


def test_dci287_office_on_30_w_reaches_80_percent_in_108_minutes():
    trace = _charge_run(PV14_30W, OFFICE, 6700)
    assert trace[100].system_power_w == 9.0 and trace[100].charge_w == 21.0
    t80 = next(s.t for s in trace if s.battery_pct >= 80)
    assert t80 / 60 == pytest.approx(108, abs=2)
    assert t80 / 60 == pytest.approx(pv14.minutes_to_pct(30, 9.0), abs=1)


def test_dci287_from_65_w_up_the_charger_makes_no_difference():
    a = _charge_run(PV14_65W, OFFICE, 3300)
    b = _charge_run(PV14_100W, OFFICE, 3300)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    assert a[100].adapter_available_w == 53.0 and a[100].charge_w == 43.2
    t80 = next(s.t for s in a if s.battery_pct >= 80)
    assert t80 / 60 == pytest.approx(pv14.minutes_to_pct(65, 9.0), abs=1)
    c = _charge_run(PV14_45W, OFFICE, 4000)
    assert next(s.t for s in c if s.battery_pct >= 80) > t80


def test_dci287_a_turbo_burst_draws_on_the_pack_on_any_charger():
    """The item's arithmetic is 55 + 10 - 53 = 12 W from the pack. The engine
    carries 5 W for the rest of the laptop at every load, so it gives 7 W."""
    assert pv14.turbo_battery_w(100) == 12 and pv14.turbo_battery_w(27) == 38
    assert pv14.turbo_battery_w(100, rest_w=pv14.F("rest_of_system_w")) == 7
    for cfg, want in ((PV14_100W, 7.1), (PV14_30W, 30.1)):
        trace, _, _ = run(Scenario(config=cfg, workload=TURBO,
                                   environment=Environment(start_charge_pct=50), duration_s=40))
        burst = [s for s in trace if s.pl_state == "pl2-boost"]
        assert len(burst) == 28 and all(s.cpu_power_w == 55.0 for s in burst)
        assert all(s.battery_discharge_w == want for s in burst[1:]), cfg.charger_w
        assert trace[-1].battery_discharge_w == 0      # back at 15 W, the charger carries it


def test_dci287_the_charger_in_the_drawer():
    g = BY_ID["charger-in-the-drawer"]
    trace, log, _ = run(g.scenario)
    took = {t: trace[t].adapter_available_w for t in (60, 300, 450, 550)}
    assert took == {60: 30.0, 300: 53.0, 450: 53.0, 550: 0.0}
    assert (trace[60].charge_w, trace[300].charge_w, trace[450].charge_w) == (21.0, 43.2, 43.2)
    assert (trace[130].battery_discharge_w, trace[340].battery_discharge_w) == (30.1, 7.1)
    # Under the floor: nothing from the wall, the pack carries the laptop,
    # and the log says the behaviour is the model's.
    assert trace[550].ac_input_w == 0 and trace[550].battery_discharge_w == trace[550].system_power_w
    floor = next(e for e in log if e.t == 510 and e.severity == "warning")
    assert "27 W floor" in floor.message and "not published" in floor.message
    rules = {v.rule_id: v for v in validate(g.scenario)}
    assert rules["charging-window"].level == "ok"
    over = {v.rule_id: v for v in validate(Scenario(config=PV14_100W))}["charging-window"]
    assert over.level == "warning" and "takes 53 W" in over.message
    assert "charging-window" not in {v.rule_id for v in validate(Scenario())}
