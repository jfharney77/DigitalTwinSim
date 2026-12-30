"""The shared charge curve (DCI-305), the GaN adapter's own heat (DCI-282),
the Pro Precision 7 T1's supply ledger (DCI-297) and the three-engines table
the leg bars are drawn from (DCI-286).

Each block pins the catalog item's figures beside what the engine gives, and
says where the two part company.
"""

from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from app import adapter, chargecurve, gan100, pw7t1
from app.constants import CONSTANTS, value as C
from app.engine import simulate
from app.main import app
from app.models import BATTERY_WH, DeviceConfig, Environment, Scenario, SimEvent, SimState
from app.presets import (
    AW_LAPTOP,
    CHARGE_EXPRESS_68,
    CHARGE_EXPRESS_97,
    CONFIG_PRESETS,
    GUIDED_SCENARIOS,
    IDLE,
    PM14_100W,
    PM14_GAN_CUSHION,
    PM14_GAN_DESK,
    STRESS,
    T1_AI_MAX,
    T1_CAD,
    T1_OFFICE,
)
from app.validation import validate
from twinkit import charge
from twinkit.testing import assert_engine_is_pure

BY_ID = {g.id: g for g in GUIDED_SCENARIOS}
PRESETS = {p.id: p for p in CONFIG_PRESETS}
NEW_KEYS = ("chargeCurve", "adapterId", "adapterPlacement")
NEW_STATE_KEYS = ("chargeStage", "adapterLossW", "adapterWallW", "adapterSurfaceC")


def first_t(trace: list[SimState], pct: float) -> int:
    return next(s.t for s in trace if s.battery_pct >= pct)


@pytest.mark.parametrize("module", [adapter, chargecurve, gan100, pw7t1])
def test_the_new_modules_are_pure(module):
    assert_engine_is_pure(module)


def test_unset_fields_leave_older_bodies_and_traces_alone():
    body = Scenario().model_dump(by_alias=True)
    for key in NEW_KEYS:
        assert key not in body["config"], key
    trace, _, _ = simulate(Scenario(config=AW_LAPTOP, workload=IDLE, duration_s=20,
                                    environment=Environment(start_charge_pct=50)))
    dumped = trace[-1].model_dump(by_alias=True)
    for key in NEW_STATE_KEYS:
        assert key not in dumped, key
    # A named adapter leaves everything but the conversion alone.
    plain, _, _ = simulate(Scenario(config=PM14_100W, workload=STRESS, duration_s=120))
    named, _, _ = simulate(Scenario(config=PM14_GAN_DESK, workload=STRESS, duration_s=120))
    skip = {"ac_input_w", "psu_efficiency", "adapter_loss_w", "adapter_wall_w", "adapter_surface_c"}
    for a, b in zip(plain, named):
        da, db = a.model_dump(), b.model_dump()
        assert {k: v for k, v in da.items() if k not in skip} == {
            k: v for k, v in db.items() if k not in skip}


# --- DCI-305: the charge curve -------------------------------------------------

def charge_run(cfg: DeviceConfig, seconds: int = 4200, start: int = 1):
    return simulate(Scenario(config=cfg, workload=IDLE, duration_s=seconds,
                             environment=Environment(start_charge_pct=start)))[0]


def test_a_laptop_that_names_no_mode_charges_in_express():
    """The default since 2026-12-30: the same watts and levels as a build that
    names the mode, without the stage on the wire."""
    plain = charge_run(AW_LAPTOP.model_copy(update={"battery_wh": 68}))
    named = charge_run(CHARGE_EXPRESS_68)
    assert plain[600].charge_w == 54.4
    assert "chargeStage" not in plain[600].model_dump(by_alias=True)
    assert [s.model_dump(exclude={"charge_stage"}) for s in plain] == [
        s.model_dump(exclude={"charge_stage"}) for s in named]


def test_no_watt_constant_sets_the_charge_rate():
    for name in ("charge_rate_max_w", "charge_taper_pct"):
        assert name not in CONSTANTS


def test_every_pack_the_builder_offers_takes_the_stated_hour():
    """The acceptance criterion: each pack in BATTERY_WH, from 1 % on an
    ample adapter, is at 80 % in 60 ± 1 min, and at 35 % in 20 ± 1 in boost."""
    for wh in BATTERY_WH:
        cfg = AW_LAPTOP.model_copy(update={"battery_wh": wh, "charger_w": 330})
        assert first_t(charge_run(cfg, 3700, start=1), 80) / 60 == pytest.approx(60, abs=1), wh
        boost = cfg.model_copy(update={"charge_curve": "boost"})
        assert first_t(charge_run(boost, 1300, start=1), 35) / 60 == pytest.approx(20, abs=1), wh


