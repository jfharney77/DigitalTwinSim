"""Zone-first fan control (DCI-298 §5) and the two labs that grade the
opt-in models (DCI-298 one-fan-down, DCI-288 cold-or-running-spare).

Everything here is opt-in: the default trace, the existing scenarios and
the first three labs must not move, and the tests below say so."""

from __future__ import annotations

from app.engine import simulate
from app.labs import (
    GAMING_ATTEMPTS,
    LABS_BY_ID,
    REFERENCE_SOLUTIONS,
    grade_scenario,
    measure,
)
from app.models import Environment, Scenario, ServerConfig, SimEvent, Workload
from app.presets import CELL_SITE, RAN, XR7620_NO_GPU
from app.validation import validate

NET = CELL_SITE.model_copy(update={"airflow_model": "network"})
ZONED = NET.model_copy(update={"fan_zoning": "zone-first"})
DIES = SimEvent(at_s=120, action="kill-fan", index=0)


def _run(cfg: ServerConfig, inlet: float = 46, events=(DIES,), wl=None, dur=900):
    sc = Scenario(config=cfg, workload=wl or Workload(cpu_pct=95, mem_pct=50,
                                                        storage_pct=10, accel_pct=60),
                  environment=Environment(inlet_c=inlet), duration_s=dur,
                  events=list(events), warm_start=True)
    return simulate(sc)


def _failed(lab_id: str, scenario: Scenario) -> list[str]:
    return [c.id for c in grade_scenario(lab_id, scenario).criteria if not c.passed]


# --- The engine -----------------------------------------------------------------

def test_zoning_is_off_the_wire_by_default():
    assert "fanZoning" not in CELL_SITE.model_dump(by_alias=True)
    tr, _, _ = simulate(Scenario(config=NET, workload=RAN, duration_s=30))
    dumped = tr[-1].model_dump(by_alias=True)
    assert "zoneRpmPct" not in dumped and "zoneTempC" not in dumped


def test_zone_first_is_ignored_on_the_linear_rule():
    plain = CELL_SITE
    asked = CELL_SITE.model_copy(update={"fan_zoning": "zone-first"})
    a, _, _ = _run(plain)
    b, _, _ = _run(asked)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    rules = {v.rule_id: v for v in validate(Scenario(config=asked))}
    assert rules["fan-zoning"].level == "warning"
    assert "ignored" in rules["fan-zoning"].message


def test_each_duct_has_its_own_speed_and_the_dead_ducts_runs_faster():
    tr, _, _ = _run(ZONED)
    end = tr[-1]
    assert set(end.zone_rpm_pct) == {"lane-a", "lane-b"}
    assert end.zone_rpm_pct["lane-a"] == 100.0
    assert end.zone_rpm_pct["lane-b"] < 70.0
    assert end.fan_rpm_pct == max(end.zone_rpm_pct.values())
    assert end.zone_temp_c["lane-a"] == end.cpu_temp_c
    assert end.zone_temp_c["lane-b"] == end.accel_temp_c


def test_zone_first_gives_the_starved_lane_more_air_for_fewer_watts():
    common, _, cs = _run(NET)
    zoned, _, zs = _run(ZONED)
    c, z = common[-1], zoned[-1]
    # Lane B's fans slowing down lowers the pressure that drives air back
    # through the dead fan, so lane A gains although its own fan is no faster.
    assert z.zone_cfm["lane-a"] > c.zone_cfm["lane-a"]
    assert z.backflow_cfm < c.backflow_cfm
    assert z.fan_power_w < 0.6 * c.fan_power_w
    assert cs.throttle_seconds > 0 and zs.throttle_seconds == 0


def test_mass_and_heat_balance_hold_on_the_zoned_wall():
    tr, _, _ = _run(ZONED)
    for s in tr[200:]:
        # Duct flows add up to the box's flow (both rounded to 0.1 CFM).
        assert abs(sum(s.zone_cfm.values()) - s.airflow_cfm) <= 0.15
    end = tr[-1]
    m_dot = end.airflow_cfm * 0.000471947 * 1.204  # settled: ΔT = DC/(ṁ·cp)
    assert abs(end.delta_t_c - end.dc_power_w / (m_dot * 1005)) < 0.05 * end.delta_t_c


def test_fan_power_is_the_sum_of_each_live_fan_at_its_own_speed():
    tr, _, _ = _run(ZONED)
    end = tr[-1]
    pmax = 18.0
    a, b = end.zone_rpm_pct["lane-a"] / 100, end.zone_rpm_pct["lane-b"] / 100
    # One live fan in lane A (fan 0 is dead), two in lane B.
    assert abs(end.fan_power_w - pmax * (a ** 3 + 2 * b ** 3)) < 0.2


def test_a_healthy_zoned_wall_lets_each_lane_ask_for_its_own_air():
    tr, _, _ = _run(ZONED, inlet=30, events=())
    end = tr[-1]
    assert end.backflow_cfm == 0.0
    assert end.zone_rpm_pct["lane-a"] != end.zone_rpm_pct["lane-b"]


