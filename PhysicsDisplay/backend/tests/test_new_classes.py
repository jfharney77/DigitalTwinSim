"""DCI-062 (U4025QW class, ``ipsblack-40``) and DCI-132 (U2725QE class,
``ipsblack-27als``): the acceptance lists of both items as tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.als import MID_CURVE, als_brightness, mid_brightness
from app.constants import CONSTANTS
from app.constants import value as C
from app.engine import ALS_CLASSES, class_value, simulate
from app.link import _INPUTS, inputs_for, link_budget
from app.main import app
from app.models import DisplayConfig, Scenario, SimEvent
from app.presets import GUIDED_SCENARIOS, U27ALS, U40
from app.validation import validate

CLIENT = TestClient(app)
SCEN = {g.id: g.scenario for g in GUIDED_SCENARIOS}
NEW_PREFIXES = ("u40_", "als_", "ipsblack_")


def _run(cfg: DisplayConfig, **kw):
    return simulate(Scenario(config=cfg, **kw))


def _levels(cfg: DisplayConfig) -> dict[str, str]:
    out: dict[str, str] = {}
    for v in validate(Scenario(config=cfg)):
        out.setdefault(v.rule_id, v.level)
        if v.level == "error":
            out[v.rule_id] = "error"
    return out


# --- DCI-062: the 40-inch class ---------------------------------------------

def test_default_u40_reproduces_dells_operating_figure():
    trace, _, _ = _run(U40, duration_s=10)
    assert abs(trace[-1].ac_power_w - C("u40_operating_w")) <= 0.1


def test_u40_is_edge_lit_so_dark_content_saves_nothing():
    bright = _run(U40.model_copy(update={"content": "bright"}), duration_s=10)[0][-1]
    dark = _run(U40.model_copy(update={"content": "dark"}), duration_s=10)[0][-1]
    assert bright.backlight_w == dark.backlight_w
    assert bright.lit_fraction == dark.lit_fraction == 1.0


def test_hub_above_90_is_accepted_on_u40_and_refused_on_edge27():
    assert _levels(U40.model_copy(update={"hub_laptop_w": 140}))["hub"] == "ok"
    assert _levels(U27ALS.model_copy(update={"hub_laptop_w": 140}))["hub"] == "ok"
    edge = DisplayConfig(model="edge-27", local_dimming=False, hub_laptop_w=120)
    assert _levels(edge)["hub"] == "error"
    # And the engine negotiates the edge-27 class down to its 90 W.
    assert _run(edge, duration_s=10)[0][-1].hub_out_w == 90


def test_above_100_w_warns_about_epr():
    assert _levels(U40.model_copy(update={"hub_laptop_w": 140})).get("epr") == "warning"
    assert "epr" not in _levels(U40.model_copy(update={"hub_laptop_w": 90}))


def test_identity_holds_with_downstream_loads():
    s = SCEN["hub-140"]
    trace, _, _ = simulate(s)
    eta = C("hub_efficiency")
    for st in trace:
        ds = st.downstream_w
        assert ds == 45.0
        parts = st.electronics_w + st.backlight_w + st.hub_out_w + ds + st.hub_loss_w
        assert abs(parts - st.dc_power_w) <= 0.03, st.t
        assert abs(st.heat_w - (st.dc_power_w - st.hub_out_w - ds)) <= 0.02, st.t
        passed = st.hub_out_w + ds
        assert abs(st.hub_loss_w - (passed / eta - passed)) <= 0.01, st.t


def test_140_w_moves_the_wall_far_more_than_the_heat():
    trace, _, _ = simulate(SCEN["hub-140"])
    before, after = trace[59], trace[60]
    wall = after.ac_power_w - before.ac_power_w
    heat = after.heat_w - before.heat_w
    assert after.hub_out_w == 140
    assert abs(wall - 140 / C("hub_efficiency") / C("psu_efficiency")) <= 0.05
    assert abs(heat - 140 * (1 / C("hub_efficiency") - 1)) <= 0.02
    assert wall > 10 * heat


def test_downstream_ports_clamp_and_missing_ports_deliver_nothing():
    cfg = U40.model_copy(update={"downstream_w": {"tb4": 40.0, "usbc1": 5.0}})
    assert _run(cfg, duration_s=10)[0][-1].downstream_w == 20.0
    assert _levels(cfg).get("downstream") == "warning"
    # The U2725QE page rates only its Thunderbolt downstream port.
    als = U27ALS.model_copy(update={"downstream_w": {"tb4": 15.0, "usbc1": 15.0}})
    assert _run(als, duration_s=10)[0][-1].downstream_w == 15.0
    assert _levels(als).get("downstream") == "warning"


def test_everything_loaded_stays_under_the_nameplate():
    cfg = U40.model_copy(update={
        "brightness_pct": 100, "content": "hdr", "hub_laptop_w": 140,
        "downstream_w": {"tb4": 15.0, "usbc1": 15.0, "usbc2": 15.0}})
    peak = _run(cfg, duration_s=10)[2].peak_ac_w
    assert peak <= C("u40_max_ac_w")
    cfg = U27ALS.model_copy(update={
        "auto_brightness": False, "brightness_pct": 100, "content": "hdr",
        "hub_laptop_w": 140, "downstream_w": {"tb4": 15.0}})
    assert _run(cfg, duration_s=10)[2].peak_ac_w <= C("als_max_ac_w")


def test_link_budget_figures():
    assert link_budget(5120, 2160, 120, 10, "dp14").raw_gbps == 39.81
    assert link_budget(5120, 2160, 120, 8, "dp14").raw_gbps == 31.85
    assert link_budget(5120, 2160, 120, 10, "dp14").payload_gbps == 25.92
    assert link_budget(5120, 2160, 120, 10, "hdmi21-frl").payload_gbps == 42.67
    assert link_budget(5120, 2160, 120, 10, "tb4-dp").payload_gbps == 25.92


def test_dsc_is_only_claimed_where_dell_says_so():
    for model in _INPUTS:
        resp = inputs_for(model)
        assert resp is not None
        for row in resp.inputs:
            assert row.dsc_stated == ("DSC" in row.dell_says), row.input
            assert ("names DSC" in row.verdict) == row.dsc_stated
            if not row.dsc_stated:
                assert "Dell does not state" in row.verdict
    assert inputs_for("edge-27") is None
    body = CLIENT.get("/api/link").json()["ipsblack-40"]
    dp = next(r for r in body["inputs"] if r["link"] == "dp14")
    hdmi = next(r for r in body["inputs"] if r["link"] == "hdmi21-frl")
    assert dp["dscStated"] and dp["budget10Bit"]["ratio"] > 1
    assert not hdmi["dscStated"] and hdmi["budget10Bit"]["ratio"] < 1


def test_new_class_constants_are_read_or_estimated():
    for name, c in CONSTANTS.items():
        if not name.startswith(NEW_PREFIXES):
            continue
        if c.estimated:
            assert c.source.startswith("estimate"), name
        else:
            assert "read 2026-12-10" in c.source, name


def test_existing_traces_carry_none_of_the_new_fields():
    body = CLIENT.get("/api/simulate").json()
    for key in ("downstreamW", "ambientLux", "autoBrightnessPct"):
        assert key not in body["trace"][0]
    for gid in ("dark-mode", "brightness-bill", "hdr-burst", "hub-meter",
                "embodied-surprise"):
        trace, _, _ = simulate(SCEN[gid])
        dumped = trace[0].model_dump(by_alias=True)
        assert "ambientLux" not in dumped and "downstreamW" not in dumped


# --- DCI-132: the room sets the backlight ------------------------------------

@pytest.mark.parametrize("rng", ["low", "mid", "high"])
def test_als_law_is_monotone_and_clamped(rng):
    shift = C("als_range_shift_pct")
    prev = -1.0
    for lux in range(0, 3001, 5):
        b = als_brightness(float(lux), rng, shift)
        assert 0.0 <= b <= 100.0
        assert b >= prev
        prev = b


def test_low_mid_high_are_ordered_at_every_lux():
    shift = C("als_range_shift_pct")
    for lux in range(0, 3001, 5):
        lo, mid, hi = (als_brightness(float(lux), r, shift) for r in ("low", "mid", "high"))
        assert lo <= mid <= hi


def test_mid_curve_passes_through_its_points():
    for lux, pct in MID_CURVE:
        assert mid_brightness(lux) == pct
    assert mid_brightness(50) == 27.5


def test_day_at_a_desk_pins_the_worked_figures():
    trace, _, _ = simulate(SCEN["day-at-a-desk"])
    # electronics + backlight, settled at the end of each room
    pins = {59: 15.0, 119: 19.5, 179: 25.5, 239: 39.0}
    for t, watts in pins.items():
        s = trace[t]
        assert round(s.electronics_w + s.backlight_w, 2) == watts, t
        assert s.ambient_lux == [0, 100, 300, 1000][list(pins).index(t)]


def test_the_cloud_moves_the_backlight_only_part_way():
    trace, _, _ = simulate(SCEN["day-at-a-desk"])
    # Target at 300 lux is 55 %; two seconds of cloud do not get there.
    assert 55.0 < trace[241].auto_brightness_pct < 100.0
    assert trace[242].ambient_lux == 1000


def test_worked_check_eight_hours_at_a_desk():
    fixed = _run(U27ALS.model_copy(update={"auto_brightness": False}), duration_s=10)[0][-1]
    auto = _run(U27ALS, duration_s=10)[0][-1]
    dim = _run(U27ALS.model_copy(update={"ambient_lux": 50}), duration_s=10)[0][-1]
    assert fixed.dc_power_w == 31.5
    assert auto.dc_power_w == 25.5
    assert dim.dc_power_w == 17.25
    assert round(fixed.dc_power_w * 8) == 252 and round(auto.dc_power_w * 8) == 204
    assert round(100 * (1 - auto.dc_power_w / fixed.dc_power_w)) == 19


def test_auto_off_ignores_the_room():
    off = U27ALS.model_copy(update={"auto_brightness": False, "ambient_lux": 1000})
    assert _run(off, duration_s=10)[0][-1].brightness_pct == 75


def test_classes_without_a_sensor_ignore_auto_brightness():
    cfg = DisplayConfig(model="edge-27", local_dimming=False, auto_brightness=True,
                        ambient_lux=1000)
    assert _run(cfg, duration_s=10)[0][-1].brightness_pct == 75
    assert _levels(cfg).get("als") == "warning"
    # DCI-397: Dell's U2724D page lists an Ambient Light Sensor too.
    assert set(ALS_CLASSES) == {"ipsblack-40", "ipsblack-27als", "ipsblack-27qhd"}


def test_als_endpoint_says_estimate():
    body = CLIENT.get("/api/als").json()
    assert body["estimated"] is True and body["source"].startswith("estimate")
    assert CONSTANTS["als_tau_s"].estimated and CONSTANTS["als_range_shift_pct"].estimated


def test_published_figures_carry_source_and_date():
    for name in ("als_operating_w", "als_max_ac_w", "als_standby_w", "als_hub_max_w",
                 "u40_operating_w", "u40_max_ac_w", "u40_standby_w", "u40_hub_max_w"):
        c = CONSTANTS[name]
        assert not c.estimated and "product page" in c.source and "2026-12-10" in c.source


def test_standby_is_per_class():
    for cfg, key in ((U40, "u40_standby_w"), (U27ALS, "als_standby_w")):
        trace, _, summary = _run(cfg, duration_s=10,
                                 events=[SimEvent(at_s=5, action="standby")])
        assert trace[-1].ac_power_w == C(key) == class_value(cfg.model, "standby")
        assert summary.standby_w == C(key)