def test_two_packs_side_by_side_reach_80_at_the_same_minute():
    small, big = charge_run(CHARGE_EXPRESS_68, 2400, 40), charge_run(CHARGE_EXPRESS_97, 2400, 40)
    assert (small[600].charge_w, big[600].charge_w) == (54.4, 77.6)
    assert first_t(small, 80) == first_t(big, 80) == pytest.approx(1800, abs=2)


def test_the_curve_takes_the_stated_hour_whatever_the_pack():
    trace = charge_run(CHARGE_EXPRESS_68)
    assert trace[600].charge_w == 54.4 and trace[600].charge_stage == "cc"
    # From 1 %: 79 % at 0.8 C is 59.25 minutes.
    assert first_t(trace, 80) / 60 == pytest.approx(59.25, abs=0.1)
    assert trace[3700].charge_stage == "cv"
    assert trace[4200].charge_w == pytest.approx(27.5, abs=0.3)
    for wh in (54, 72, 90, 97):
        cfg = AW_LAPTOP.model_copy(update={"battery_wh": wh, "charge_curve": "express"})
        t = charge_run(cfg, seconds=3700)
        assert first_t(t, 80) / 60 == pytest.approx(59.25, abs=0.1), wh
        assert t[600].charge_w == pytest.approx(0.8 * wh, abs=0.05), wh


def test_boost_and_standard_follow_the_shared_module():
    boost = charge_run(AW_LAPTOP.model_copy(update={"battery_wh": 68, "charge_curve": "boost"}), 3700)
    assert boost[60].charge_w == pytest.approx(1.05 * 68, abs=0.05)
    assert first_t(boost, 35) / 60 == pytest.approx(34 / 1.05 * 0.6, abs=0.1)     # 19.4 min from 1 %
    assert boost[1500].charge_w == 54.4                                           # the express rate
    std = charge_run(AW_LAPTOP.model_copy(update={"battery_wh": 68, "charge_curve": "standard"}), 600)
    assert std[300].charge_w == 34.0


def test_the_taper_ends_and_the_identity_holds_on_the_curve():
    trace = charge_run(CHARGE_EXPRESS_68, seconds=3600, start=80)
    done = next(s.t for s in trace if s.charge_stage == "done")
    want = charge.time_to_pct(charge.Pack(68.0), 80, 100, charge.MODES["express"], 1000.0)
    assert done / 60 == pytest.approx(want, abs=0.5)          # 47.3 min
    assert trace[-1].battery_pct == 100.0 and trace[-1].charge_w == 0.0
    for s in trace:
        dc = s.ac_input_w * s.psu_efficiency
        assert dc + s.battery_discharge_w == pytest.approx(s.system_power_w + s.charge_w, abs=0.15)


def test_an_undersized_adapter_still_binds_on_the_curve():
    """The surplus caps the rate before the curve does."""
    cfg = CHARGE_EXPRESS_68.model_copy(update={"charger_w": 130, "battery_wh": 97})
    trace = simulate(Scenario(config=cfg, workload=STRESS, duration_s=600,
                              environment=Environment(start_charge_pct=50)))[0]
    assert trace[-1].battery_discharge_w > 0 and trace[-1].charge_w == 0
    light = simulate(Scenario(config=CHARGE_EXPRESS_68.model_copy(update={"charger_w": 65}),
                              workload=IDLE, duration_s=300,
                              environment=Environment(start_charge_pct=20)))[0][-1]
    assert light.charge_w == pytest.approx(65 - light.system_power_w, abs=0.11)
    assert light.charge_w < 54.4


def test_the_charge_sheet_is_the_shared_modules_arithmetic():
    rows = {r["wh"]: r for r in chargecurve.pack_table()}
    assert (rows[45]["fixedCRate"], rows[45]["fixedTo80Min"]) == (2.0, 24.0)
    assert (rows[68]["fixedCRate"], rows[68]["fixedTo80Min"]) == (1.32, 36.3)
    assert (rows[97]["fixedCRate"], rows[97]["fixedTo80Min"]) == (0.93, 51.7)
    assert all(r["expressTo80Min"] == 60.0 and r["boostTo35Min"] == 20.0 for r in rows.values())
    assert rows[68]["expressW"] == 54.4 and rows[97]["expressW"] == 77.6
    assert chargecurve.SHEET.tables["chargeTaperTauMin"] == 15.8


# --- DCI-282: the adapter's own heat ----------------------------------------------

GAN = adapter.ADAPTERS["dell-gan-100w"]