def test_pulling_the_dead_fan_still_hurts_under_zone_first():
    ref = REFERENCE_SOLUTIONS["one-fan-down"]
    pulled = ref.model_copy(update={
        "events": [DIES, SimEvent(at_s=300, action="pull-fan", index=0)]})
    assert grade_scenario("one-fan-down", ref).passed
    assert "no-throttle" in _failed("one-fan-down", pulled)


def test_the_xr7620_zones_each_socket_and_reads_the_hotter_one():
    cfg = ServerConfig(platform="xr7620", cpu_tdp_w=225, psu_capacity_w=1400,
                       airflow_model="network")
    sc = Scenario(config=cfg, workload=Workload(cpu_pct=100, mem_pct=50, accel_pct=50),
                  environment=Environment(inlet_c=45), duration_s=900,
                  events=[DIES], warm_start=True)
    common, _, _ = simulate(sc)
    zoned, _, _ = simulate(sc.model_copy(update={
        "config": cfg.model_copy(update={"fan_zoning": "zone-first"})}))
    c, z = common[-1], zoned[-1]
    assert set(z.zone_rpm_pct) == {"socket-1", "socket-2"}
    assert z.zone_rpm_pct["socket-1"] > z.zone_rpm_pct["socket-2"]
    assert z.cpu_temp_c == max(z.zone_temp_c.values())
    assert z.region_temps["cpu1"] == round(z.zone_temp_c["socket-1"], 1)
    assert z.fan_power_w < 0.6 * c.fan_power_w


def test_a_load_step_after_the_failure_is_answered_by_both_sockets_fans():
    """The healthy socket's own loop has to answer its own socket. Were its
    fans held at the speed of the quiet minutes before the step, that socket
    would starve and the sled would shut down on overtemperature."""
    cfg = XR7620_NO_GPU.model_copy(update={
        "airflow_model": "network", "fan_zoning": "zone-first", "cpu_tdp_w": 225})
    busy = Workload(cpu_pct=100, mem_pct=80, storage_pct=5)
    tr, _, summary = _run(
        cfg, inlet=45, wl=Workload(cpu_pct=20, mem_pct=20, storage_pct=5), dur=900,
        events=(DIES, SimEvent(at_s=200, action="set-workload", workload=busy)))
    assert summary.throttle_seconds == 0 and not summary.shutdown
    assert tr[-1].zone_rpm_pct["socket-1"] > tr[-1].zone_rpm_pct["socket-2"] > 50
    assert all(abs(x - 85.0) < 0.1 for x in tr[-1].zone_temp_c.values())


def test_the_pi_setting_is_ignored_under_zone_first_and_the_page_says_so():
    pi = ZONED.model_copy(update={"fan_controller": "pi"})
    a, _, _ = _run(ZONED, dur=300)
    b, _, _ = _run(pi, dur=300)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]
    rule = next(v for v in validate(Scenario(config=pi)) if v.rule_id == "fan-zoning")
    assert rule.level == "warning" and "PI setting is ignored" in rule.message


def test_zone_first_is_deterministic():
    a, _, _ = _run(ZONED)
    b, _, _ = _run(ZONED)
    assert [s.model_dump() for s in a] == [s.model_dump() for s in b]


# --- The first three labs are untouched -------------------------------------------

def test_the_first_three_labs_measure_exactly_what_they_did():
    for lab_id in ("dust-and-heat", "ride-the-sag", "worst-afternoon"):
        sc = REFERENCE_SOLUTIONS[lab_id]
        trace, _, summary = simulate(sc)
        assert grade_scenario(lab_id, sc).metrics == measure(
            sc, trace, summary, validate(sc))


# --- Lab 4: one fan down -------------------------------------------------------------

def test_one_fan_down_common_speed_throttles_and_zone_first_does_not():
    start = Scenario.model_validate(LABS_BY_ID["one-fan-down"].start)
    assert start.config.fan_zoning == "common"
    assert _failed("one-fan-down", start) == ["work", "no-throttle"]
    ref = grade_scenario("one-fan-down", REFERENCE_SOLUTIONS["one-fan-down"])
    first = grade_scenario("one-fan-down", start)
    assert ref.passed
    assert ref.metrics["meanFanW"] < 0.6 * first.metrics["meanFanW"]
    assert ref.metrics["peakBackflowCfm"] < first.metrics["peakBackflowCfm"]


def test_each_dodge_of_the_fan_lab_fails_on_its_own_line():
    tries = GAMING_ATTEMPTS["one-fan-down"]
    assert _failed("one-fan-down", tries["the linear rule"]) == ["network-model"]
    assert _failed("one-fan-down", tries["fans with flaps"]) == ["no-flaps"]
    assert _failed("one-fan-down", tries["fit a blank"]) == ["no-blank"]
    assert _failed("one-fan-down", tries["replace the fan"]) == ["fan-stays-dead"]
    assert _failed("one-fan-down", tries["kill a cards-lane fan"]) == ["fan-stays-dead"]
    assert _failed("one-fan-down", tries["cooler afternoon"]) == ["hot-site"]
    assert _failed("one-fan-down", tries["lose a second fan too"]) == ["one-fan-down"]
    assert _failed("one-fan-down", tries["move to the xr7620"]) == ["cell-site-sled"]


