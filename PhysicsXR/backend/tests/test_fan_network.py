"""The fan wall as a network (DCI-298): the opt-in ``airflow_model="network"``.

The network itself is tested in ``twinkit/tests/test_fannetwork.py``, against
its closed forms and a second implementation. These tests are about the
engine: that the default is untouched, that a healthy wall moves the linear
rule's air, and what a dead fan then does to the part behind it.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import fanwall
from app.constants import value as C
from app.engine import simulate
from app.main import app
from app.models import Environment, Scenario, ServerConfig, SimEvent, Workload
from app.presets import (
    CELL_SITE, EXTENDED, FACTORY_FLOOR, FULL, GUIDED_SCENARIOS, RAN, VEHICLE,
    XR7620_NO_GPU, XR7620_VIDEO,
)
from twinkit import fannetwork as fn
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
BUILDS = [CELL_SITE, FACTORY_FLOOR, VEHICLE, EXTENDED, XR7620_VIDEO, XR7620_NO_GPU]


def network(cfg: ServerConfig, **more) -> ServerConfig:
    return cfg.model_copy(update={"airflow_model": "network", **more})


def run(cfg, workload=RAN, events=(), duration_s=600, warm_start=True, **env):
    return simulate(Scenario(
        config=cfg, workload=workload, environment=Environment(**env),
        duration_s=duration_s, events=list(events), warm_start=warm_start,
    ))


def test_the_module_is_pure():
    assert_engine_is_pure(fanwall)


# --- The default is untouched -----------------------------------------------

def test_the_linear_model_is_the_default_and_sends_nothing_new():
    assert ServerConfig().airflow_model == "linear"
    body = client.get("/api/simulate").json()
    for key in ("zoneCfm", "backflowCfm", "nearZoneShortfallPct"):
        assert key not in body["trace"][0]
    dumped = ServerConfig().model_dump(by_alias=True)
    assert "airflowModel" not in dumped and "fanBackflow" not in dumped
    assert network(ServerConfig()).model_dump(by_alias=True)["airflowModel"] == "network"


def test_pulling_and_blanking_change_nothing_on_the_linear_model():
    events = [SimEvent(at_s=60, action="kill-fan", index=0)]
    more = events + [SimEvent(at_s=120, action="pull-fan", index=0),
                     SimEvent(at_s=180, action="fit-blank", index=0)]
    plain, _, _ = run(CELL_SITE, events=events, inlet_c=40)
    extra, log, _ = run(CELL_SITE, events=more, inlet_c=40)
    assert plain == extra
    assert sum("linear airflow model" in e.message for e in log) == 2


# --- Healthy: the same air as the linear rule -------------------------------

@pytest.mark.parametrize("cfg", BUILDS, ids=lambda c: f"{c.platform}-{c.cpu_tdp_w}")
@pytest.mark.parametrize("env", [
    dict(inlet_c=25), dict(inlet_c=48), dict(inlet_c=-15),
    dict(inlet_c=35, dust="heavy", filter_months=6), dict(inlet_c=30, altitude_m=2500),
], ids=["25C", "48C", "-15C", "dusty", "2500m"])
def test_a_healthy_wall_moves_the_linear_rules_air(cfg, env):
    """Acceptance: within 0.5% at every speed, same design point by
    construction. On the sled the lanes get the linear rule's shares, so
    every temperature agrees as well."""
    linear, _, _ = run(cfg, duration_s=300, **env)
    net, _, _ = run(network(cfg), duration_s=300, **env)
    for a, b in zip(linear, net):
        assert b.airflow_cfm == pytest.approx(a.airflow_cfm, rel=0.005, abs=0.11)
        assert b.cpu_temp_c == pytest.approx(a.cpu_temp_c, abs=0.05)
        assert b.fan_power_w == pytest.approx(a.fan_power_w, abs=0.15)
        assert b.fan_power_clean_w == pytest.approx(a.fan_power_clean_w, abs=0.15)
        assert b.backflow_cfm == 0 and b.near_zone_shortfall_pct == 0


def test_the_sleds_ducts_get_the_engines_own_split():
    trace, _, _ = run(network(CELL_SITE))
    s = trace[-1]
    assert set(s.zone_cfm) == {"lane-a", "lane-b"}
    assert s.zone_cfm["lane-a"] / s.airflow_cfm == pytest.approx(C("lane_a_share"), abs=0.005)
    x, _, _ = run(network(XR7620_VIDEO))
    assert set(x[-1].zone_cfm) == {"socket-1", "socket-2"}
    assert x[-1].zone_cfm["socket-1"] == x[-1].zone_cfm["socket-2"]


# --- One dead fan ------------------------------------------------------------

#: (near %, far %, total %) with a processor-lane fan of the sled dead and
#: every live fan at full speed, on the engine's 65/35 split: this build's
#: figures, not the catalog item's symmetric ones.
ENGINE_SLED_ROWS = {
    fn.FLAP: (54.0, 110.5, 73.8),
    fn.STOPPED: (41.1, 112.8, 66.2),
    fn.EMPTY: (30.4, 114.5, 59.9),
    fn.BLANK: (57.8, 109.8, 76.0),
}


@pytest.mark.parametrize("state", sorted(ENGINE_SLED_ROWS))
def test_the_sleds_own_share_table(state):
    wall = fanwall.build_wall(CELL_SITE)
    states = [state, fn.LIVE, fn.LIVE, fn.LIVE]
    near, far = fn.zone_shares(wall, states)
    total = fn.solve(wall, states).total / 4
    want = ENGINE_SLED_ROWS[state]
    assert (100 * near, 100 * far, 100 * total) == pytest.approx(want, abs=0.05)


def test_the_xr7620s_wall_is_the_items_symmetric_one():
    wall = fanwall.build_wall(XR7620_VIDEO)
    for state, want in ((fn.FLAP, 77), (fn.STOPPED, 64), (fn.EMPTY, 53)):
        near = fn.zone_shares(wall, [state] + [fn.LIVE] * 5)[0]
        assert 100 * near == pytest.approx(want, abs=1.0)


DEAD = [SimEvent(at_s=60, action="kill-fan", index=0)]


def test_the_total_barely_moves_and_the_processor_lane_is_starved():
    """Full load at 48 °C so the fans end at their cap in both models."""
    linear, _, _ = run(CELL_SITE, workload=FULL, events=DEAD, inlet_c=48)
    net, _, _ = run(network(CELL_SITE), workload=FULL, events=DEAD, inlet_c=48)
    before, after = net[50], net[-1]
    assert after.fan_rpm_pct == 100 and linear[-1].fan_rpm_pct == 100
    # Linear: three fans of four, for everyone.
    assert linear[-1].airflow_cfm == pytest.approx(0.75 * 4 * C("fan_cfm") * 0.98, rel=0.01)
    # Network: the lane behind the dead fan keeps 41% of its full-speed air.
    full_speed_lane = C("lane_a_share") * 4 * C("fan_cfm") * 0.98
    assert after.zone_cfm["lane-a"] == pytest.approx(0.411 * full_speed_lane, rel=0.01)
    assert after.near_zone_shortfall_pct == pytest.approx(58.9, abs=0.1)
    assert after.backflow_cfm > 5
    # The other lane gains.
    assert after.zone_cfm["lane-b"] > before.zone_cfm["lane-b"] * (100 / before.fan_rpm_pct)
    # And the processor pays: where the linear rule holds its target with
    # fan speed to spare, the network has the fans flat out and is hotter.
    linear, _, _ = run(CELL_SITE, events=DEAD, inlet_c=40)
    net, _, _ = run(network(CELL_SITE), events=DEAD, inlet_c=40)
    assert linear[-1].fan_rpm_pct < 75 and net[-1].fan_rpm_pct == 100
    assert net[-1].cpu_temp_c > linear[-1].cpu_temp_c + 3


def test_a_card_lane_fan_starves_the_cards_instead():
    events = [SimEvent(at_s=60, action="kill-fan", index=3)]
    net, _, _ = run(network(CELL_SITE), workload=FULL, events=events, inlet_c=40)
    healthy, _, _ = run(network(CELL_SITE), workload=FULL, inlet_c=40)
    after = net[-1]
    assert after.zone_cfm["lane-b"] / after.fan_rpm_pct < (
        healthy[-1].zone_cfm["lane-b"] / healthy[-1].fan_rpm_pct) * 0.5
    assert after.accel_temp_c > healthy[-1].accel_temp_c


def test_a_back_flow_flap_keeps_more_air_than_a_stopped_rotor():
    stopped, _, _ = run(network(CELL_SITE), workload=FULL, events=DEAD, inlet_c=48)
    flap, _, _ = run(network(CELL_SITE, fan_backflow="flap"), workload=FULL,
                     events=DEAD, inlet_c=48)
    assert flap[-1].zone_cfm["lane-a"] > stopped[-1].zone_cfm["lane-a"] * 1.2
    assert flap[-1].backflow_cfm < stopped[-1].backflow_cfm / 3
    assert flap[-1].cpu_temp_c < stopped[-1].cpu_temp_c


def test_on_the_xr7620_the_hotter_socket_is_the_one_behind_the_dead_fan():
    cfg = network(XR7620_NO_GPU)
    healthy, _, _ = run(cfg, workload=FULL, inlet_c=45)
    dead, _, _ = run(cfg, workload=FULL, events=DEAD, inlet_c=45)
    s = dead[-1]
    assert s.zone_cfm["socket-1"] < s.zone_cfm["socket-2"]
    assert s.near_zone_shortfall_pct == pytest.approx(35.6, abs=0.2)
    assert (s.cpu_temp_c > healthy[-1].cpu_temp_c
            or s.fan_rpm_pct > healthy[-1].fan_rpm_pct)


# --- Leave the dead fan in ---------------------------------------------------

GUIDED = next(g for g in GUIDED_SCENARIOS if g.id == "leave-the-dead-fan-in")


def test_the_guided_scenario_tells_its_story():
    trace, log, summary = simulate(GUIDED.scenario)
    healthy, dead, pulled, blanked = trace[100], trace[590], trace[890], trace[1190]
    assert healthy.backflow_cfm == 0 and healthy.fan_rpm_pct < 75
    # Dead: fans at the cap, total nearly what it was, the lane short.
    assert dead.fan_rpm_pct == 100
    assert dead.airflow_cfm == pytest.approx(41.9, abs=0.1)
    assert healthy.airflow_cfm == pytest.approx(44.2, abs=0.1)
    assert dead.zone_cfm["lane-a"] == pytest.approx(16.9, abs=0.1)
    assert dead.backflow_cfm == pytest.approx(7.8, abs=0.1)
    assert dead.cpu_temp_c == pytest.approx(93.2, abs=0.2) and not dead.cpu_throttling
    # Pulled: worse, and the processor throttles.
    assert pulled.zone_cfm["lane-a"] == pytest.approx(12.5, abs=0.1)
    assert pulled.backflow_cfm == pytest.approx(12.7, abs=0.1)
    assert pulled.near_zone_shortfall_pct > dead.near_zone_shortfall_pct
    assert pulled.cpu_throttling
    # Blanked: no reverse path, the throttle lets go.
    assert blanked.backflow_cfm == 0 and not blanked.cpu_throttling
    assert blanked.zone_cfm["lane-a"] == pytest.approx(23.8, abs=0.1)
    assert blanked.cpu_temp_c == pytest.approx(87.4, abs=0.2)
    messages = [(e.t, e.message) for e in log]
    assert (622, "CPU throttling engaged") in messages
    assert (902, "CPU throttling released") in messages
    assert any(t == 600 and "Leave a dead fan in, or fit a blank" in m for t, m in messages)
    assert not summary.shutdown


def test_the_linear_rule_sees_none_of_it():
    scenario = GUIDED.scenario.model_copy(update={
        "config": GUIDED.scenario.config.model_copy(update={"airflow_model": "linear"}),
    })
    trace, _, summary = simulate(scenario)
    assert summary.throttle_seconds == 0
    assert trace[590].fan_rpm_pct == pytest.approx(93.1, abs=0.2)
    assert trace[590].cpu_temp_c == pytest.approx(85.0, abs=0.1)
    assert trace[590] .airflow_cfm == trace[890].airflow_cfm == trace[1190].airflow_cfm


def test_an_empty_slot_is_always_worse_and_a_blank_always_better():
    def lane(action):
        events = DEAD + ([SimEvent(at_s=120, action=action, index=0)] if action else [])
        t, _, _ = run(network(CELL_SITE), workload=FULL, events=events, inlet_c=48)
        return t[-1].zone_cfm["lane-a"]
    assert lane("pull-fan") < lane(None) < lane("fit-blank")


def test_only_a_dead_fan_can_be_pulled_or_blanked_and_a_new_fan_restores_it():
    events = [
        SimEvent(at_s=30, action="pull-fan", index=1),     # still turning: ignored
        SimEvent(at_s=40, action="fit-blank", index=1),
        SimEvent(at_s=60, action="kill-fan", index=0),
        SimEvent(at_s=120, action="pull-fan", index=0),
        SimEvent(at_s=300, action="restore-fan", index=0),
    ]
    trace, log, _ = run(network(CELL_SITE), events=events, inlet_c=30)
    assert trace[50].backflow_cfm == 0 and trace[50].alive_fans == 4
    assert trace[200].backflow_cfm > trace[100].backflow_cfm > 0
    assert trace[-1].backflow_cfm == 0 and trace[-1].alive_fans == 4
    assert trace[-1].near_zone_shortfall_pct == 0
    assert not any(e.t in (30, 40) for e in log)


def test_both_fans_of_a_lane_dead_runs_it_backwards_and_the_model_survives():
    events = [SimEvent(at_s=10, action="kill-fan", index=0),
              SimEvent(at_s=10, action="kill-fan", index=1)]
    trace, _, _ = run(network(CELL_SITE), events=events, inlet_c=25, duration_s=120)
    assert trace[60].zone_cfm["lane-a"] < 0 < trace[60].zone_cfm["lane-b"]
    assert trace[60].airflow_cfm > 0
    assert trace[60].near_zone_shortfall_pct > 100   # worse than no air: reversed


# --- Fouling and the dust read-out -------------------------------------------

def test_dust_costs_the_same_air_in_both_models_while_the_wall_is_healthy():
    """The catalog item scaled the inlet resistance by (1 + fouling). That
    would have made six months of heavy dust cost 6% of the air where the
    linear rule charges 43%; the engine keeps the linear rule's figure."""
    env = dict(inlet_c=30, dust="heavy", filter_months=6)
    linear, _, _ = run(CELL_SITE, **env)
    net, _, _ = run(network(CELL_SITE), **env)
    assert linear[-1].fouling_pct == net[-1].fouling_pct == 42.0
    assert net[-1].airflow_cfm == pytest.approx(linear[-1].airflow_cfm, rel=0.005)
    assert net[-1].fan_rpm_pct == pytest.approx(linear[-1].fan_rpm_pct, abs=0.2)
    wall = fanwall.build_wall(CELL_SITE)
    item = sum(fn.healthy_flows(wall, 1.0, 1.42)) / 4
    assert item == pytest.approx(0.938, abs=0.005)