def test_the_loss_curve_is_the_catalog_items_table():
    want = {10: 0.84, 25: 1.67, 45: 3.08, 50: 3.48, 75: 5.82, 100: 8.70}
    for out, loss in want.items():
        assert adapter.loss_w(GAN, out) == pytest.approx(loss, abs=0.01), out
    assert adapter.efficiency(GAN, 50) == pytest.approx(0.935, abs=5e-4)
    assert adapter.efficiency(GAN, 100) == pytest.approx(0.920, abs=5e-4)
    assert round(adapter.wall_w(GAN, 100), 1) == 108.7
    assert round(adapter.wall_w(GAN, 45), 1) == 48.1
    assert adapter.average_efficiency(GAN) == pytest.approx(0.930, abs=5e-4)
    assert adapter.average_efficiency(GAN) >= 0.88
    assert adapter.loss_w(GAN, 0) == 0.1
    assert gan100.SHEET.tables["flatWallAt100W"] == 111.1


def test_the_surface_rise_and_time_constants():
    assert adapter.volume_cm3(GAN) == pytest.approx(123.4, abs=0.05)
    assert adapter.free_area_m2(GAN, "free") * 1e4 == pytest.approx(181.3, abs=0.05)
    assert adapter.free_area_m2(GAN, "desk") * 1e4 == pytest.approx(125.2, abs=0.05)
    assert adapter.free_area_m2(GAN, "cushion") * 1e4 == pytest.approx(102.7, abs=0.05)
    rise = {(p, w): round(adapter.surface_rise_k(GAN, w, p), 1)
            for p in ("free", "desk", "cushion") for w in (45, 100)}
    assert rise[("free", 45)] == 13.1 and rise[("desk", 45)] == 18.9
    assert rise[("free", 100)] == 36.9 and rise[("desk", 100)] == 53.5
    assert rise[("cushion", 100)] == 105.8
    assert adapter.tau_s(GAN, "free") / 60 == pytest.approx(21.0, abs=0.05)
    assert adapter.tau_s(GAN, "desk") / 60 == pytest.approx(30.4, abs=0.05)


def test_the_trace_carries_the_brick_and_follows_the_first_order_lag():
    g = BY_ID["the-bricks-own-heat"]
    trace, _, _ = simulate(g.scenario)
    s = trace[600]
    # The Pro Max 14 under stress pins its 100 W adapter.
    assert (s.adapter_loss_w, s.adapter_wall_w, s.ac_input_w) == (8.7, 108.7, 108.7)
    assert s.psu_efficiency == pytest.approx(0.92, abs=5e-4)
    assert s.battery_discharge_w > 0
    tau = adapter.tau_s(GAN, "desk")
    for t in (600, 1200, 1799):
        want = 22 + 53.46 * (1 - math.exp(-(t + 1) / tau))
        assert trace[t].adapter_surface_c == pytest.approx(want, abs=0.15), t
    assert [trace[t].adapter_surface_c for t in (600, 1200)] == [37.0, 47.78]
    assert trace[1799].adapter_surface_c == pytest.approx(55.5, abs=0.05)
    # Half an hour of full load is still 20 K short of the steady 75.5 C.
    assert trace[1799].adapter_surface_c < 22 + 53.5 - 19
    # After the work stops the pack recharges, so the loss falls slowly.
    assert trace[1860].adapter_loss_w > 3.7 and trace[2400].adapter_loss_w < 3
    assert trace[2400].adapter_surface_c == pytest.approx(51.74, abs=0.05)
    # The flat 0.90 reads 111.1 W for the same 100 W.
    flat = simulate(Scenario(config=PM14_100W, workload=STRESS, duration_s=60))[0][-1]
    assert flat.ac_input_w == 111.1


def test_the_cushion_runs_hotter_from_the_same_loss():
    g = BY_ID["the-bricks-own-heat"]
    desk, _, _ = simulate(g.scenario)
    cushion, _, _ = simulate(g.scenario.model_copy(update={"config": PM14_GAN_CUSHION}))
    assert all(a.adapter_loss_w == b.adapter_loss_w for a, b in zip(desk, cushion))
    assert cushion[1799].adapter_surface_c == pytest.approx(63.5, abs=0.1)
    # Still rising a few minutes after the load stops; the desk brick is cooling.
    assert max(cushion, key=lambda s: s.adapter_surface_c).t == pytest.approx(2010, abs=60)
    assert cushion[2400].adapter_surface_c == pytest.approx(63.3, abs=0.1)
    assert desk[2400].adapter_surface_c < desk[1799].adapter_surface_c
    assert all(c.adapter_surface_c >= d.adapter_surface_c for c, d in zip(cushion, desk))
    # An hour of full load, for the record: 68.0 C on the desk, 88.8 C on the cushion.
    long = Scenario(config=PM14_GAN_DESK, workload=STRESS, duration_s=3600)
    assert simulate(long)[0][-1].adapter_surface_c == pytest.approx(68.0, abs=0.1)
    long_c = long.model_copy(update={"config": PM14_GAN_CUSHION})
    assert simulate(long_c)[0][-1].adapter_surface_c == pytest.approx(88.8, abs=0.1)


