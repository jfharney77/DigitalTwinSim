"""PSU hot spare (DCI-065): one supply of a 1+1 pair carries the load and
the other sleeps, with Dell's default wake and sleep thresholds.

The acceptance checks of the item, as tests: shared mode is untouched; the
spec's worked table reproduces from the twin's own curve; hot spare never
costs wall watts below the sleep threshold when the sleeper draws nothing;
a ramp up and down through the band wakes at the top and sleeps at the
bottom, logged; the wall identity holds with the sleep draw; a failed
active supply is covered in the same tick.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.constants import CONSTANTS, value as C
from app.engine import (
    hot_spare_break_even_w,
    hot_spare_configured,
    hot_spare_saving_w,
    pair_wall_power,
    psu_efficiency,
    simulate,
)
from app.main import app
from app.models import (
    PSU_CAPACITIES,
    Scenario,
    ServerConfig,
    SimEvent,
    SimState,
    SpareSimState,
    Workload,
)
from app.presets import BALANCED, DATABASE, GPU_NODE, GUIDED_SCENARIOS
from app.validation import validate

GUIDED = {g.id: g.scenario for g in GUIDED_SCENARIOS}
SPARE = BALANCED.model_copy(update={"psu_mode": "hot-spare"})

# The spec's table, 1400 W supplies: DC, shared wall, hot-spare wall.
TABLE = [
    (150, 171.1, 166.1),
    (250, 279.4, 268.4),
    (400, 436.1, 423.0),
    (560, 595.7, 587.4),
    (700, 742.0, 729.2),
]


def _w(cpu: int) -> Workload:
    return Workload(cpu_pct=cpu, mem_pct=75, storage_pct=70)


def _both_healthy(s: SimState) -> bool:
    return s.powered_on and s.alive_psus == 2


# --- shared mode is what it was ---------------------------------------------

def test_shared_is_the_default_and_emits_the_old_state():
    cfg = ServerConfig()
    assert cfg.psu_mode == "shared" and cfg.primary_psu == "psu-a"
    assert cfg.psu_sleep_w == CONSTANTS["psu_sleep_w"].value == 0
    trace, _, _ = simulate(Scenario(config=BALANCED, workload=DATABASE, duration_s=60))
    assert all(type(s) is SimState for s in trace)
    assert "spare_awake" not in trace[0].model_dump()


def test_a_default_build_serializes_as_it_did_before_hot_spare():
    keys = {"psuMode", "primaryPsu", "psuSleepW"}
    assert not keys & set(BALANCED.model_dump(by_alias=True))
    assert not {"psu_mode", "primary_psu", "psu_sleep_w"} & set(BALANCED.model_dump())
    for patch in ({"psu_mode": "hot-spare"}, {"primary_psu": "psu-b"}, {"psu_sleep_w": 2}):
        cfg = BALANCED.model_copy(update=patch)
        dumped = cfg.model_dump(by_alias=True)
        assert keys <= set(dumped)
        assert ServerConfig.model_validate(dumped) == cfg
    assert ServerConfig.model_validate(BALANCED.model_dump(by_alias=True)) == BALANCED
    client = TestClient(app)
    for preset in client.get("/api/presets/configs").json():
        assert not keys & set(preset["config"])
    spare = next(g for g in client.get("/api/scenarios").json() if g["id"] == "hot-spare")
    assert spare["scenario"]["config"]["psuMode"] == "hot-spare"


def test_shared_mode_wire_format_has_no_hot_spare_fields():
    client = TestClient(app)
    body = Scenario(config=BALANCED, workload=DATABASE, duration_s=30)
    shared = client.post("/api/simulate", json=body.model_dump(by_alias=True)).json()
    assert not {"spareAwake", "psuLoadsPct", "psuStatus"} & set(shared["trace"][0])
    assert all(v["ruleId"] != "hot-spare" for v in shared["validations"])
    spare = client.post("/api/simulate", json=body.model_copy(
        update={"config": SPARE}).model_dump(by_alias=True)).json()
    tick = spare["trace"][-1]
    assert tick["spareAwake"] is False
    assert tick["psuStatus"] == ["active", "asleep"]
    assert tick["psuLoadsPct"][1] == 0 and tick["psuLoadsPct"][0] == tick["psuLoadPct"]


def test_the_mode_changes_only_the_wall_side():
    """DC, temperatures and fans are the same tick for tick; hot spare
    moves wall power, the efficiency point and the load readout."""
    wall = {"ac_power_w", "psu_efficiency", "psu_load_pct"}
    for sc in (GUIDED["hot-spare"],
               Scenario(config=SPARE, workload=DATABASE, duration_s=300,
                        events=[SimEvent(at_s=150, action="kill-psu")])):
        hot, _, hsum = simulate(sc)
        shared, _, ssum = simulate(sc.model_copy(update={
            "config": sc.config.model_copy(update={"psu_mode": "shared"})}))
        for a, b in zip(hot, shared):
            da, db = a.model_dump(), b.model_dump()
            assert {k: v for k, v in da.items() if k in db and k not in wall} == \
                   {k: v for k, v in db.items() if k not in wall}, a.t
        assert hsum.peak_dc_w == ssum.peak_dc_w


def test_hot_spare_needs_a_redundant_pair():
    for patch in ({"psu_count": 1, "redundancy": "1+0"}, {"redundancy": "1+0"}):
        cfg = SPARE.model_copy(update=patch)
        assert not hot_spare_configured(cfg)
        sc = Scenario(config=cfg, workload=DATABASE, duration_s=60)
        plain = sc.model_copy(update={
            "config": cfg.model_copy(update={"psu_mode": "shared"})})
        assert [s.model_dump() for s in simulate(sc)[0]] == \
               [s.model_dump() for s in simulate(plain)[0]]
        rule = [v for v in validate(sc) if v.rule_id == "hot-spare"]
        assert [v.level for v in rule] == ["warning"]
    ok = [v for v in validate(Scenario(config=SPARE)) if v.rule_id == "hot-spare"]
    assert [v.level for v in ok] == ["ok"]
    assert "700 W" in ok[0].message and "560 W" in ok[0].message


# --- the arithmetic ----------------------------------------------------------

@pytest.mark.parametrize("dc,shared,spare", TABLE)
def test_the_specs_table_reproduces_within_a_tenth_of_a_watt(dc, shared, spare):
    assert pair_wall_power(dc, 1400, asleep=False) == pytest.approx(shared, abs=0.1)
    assert pair_wall_power(dc, 1400, asleep=True) == pytest.approx(spare, abs=0.1)


def test_the_400_w_row_is_13_w_and_about_115_kwh_a_year():
    saved = hot_spare_saving_w(400, 1400)
    assert saved == pytest.approx(13.2, abs=0.1)
    assert saved * 8760 / 1000 == pytest.approx(115, abs=1)
    assert psu_efficiency(400 / 2800) == pytest.approx(0.917, abs=0.001)
    assert psu_efficiency(400 / 1400) == pytest.approx(0.946, abs=0.001)


def test_at_900_w_the_spare_is_awake_and_the_modes_agree():
    """Above the wake threshold a sleeping spare would cost wall watts
    (951.7 W against 949.3 W), which is why the default wakes it."""
    assert hot_spare_saving_w(900, 1400) < 0
    sc = Scenario(
        config=GPU_NODE.model_copy(update={"psu_mode": "hot-spare", "psu_capacity_w": 1400}),
        workload=Workload(cpu_pct=60, gpu_pct=60), duration_s=120)
    hot, _, _ = simulate(sc)
    shared, _, _ = simulate(sc.model_copy(update={
        "config": sc.config.model_copy(update={"psu_mode": "shared"})}))
    assert hot[-1].dc_power_w > 700 and hot[-1].spare_awake
    assert hot[-1].ac_power_w == shared[-1].ac_power_w


@pytest.mark.parametrize("cap", PSU_CAPACITIES)
def test_hot_spare_never_costs_wall_watts_below_the_sleep_threshold(cap):
    """Acceptance: with a free sleeper, hot-spare wall power is at or below
    shared wall power for every DC load below 0.4 x capacity."""
    top = int(2 * C("psu_hot_spare_sleep_fraction") * cap)
    for dc in range(1, top):
        assert pair_wall_power(dc, cap, asleep=True) <= \
               pair_wall_power(dc, cap, asleep=False) + 1e-9, dc


@pytest.mark.parametrize("cap", PSU_CAPACITIES)
@pytest.mark.parametrize("sleep_w", [1, 3, 5])
def test_break_even_is_the_first_load_at_which_the_sleeper_pays(cap, sleep_w):
    be = hot_spare_break_even_w(cap, sleep_w)
    assert 1 < be < C("psu_hot_spare_wake_fraction") * cap
    assert hot_spare_saving_w(be, cap, sleep_w) >= 0
    assert hot_spare_saving_w(be - 1, cap, sleep_w) < 0
    # A hungrier sleeper needs a heavier load before it pays.
    assert hot_spare_break_even_w(cap, sleep_w + 1) > be


def test_break_even_edges():
    assert hot_spare_break_even_w(1400, 0) == 0
    # 20 W is more than the curve ever saves on 1400 W supplies: it never
    # pays, and the answer is the wake threshold.
    assert hot_spare_break_even_w(1400, 20) == 700
    assert hot_spare_break_even_w(1400, 3) == 115
    assert hot_spare_break_even_w(1400, 5) == 152


# --- the state machine --------------------------------------------------------

def test_ramp_up_then_down_wakes_at_the_top_and_sleeps_at_the_bottom():
    """Acceptance: the guided run crosses 560 to 700 W both ways. The 90%
    step sits inside the band twice and the spare's state differs."""
    trace, log, summary = simulate(GUIDED["hot-spare"])
    assert all(isinstance(s, SpareSimState) for s in trace)
    assert not summary.shutdown
    cap = 1400
    wake_w, sleep_w = 0.5 * cap, 0.4 * cap

    up, down = trace[299], trace[659]
    assert sleep_w < up.dc_power_w < wake_w and sleep_w < down.dc_power_w < wake_w
    assert abs(up.dc_power_w - down.dc_power_w) < 1
    assert not up.spare_awake and down.spare_awake
    assert up.psu_status == ["active", "asleep"]
    assert down.psu_status == ["active", "active"]
    # Same DC, about 10 W apart at the wall: one supply at 44% against two at 22%.
    assert 9 < down.ac_power_w - up.ac_power_w < 11

    wakes = [e for e in log if "woke" in e.message]
    sleeps = [e for e in log if "back to sleep" in e.message]
    assert [e.t for e in wakes] == [300] and [e.t for e in sleeps] == [660]
    assert trace[300].dc_power_w > wake_w and trace[300].spare_awake
    assert trace[660].dc_power_w < sleep_w and not trace[660].spare_awake
    assert "PSU 2" in wakes[0].message and "50%" in wakes[0].message
    assert "20%" in sleeps[0].message