def test_the_power_and_heat_identities_hold_with_the_ducts_own_air():
    events = DEAD + [SimEvent(at_s=200, action="pull-fan", index=0)]
    trace, _, _ = run(network(CELL_SITE), workload=FULL, events=events, inlet_c=35)
    density = C("air_density_sl")
    for s in trace:
        parts = (s.cpu_power_w + s.accel_power_w + s.dimm_power_w + s.drive_power_w
                 + s.io_power_w + s.platform_power_w + s.fan_power_w + s.gpu_power_w)
        assert parts == pytest.approx(s.dc_power_w, abs=0.5)
        assert sum(s.zone_cfm.values()) == pytest.approx(s.airflow_cfm, abs=0.16)
    last = trace[-1]
    if not last.cpu_throttling:
        m_dot = last.airflow_cfm * C("cfm_to_m3s") * density
        assert last.delta_t_c == pytest.approx(last.dc_power_w / (m_dot * C("air_cp")), rel=0.01)


def test_the_served_answer_carries_the_ducts_and_the_warning():
    body = client.post("/api/simulate", json=GUIDED.scenario.model_dump(by_alias=True)).json()
    s = body["trace"][590]
    assert s["zoneCfm"] == {"lane-a": 16.9, "lane-b": 25.0}
    assert s["backflowCfm"] == 7.8 and s["nearZoneShortfallPct"] == 58.9
    rule = next(v for v in body["validations"] if v["ruleId"] == "airflow-network")
    assert rule["level"] == "warning" and "estimates" in rule["message"]