# --- Lab 5: cold or running spare -------------------------------------------------------

LAB5 = "cold-or-running-spare"


def _spare(pf: float, wl: Workload | None = None) -> Scenario:
    ref = REFERENCE_SOLUTIONS[LAB5]
    return ref.model_copy(update={
        "workload": wl or ref.workload,
        "environment": ref.environment.model_copy(update={"powered_fraction": pf}),
    })


def _loss(pf: float, wl: Workload | None = None) -> float:
    return grade_scenario(LAB5, _spare(pf, wl)).metrics["fiveYearLossPct"]


def test_the_cold_spare_at_the_start_fails_on_work_and_on_life():
    start = Scenario.model_validate(LABS_BY_ID[LAB5].start)
    assert start.environment.powered_fraction == 0
    assert _failed(LAB5, start) == ["site-work", "five-year-loss"]


def test_the_off_hours_set_the_life():
    """Off every night fails the loss line alone, however hard the days are;
    60% powered is the first 5% step that holds it."""
    assert _failed(LAB5, GAMING_ATTEMPTS[LAB5]["off every night"]) == ["five-year-loss"]
    assert _loss(0.0) > 7 and _loss(0.5) > 0.9
    assert _loss(0.55) > 0.5 >= _loss(0.6)


def test_the_load_barely_moves_the_life():
    light = _loss(0.6, Workload(cpu_pct=0))
    full = _loss(0.6, Workload(cpu_pct=100, mem_pct=100, storage_pct=100, accel_pct=100))
    assert abs(light - full) < 0.05 < _loss(0.55) - _loss(0.6)


def test_site_work_and_wall_are_day_averages():
    m = grade_scenario(LAB5, REFERENCE_SOLUTIONS[LAB5]).metrics
    assert m["poweredFraction"] == 0.6
    assert m["siteWorkRateW"] == round(m["workRateW"] * 0.6, 1)
    assert m["siteWallW"] == round(m["meanWallW"] * 0.6, 1)


def test_each_dodge_of_the_spare_lab_fails_on_its_own_line():
    tries = GAMING_ATTEMPTS[LAB5]
    assert _failed(LAB5, tries["zero load, always on"]) == ["site-work"]
    assert _failed(LAB5, tries["a chemical filter instead"]) == ["no-chem-filter"]
    assert _failed(LAB5, tries["cleaner coupons"]) == ["silver-coupon", "copper-coupon"]
    assert "humid-site" in _failed(LAB5, tries["dry the air mid-run"])
    assert "warm-site" in _failed(LAB5, tries["cool the cabinet"])


# --- Against the independent implementation (tools/fan_network_tables.py) -------

def _tool():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[3] / "tools" / "fan_network_tables.py"
    spec = importlib.util.spec_from_file_location("fan_network_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_engines_zoned_ducts_match_the_second_solver():
    """The engine's settled zone-first point, re-solved by the tool at the
    engine's own duct speeds: the split between the ducts and the share
    that runs backwards agree to the trace's rounding."""
    tool = _tool()
    tr, _, _ = _run(ZONED)
    for s in (tr[300], tr[600], tr[-1]):
        speeds = (s.zone_rpm_pct["lane-a"] / 100, s.zone_rpm_pct["lane-b"] / 100)
        split, back = tool.duct_split(tool.ENGINE_SLED,
                                      ["stopped", "live", "live", "live"], speeds)
        assert abs(s.zone_cfm["lane-a"] / s.zone_cfm["lane-b"] - split) < 0.02 * split
        assert abs(s.backflow_cfm / s.airflow_cfm - back) < 0.01


def test_slowing_the_far_lane_gives_the_near_lane_air_in_the_tool_too():
    rows = _tool().zone_first_rows(_tool().ENGINE_SLED)
    nears = [r[1] for r in rows]
    assert nears == sorted(nears)  # far speed falls down the rows
    assert rows[0][1] < 42 < rows[-1][1]


def _corrosion_tool():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[3] / "tools" / "corrosion_tables.py"
    spec = importlib.util.spec_from_file_location("corrosion_tables", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_spare_labs_break_even_agrees_with_the_second_implementation():
    """The tool finds the powered share where the five-year loss crosses 0.5%
    from the engine's settled air rise alone; the lab passes its loss line
    just above that share and fails it just below."""
    tool = _corrosion_tool()
    coupons = {"silver": 600, "copper": 800}
    trace, _, _ = simulate(_spare(0.6))
    rise = trace[-1].delta_t_c / 2.0  # siteair's board: mid-box air
    u_star = tool.break_even_fraction(30, 80, rise, coupons, loss_pct=0.5)
    assert 0.55 < u_star < 0.6
    up, down = round(u_star + 0.02, 3), round(u_star - 0.02, 3)
    above = grade_scenario(LAB5, _spare(up))
    assert "five-year-loss" not in [c.id for c in above.criteria if not c.passed]
    assert "five-year-loss" in _failed(LAB5, _spare(down))
    assert abs(above.metrics["fiveYearLossPct"]
               - tool.five_year_loss(30, 80, rise, up, coupons)) < 0.02