@pytest.mark.parametrize("cap", [800, 1100, 1400])
def test_state_obeys_both_thresholds_on_every_tick(cap):
    sc = GUIDED["hot-spare"].model_copy(update={
        "config": SPARE.model_copy(update={"psu_capacity_w": cap})})
    trace, _, _ = simulate(sc)
    seen = set()
    for prev, s in zip(trace, trace[1:]):
        if not _both_healthy(s):
            continue
        seen.add(s.spare_awake)
        # Asleep is only possible at or below the wake load, awake only at
        # or above the sleep load (rounding of the reported DC allowed).
        if s.spare_awake:
            assert s.dc_power_w >= 0.4 * cap - 0.06, s.t
            assert s.psu_loads_pct[0] == s.psu_loads_pct[1] == s.psu_load_pct
        else:
            assert s.dc_power_w <= 0.5 * cap + 0.06, s.t
        # Inside the band the state is the previous tick's: history decides.
        if 0.4 * cap + 0.06 < s.dc_power_w < 0.5 * cap - 0.06 and _both_healthy(prev):
            assert s.spare_awake == prev.spare_awake, s.t
    assert seen == {True, False}


@pytest.mark.parametrize("sleep_w", [0.0, 4.0])
def test_wall_identity_holds_every_tick_with_the_sleep_draw(sleep_w):
    """ac == dc / eta + sleep: the sleeper's draw is added at the wall and
    only while a supply is asleep. Tolerance is the rounding of the three
    reported figures."""
    sc = GUIDED["hot-spare"].model_copy(update={
        "config": SPARE.model_copy(update={"psu_sleep_w": sleep_w})})
    trace, _, _ = simulate(sc)
    asleep_ticks = 0
    for s in trace:
        asleep = "asleep" in s.psu_status
        asleep_ticks += asleep
        frac = s.dc_power_w / (1400 if asleep else 2800)
        assert s.psu_efficiency == pytest.approx(psu_efficiency(frac), abs=2e-4), s.t
        assert s.psu_load_pct == pytest.approx(100 * frac, abs=0.06)
        expect = s.dc_power_w / s.psu_efficiency + (sleep_w if asleep else 0.0)
        assert s.ac_power_w == pytest.approx(expect, abs=0.2), s.t
    assert 0 < asleep_ticks < len(trace)
    if sleep_w:
        free, _, _ = simulate(GUIDED["hot-spare"])
        diffs = {round(a.ac_power_w - b.ac_power_w, 1) for a, b in zip(trace, free)}
        assert diffs == {0.0, sleep_w}