def test_an_unplugged_brick_draws_its_no_load_watts_and_cools():
    sc = Scenario(config=PM14_GAN_DESK, workload=IDLE, duration_s=120,
                  events=[SimEvent(at_s=60, action="unplug")])
    trace, _, _ = simulate(sc)
    s = trace[-1]
    assert (s.ac_input_w, s.adapter_loss_w, s.adapter_wall_w) == (0.0, 0.1, 0.1)


# --- DCI-297: the T1's supply ledger -----------------------------------------------

def test_the_four_row_allowance_table():
    """The catalog item's table at rest = 90 W: 270, 125, 170, 25 W."""
    rows = {(r["ratingW"], r["gpuW"]): r for r in pw7t1.allowance_table()}
    at90 = {k: r["rest90"] for k, r in rows.items()}
    assert [at90[k]["allowanceW"] for k in ((360, 0), (360, 145), (260, 0), (260, 145))] == [270, 125, 170, 25]
    assert [at90[k]["turboHeldW"] for k in ((360, 0), (360, 145), (260, 0), (260, 145))] == [0, 57, 12, 157]
    assert [at90[k]["refused"] for k in ((360, 0), (360, 145), (260, 0), (260, 145))] == [False, False, False, True]
    # The band: at 50 W the 360 W build leaves 165 W and the 260 W build
    # with no card fits. The 260 W build with the card is then exactly at
    # the 65 W base, which the rule (allowance under base) does not refuse.
    at50 = {k: r["rest50"] for k, r in rows.items()}
    assert at50[(360, 145)] == {"allowanceW": 165, "turboHeldW": 17, "refused": False}
    assert at50[(260, 0)]["turboHeldW"] == 0
    assert at50[(260, 145)] == {"allowanceW": 65, "turboHeldW": 117, "refused": False}


def test_bronze_against_platinum_at_150_w():
    c = pw7t1.bronze_against_platinum()
    assert (c["platinumLoadPct"], c["platinumEfficiencyPct"], c["platinumWallW"]) == (41.7, 91.4, 164.0)
    assert (c["bronzeLoadPct"], c["bronzeEfficiencyPct"], c["bronzeWallW"]) == (57.7, 84.5, 177.4)
    assert c["differenceW"] == 13.4 and c["kwhPerYear"] == 26.8
    assert pw7t1.supply_efficiency("bronze", 0.2) == 0.82
    assert pw7t1.supply_efficiency("platinum", 0.5) == 0.92
    assert pw7t1.supply_efficiency("bronze", 0.1) is None      # nothing certified there
    # The engine's own class curves are the same thresholds.
    from app.constants import PSU_CLASS_CURVES
    from twinkit import eightyplus as ep
    for grade, pts in PSU_CLASS_CURVES.items():
        assert dict(pts) == ep.certified(grade, "115v-internal")


def test_the_burst_passes_the_rating_and_the_trace_says_by_how_much():
    g = BY_ID["small-supply-holds-the-turbo"]
    assert g.scenario.config == T1_AI_MAX
    trace, _, summary = simulate(g.scenario)
    burst, after = trace[27], trace[60]
    assert (burst.cpu_power_w, burst.gpu_power_w, burst.base_power_w) == (182.0, 166.8, 31.0)
    assert 379 < trace[5].system_power_w <= burst.system_power_w < 383
    assert burst.system_power_w > T1_AI_MAX.psu_capacity_w
    assert burst.system_power_w < C("psu_trip_fraction") * T1_AI_MAX.psu_capacity_w
    assert not summary.shutdown
    assert (after.cpu_power_w, after.gpu_power_w, after.system_power_w) == (65.0, 145.0, 241.2)
    assert after.ac_input_w == 265.1
    # The same card on the 260 W supply trips in this model.
    small = T1_AI_MAX.model_copy(update={"psu_capacity_w": 260, "psu_class": "bronze"})
    sc = Scenario(config=small, workload=STRESS, duration_s=60)
    assert simulate(sc)[2].shutdown_reason == "PSU overcurrent trip"
    assert any(v.rule_id == "psu" and v.level == "warning" for v in validate(sc))


