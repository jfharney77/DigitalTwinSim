"""Site air (DCI-288): humidity at the board, the coupon rate moved to the
board, and the life that follows.

The physics is tested in ``twinkit/tests/test_corrosion.py`` against a steam
table, the catalog item's tables and a second implementation. These tests
are about the twin: that a scenario with no humidity is untouched, what the
engine's own air rise makes of the item's figures, and the three guided
scenarios.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import siteair
from app.engine import simulate
from app.main import app
from app.models import Environment, Scenario, SimEvent
from app.presets import CELL_SITE, GUIDED_SCENARIOS, IDLE, RAN
from twinkit import corrosion as co
from twinkit.testing import assert_engine_is_pure

client = TestClient(app)
GUIDED = {g.id: g for g in GUIDED_SCENARIOS}


def answer(scenario: Scenario):
    trace, _, summary = simulate(scenario)
    return siteair.annotate(scenario, trace, summary)


def coastal(**env):
    base = dict(inlet_c=30, rh_pct=80, silver_rate_a_month=600, copper_rate_a_month=800)
    return Scenario(config=CELL_SITE, workload=RAN, warm_start=True,
                    environment=Environment(**{**base, **env}))


def test_the_module_is_pure():
    assert_engine_is_pure(siteair)


# --- Off by default ----------------------------------------------------------

def test_without_a_humidity_nothing_is_added_anywhere():
    assert Environment().rh_pct is None
    dumped = Environment().model_dump(by_alias=True)
    for key in ("rhPct", "silverRateAMonth", "copperRateAMonth", "chemFilterEff",
                "poweredFraction"):
        assert key not in dumped
    body = client.get("/api/simulate").json()
    assert "siteAir" not in body["summary"]
    for key in ("boardRhPct", "dewPointC", "condensing"):
        assert key not in body["trace"][0]
    assert not any(v["ruleId"] == "site-air" for v in body["validations"])
    scenario = Scenario(config=CELL_SITE, workload=RAN)
    trace, _, summary = simulate(scenario)
    assert siteair.annotate(scenario, trace, summary) == (trace, summary)


def test_humidity_changes_nothing_the_engine_reports():
    dry = simulate(Scenario(config=CELL_SITE, workload=RAN, warm_start=True,
                            environment=Environment(inlet_c=30)))
    wet = simulate(coastal())
    assert dry[0] == wet[0] and dry[2] == wet[2]


def test_the_default_coupons_are_inside_g1():
    env = Environment(rh_pct=50)
    assert co.isa_class(env.copper_rate_a_month, env.silver_rate_a_month) == "G1"


# --- The board's humidity ----------------------------------------------------

def test_the_running_board_is_drier_than_the_air_that_came_in():
    trace, summary = answer(coastal())
    s = trace[-1]
    # Half the box's own 30.9 K air rise, from the engine.
    assert s.delta_t_c == pytest.approx(30.9, abs=0.1)
    assert s.board_rh_pct == pytest.approx(
        co.board_rh_pct(30, 80, 30 + s.delta_t_c / 2), abs=0.05)
    assert s.board_rh_pct == pytest.approx(34.5, abs=0.1)
    assert s.dew_point_c == pytest.approx(26.17, abs=0.01)
    air = summary.site_air
    assert air.wet_dust_off and not air.wet_dust_on
    assert air.inlet_rh_pct == 80 and air.board_rh_pct == pytest.approx(34.5, abs=0.1)


def test_a_dark_sled_sits_at_the_inlets_humidity():
    scenario = coastal().model_copy(update={
        "events": [SimEvent(at_s=60, action="kill-psu")], "duration_s": 120})
    trace, _ = answer(scenario)
    assert not trace[-1].powered_on and trace[-1].board_rh_pct == 80.0
    assert trace[30].board_rh_pct < 40


def test_a_steady_powered_server_never_condenses():
    for inlet, rh in ((30, 80), (45, 95), (5, 100), (-20, 90)):
        trace, summary = answer(coastal(inlet_c=inlet, rh_pct=rh))
        assert summary.site_air.condensing_seconds == 0
        assert not any(s.condensing for s in trace)


# --- Off against on ----------------------------------------------------------

def test_the_cold_spare_corrodes_many_times_faster_than_the_running_server():
    """The item's 37 times is for an assumed 10 K rise. This build's air
    rises 30.9 K, so mid-box air is 15.5 K warmer and the ratios are larger:
    78 for copper (the item's law) and 15 for silver."""
    _, summary = answer(coastal())
    copper, silver = summary.site_air.metals
    assert (copper.metal, silver.metal) == ("copper", "silver")
    assert copper.off_over_on == pytest.approx(78.1, abs=0.3)
    assert silver.off_over_on == pytest.approx(14.6, abs=0.2)
    assert copper.on_ratio == pytest.approx(
        co.rate_ratio(30, 80, 30 + 30.91 / 2, co.LAWS["copper"]), abs=1e-4)
    assert (copper.severity, silver.severity, summary.site_air.isa_class) == ("G2", "G2", "G2")


def test_the_duty_cycle_is_dominated_by_the_hours_off():
    on = answer(coastal())[1].site_air
    half = answer(coastal(powered_fraction=0.5))[1].site_air
    off = answer(coastal(powered_fraction=0))[1].site_air
    for a, b, c in zip(on.metals, half.metals, off.metals):
        assert c.board_rate_a_month == a.coupon_rate_a_month       # the coupon itself
        assert b.board_rate_a_month == pytest.approx(
            (a.board_rate_a_month + c.board_rate_a_month) / 2, abs=0.11)
        assert a.median_years > b.median_years > c.median_years
    assert on.loss_five_years_pct == 0.0
    assert half.loss_five_years_pct == pytest.approx(0.95, abs=0.02)
    assert off.loss_five_years_pct == pytest.approx(7.28, abs=0.05)
    assert off.binding_metal == "silver"


def test_life_falls_with_coupon_rate_humidity_and_off_time_and_rises_with_the_filter():
    def median(**env):
        air = answer(coastal(**{"powered_fraction": 0.5, **env}))[1].site_air
        return min(m.median_years for m in air.metals)
    base = median()
    assert median(silver_rate_a_month=1200, copper_rate_a_month=1600) < base
    assert median(powered_fraction=0.2) < base
    assert median(chem_filter_eff=0.8) == pytest.approx(5 * base, rel=0.01)
    # Humidity: the running half of the time corrodes faster in damper air.
    wetter = answer(coastal(rh_pct=95))[1].site_air.metals[0].on_ratio
    drier = answer(coastal(rh_pct=50))[1].site_air.metals[0].on_ratio
    assert wetter > 0 and drier > 0
    rate = lambda rh: co.g(30 + 15.455, co.board_rh_pct(30, rh, 30 + 15.455))  # noqa: E731
    assert rate(95) > rate(80) > rate(50)


def test_a_clean_coupon_never_fails():
    _, summary = answer(coastal(silver_rate_a_month=0, copper_rate_a_month=0))
    for metal in summary.site_air.metals:
        assert metal.median_years is None and metal.years_to_one_pct is None
        assert metal.loss_five_years_pct == 0
    assert summary.site_air.loss_five_years_pct == 0


def test_the_read_out_says_which_guess_it_leans_on():
    air = answer(coastal())[1].site_air
    assert set(air.life_sensitivity) == {"n", "beta", "h_d", "w", "ea_ev"}
    # Running all the time, life follows the board's rate: more humidity
    # exponent or a taller wet-dust step both lengthen the running life
    # against the coupon, a higher activation energy shortens it.
    assert air.life_sensitivity["n"] > 0.5 and air.life_sensitivity["beta"] > 0.5
    assert air.life_sensitivity["ea_ev"] < 0
    # A cold spare is the coupon: no guess about the rate law moves it.
    spare = answer(coastal(powered_fraction=0))[1].site_air
    assert all(v == 0 for v in spare.life_sensitivity.values())
    assert spare.loss_sigma_sensitivity < 0
    assert "Illustrative" in air.note and "ratios" in air.note


# --- The guided scenarios ----------------------------------------------------

def test_the_coastal_scenario():
    trace, summary = answer(GUIDED["coastal-cell-site"].scenario)
    air = summary.site_air
    assert air.isa_class == "G2" and air.board_rh_pct == pytest.approx(34.5, abs=0.1)
    assert [m.on_ratio for m in air.metals] == pytest.approx([0.0128, 0.0687], abs=2e-4)
    assert air.loss_five_years_pct == 0.0


def test_the_factory_scenario_and_its_filter():
    g = GUIDED["factory-chem-filter"].scenario
    filtered = answer(g)[1].site_air
    bare = answer(g.model_copy(update={"environment": g.environment.model_copy(
        update={"chem_filter_eff": 0})}))[1].site_air
    always_on = answer(g.model_copy(update={"environment": g.environment.model_copy(
        update={"chem_filter_eff": 0, "powered_fraction": 1})}))[1].site_air
    assert filtered.isa_class == bare.isa_class == "G3"
    assert filtered.board_rh_pct == pytest.approx(42.5, abs=0.1)
    assert [m.board_rate_a_month for m in filtered.metals] == pytest.approx([115.6, 107.2], abs=0.2)
    assert [m.board_rate_a_month for m in bare.metals] == pytest.approx([578.0, 535.8], abs=0.5)
    assert filtered.loss_five_years_pct == pytest.approx(0.01, abs=0.01)
    assert bare.loss_five_years_pct == pytest.approx(4.27, abs=0.05)
    # Never switching it off buys about as much as the filter does here.
    assert always_on.loss_five_years_pct == pytest.approx(0.01, abs=0.01)


def test_the_cold_box_condenses_until_the_drives_catch_up():
    g = GUIDED["cold-box-humid-day"].scenario
    trace, summary = answer(g)
    assert trace[0].dew_point_c == pytest.approx(-7.92, abs=0.01)
    assert trace[61].dew_point_c == pytest.approx(21.31, abs=0.01)
    wet = [s.t for s in trace if s.condensing]
    assert wet[0] == 60 and wet[-1] == 349 and len(wet) == 290
    assert summary.site_air.condensing_seconds == 290
    # The processor is through the dew point in seconds; the drives set it.
    last = trace[349]
    assert last.cpu_temp_c > last.dew_point_c > last.drive_temp_c


def test_humidity_can_step_during_a_run():
    scenario = Scenario(
        config=CELL_SITE, workload=IDLE, warm_start=True, duration_s=120,
        environment=Environment(inlet_c=25, rh_pct=40),
        events=[SimEvent(at_s=60, action="set-humidity", value=90)],
    )
    trace, log, summary = simulate(scenario)
    trace, summary = siteair.annotate(scenario, trace, summary)
    assert trace[59].dew_point_c < trace[60].dew_point_c
    assert trace[60].board_rh_pct / trace[59].board_rh_pct == pytest.approx(90 / 40, rel=0.02)
    assert any(e.t == 60 and "90% relative humidity" in e.message for e in log)
    # With the model off the event says nothing and does nothing.
    off = scenario.model_copy(update={"environment": Environment(inlet_c=25)})
    assert not any("humidity" in e.message for e in simulate(off)[1])


# --- Over the wire -----------------------------------------------------------

def test_the_served_answer_carries_the_read_out_and_the_rule():
    g = GUIDED["coastal-cell-site"].scenario
    body = client.post("/api/simulate", json=g.model_dump(by_alias=True)).json()
    air = body["summary"]["siteAir"]
    assert air["isaClass"] == "G2" and air["bindingMetal"] == "silver"
    assert air["metals"][0]["offOverOn"] == pytest.approx(78.1, abs=0.3)
    assert body["trace"][-1]["boardRhPct"] == pytest.approx(34.5, abs=0.1)
    assert body["trace"][-1]["condensing"] is False
    rule = next(v for v in body["validations"] if v["ruleId"] == "site-air")
    assert rule["level"] == "warning" and "60%" in rule["message"]
    dry = g.model_copy(update={"environment": g.environment.model_copy(update={"rh_pct": 40})})
    body = client.post("/api/simulate", json=dry.model_dump(by_alias=True)).json()
    assert next(v for v in body["validations"] if v["ruleId"] == "site-air")["level"] == "ok"


def test_the_spares_planner_still_answers_with_the_new_fields_set():
    g = GUIDED["coastal-cell-site"].scenario
    r = client.post("/api/spares", json={"scenario": g.model_dump(by_alias=True)})
    assert r.status_code == 200