def test_primary_psu_picks_which_supply_stays_active():
    sc = Scenario(config=SPARE.model_copy(update={"primary_psu": "psu-b"}),
                  workload=_w(20), duration_s=30)
    trace, _, _ = simulate(sc)
    assert trace[-1].psu_status == ["asleep", "active"]
    assert trace[-1].psu_loads_pct[0] == 0 < trace[-1].psu_loads_pct[1]


# --- failure -------------------------------------------------------------------

def test_active_psu_killed_spare_wakes_same_tick_and_nothing_goes_dark():
    sc = Scenario(config=SPARE, workload=_w(20), duration_s=200,
                  events=[SimEvent(at_s=100, action="kill-psu")])
    trace, log, summary = simulate(sc)
    before, at = trace[99], trace[100]
    assert before.psu_status == ["active", "asleep"] and not before.spare_awake
    assert at.psu_status == ["failed", "active"] and at.spare_awake
    assert at.alive_psus == 1 and at.powered_on
    assert at.psu_loads_pct == [0.0, before.psu_loads_pct[0]]
    # No outage: every tick powered, DC unbroken, and the wall is the same
    # single-supply point it was (the survivor carries what the primary did).
    assert all(s.powered_on and s.dc_power_w > 0 for s in trace)
    assert at.ac_power_w == pytest.approx(before.ac_power_w, abs=0.2)
    assert not summary.shutdown
    msgs = [e.message for e in log if e.t == 100]
    assert msgs == ["PSU 1 (active) failed — the sleeping spare woke and took the load"]