def test_the_t1_presets_run_and_none_is_an_error():
    for cfg in (T1_OFFICE, T1_CAD, T1_AI_MAX):
        sc = Scenario(config=cfg, workload=STRESS, duration_s=120)
        assert not any(v.level == "error" for v in validate(sc))
        assert not simulate(sc)[2].shutdown
    office = simulate(Scenario(config=T1_OFFICE, workload=STRESS, duration_s=120))[0][-1]
    assert office.psu_efficiency == pytest.approx(0.8364, abs=1e-4)      # Bronze at 36 % load


# --- DCI-286: the table the leg bars are drawn from ----------------------------------

def test_three_engines_has_a_row_no_other_beats_and_one_that_is_beaten():
    """The catalog item's table was run on meeting-room extended by a CPU leg,
    plugged in. The shipped three-engines scenario runs CPU, GPU, NPU on
    battery, so the noise column differs (33.3 and 21.8 dB(A) against 28.9
    and 25.1); the rates, efficiencies and watts are the item's."""
    trace, _, _ = simulate(BY_ID["three-engines"].scenario)
    legs = {trace[t].active_engine: trace[t] for t in (399, 799, 1200)}
    got = {
        k: (s.tokens_per_s, round(s.tokens_per_joule, 2), round(s.system_tokens_per_joule, 2),
            round(s.system_power_w), s.noise_dba)
        for k, s in legs.items()
    }
    assert got == {
        "cpu": (6.0, 0.11, 0.07, 89, 21.8),
        "gpu": (39.2, 0.39, 0.30, 132, 33.3),
        "npu": (30.0, 0.75, 0.38, 79, 21.8),
    }
    share = {k: round(1 - s.system_tokens_per_joule / s.tokens_per_joule, 2) for k, s in legs.items()}
    # The item printed 0.23 / 0.49 / 0.36; unrounded figures give these.
    assert share == {"gpu": 0.24, "npu": 0.49, "cpu": 0.38}

    def beats(b: SimState, a: SimState) -> bool:
        ge = (b.tokens_per_s >= a.tokens_per_s
              and b.system_tokens_per_joule >= a.system_tokens_per_joule
              and b.system_power_w <= a.system_power_w and b.noise_dba <= a.noise_dba + 0.5)
        return ge and (b.tokens_per_s, b.system_tokens_per_joule, b.system_power_w, b.noise_dba) != (
            a.tokens_per_s, a.system_tokens_per_joule, a.system_power_w, a.noise_dba)

    beaten = {a: [b for b in legs if b != a and beats(legs[b], legs[a])] for a in legs}
    assert beaten == {"cpu": ["npu"], "gpu": [], "npu": []}


# --- served -------------------------------------------------------------------------

def test_the_sheets_and_presets_are_served():
    client = TestClient(app)
    devices = {d["id"]: d for d in client.get("/api/devices").json()["devices"]}
    assert {"charge-curve", "gan-100w-adapter", "pro-precision-7-t1"} <= set(devices)
    assert devices["gan-100w-adapter"]["tables"]["adapterLoss"][-1] == {
        "outW": 100.0, "lossW": 8.7, "wallW": 108.7, "efficiencyPct": 92.0}
    assert devices["pro-precision-7-t1"]["tables"]["allowance"][1]["rest90"]["allowanceW"] == 125
    presets = {p["id"]: p for p in client.get("/api/presets/configs").json()}
    assert presets["charge-express-68wh"]["config"]["chargeCurve"] == "express"
    assert presets["charge-express-97wh"]["config"]["batteryWh"] == 97
    assert presets["pm14-gan-cushion"]["config"]["adapterPlacement"] == "cushion"
    body = BY_ID["the-bricks-own-heat"].scenario.model_dump(by_alias=True)
    r = client.post("/api/simulate", json=body).json()
    assert r["trace"][600]["adapterSurfaceC"] == 37.0
    # The guided charge run: 40 % to 80 % in half the stated hour, on either pack.
    g = BY_ID["an-hour-to-eighty"].scenario
    assert first_t(simulate(g)[0], 80) / 60 == pytest.approx(30.0, abs=0.1)
    big = simulate(g.model_copy(update={"config": CHARGE_EXPRESS_97}))[0]
    assert first_t(big, 80) / 60 == pytest.approx(30.0, abs=0.1)
    assert simulate(g)[0][2400].charge_w == pytest.approx(28.9, abs=0.1)
    assert client.post("/api/simulate", json={"config": {"adapterId": "no-such-brick"}}).status_code == 422