def test_killing_the_sleeper_by_index_leaves_the_active_supply_alone():
    sc = Scenario(config=SPARE, workload=_w(20), duration_s=120,
                  events=[SimEvent(at_s=60, action="kill-psu", index=1)])
    trace, log, summary = simulate(sc)
    assert trace[60].psu_status == ["active", "failed"]
    assert trace[60].ac_power_w == trace[59].ac_power_w
    assert any("(asleep) failed" in e.message for e in log)
    # A second failure is lights out, as in any 1+1 build.
    trace, _, summary = simulate(sc.model_copy(update={"events": [
        SimEvent(at_s=60, action="kill-psu"), SimEvent(at_s=90, action="kill-psu")]}))
    assert summary.shutdown and trace[-1].psu_loads_pct == [0.0, 0.0]
    assert trace[-1].psu_status == ["failed", "off"]


def test_overcurrent_trip_budget_is_unchanged_by_the_mode():
    cfg = GPU_NODE.model_copy(update={"psu_capacity_w": 800})
    wl = Workload(cpu_pct=100, mem_pct=100, storage_pct=100, gpu_pct=100)
    shared = simulate(Scenario(config=cfg, workload=wl, duration_s=120))
    hot = simulate(Scenario(
        config=cfg.model_copy(update={"psu_mode": "hot-spare"}),
        workload=wl, duration_s=120))
    assert shared[2].shutdown_reason == hot[2].shutdown_reason == "PSU overcurrent trip"
    off = lambda tr: next(s.t for s in tr if not s.powered_on)  # noqa: E731
    assert off(shared[0]) == off(hot[0])


# --- the text ---------------------------------------------------------------------

def test_anatomy_text_carries_the_light_load_caveat():
    text = next(r.description for r in ANATOMY.regions if r.id == "psu-a")
    assert "often more efficient" not in text
    assert "less efficient point" in text and "hot spare" in text
    urls = [s["url"] for s in ANATOMY.sources]
    assert any("hot-spare-feature" in u for u in urls)


def test_thresholds_are_sourced_and_the_sleep_draw_is_an_estimate():
    for name in ("psu_hot_spare_wake_fraction", "psu_hot_spare_sleep_fraction"):
        c = CONSTANTS[name]
        assert not c.estimated and "per760_ism_pub/hot-spare-feature" in c.source
    assert CONSTANTS["psu_sleep_w"].estimated
    assert CONSTANTS["psu_sleep_w"].source.startswith("estimate")
