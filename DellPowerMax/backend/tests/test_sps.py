"""The SPS vault-energy model (DCI-193, spec_sps.md): the engine's time-stepped
discharge against the independent quadrature tool, the four tables, and the
promise that the default trace carries none of it."""

from __future__ import annotations

import importlib.util
from math import sqrt
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import sps
from app.engine import Battery, simulate
from app.main import app
from app.study import study
from twinkit.testing import assert_engine_is_pure

TOOL = Path(__file__).resolve().parents[3] / "tools" / "powermax_sps_tables.py"
_spec = importlib.util.spec_from_file_location("powermax_sps_tables", TOOL)
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

# age: (runtime s, stranded, limit GB) at 25 and at 35 degrees C.
TABLE_1 = {
    0: ((344.3, 0.227, 1081.6), (344.3, 0.227, 1081.6)),
    1: ((286.6, 0.288, 897.0), (238.2, 0.344, 742.1)),
    2: ((264.3, 0.313, 825.6), (200.2, 0.392, 620.6)),
    3: ((247.9, 0.332, 773.1), (173.4, 0.430, 534.9)),
    5: ((222.9, 0.363, 693.3), (135.0, 0.489, 412.2)),
    7: ((203.7, 0.388, 631.7), (107.5, 0.537, 324.0)),
}
CELLS = [(age, temp) for age in TABLE_1 for temp in (25, 35)]
client = TestClient(app)


def test_model_is_pure():
    import app.sps as module
    import app.study as study_module

    assert_engine_is_pure(module)
    assert_engine_is_pure(study_module)


@pytest.mark.parametrize("age,temp", CELLS)
def test_table_1_from_both_integrators(age, temp):
    tau, soc, limit = TABLE_1[age][0 if temp == 25 else 1]
    mine = sps.battery_state(age, temp)
    theirs, their_soc = tool.tau(age, temp)
    for seconds, stranded in ((mine.runtime_s, mine.stranded_soc), (theirs, their_soc)):
        assert seconds == pytest.approx(tau, abs=0.5)
        assert stranded == pytest.approx(soc, abs=0.0015)
    assert mine.limit_gb == pytest.approx(limit, abs=1.0)
    assert tool.limit_gb(theirs) == pytest.approx(limit, abs=1.0)
    assert mine.runtime_s == pytest.approx(theirs, abs=0.1)


@pytest.mark.parametrize("age,temp", CELLS)
def test_voltage_cut_off_stops_every_discharge(age, temp):
    q, r = sps.aged(sps.PACK, sps.AGING, age, temp)
    _, reason, s_end = sps.runtime_s(sps.PACK, r, q, sps.FLUSH.p_b)
    assert reason == "voltage"
    assert s_end == pytest.approx(sps.cutoff_soc(sps.PACK, r, sps.FLUSH.p_b), abs=0.001)
    # Lemma 1 could only bind first if P_b R exceeded V_min squared.
    assert sps.FLUSH.p_b * r < sps.PACK.v_min ** 2


def test_the_other_two_stops_are_reachable():
    assert sps.runtime_s(sps.PACK, 5.0, 1.25, sps.FLUSH.p_b)[1] == "power"
    seconds, reason, s_end = sps.runtime_s(sps.PACK, 0.0, 1.25, sps.FLUSH.p_b)
    assert reason in ("empty", "voltage") and s_end == pytest.approx(0.0, abs=1e-3)
    assert seconds > sps.battery_state(0, 25).runtime_s


@pytest.mark.parametrize("age,temp", [(0, 25), (5, 35), (7, 35)])
def test_energy_balance(age, temp):
    """Chemical energy taken out of the cells = load energy + resistive loss."""
    q, r = sps.aged(sps.PACK, sps.AGING, age, temp)
    d = sps.discharge(sps.PACK, r, q, sps.FLUSH.p_b)
    chemical = 3600 * q * (sps.PACK.v_min * (1 - d.s_end) + sps.PACK.dv * (1 - d.s_end ** 2) / 2)
    assert chemical - d.joules_lost_in_r == pytest.approx(sps.FLUSH.p_b * d.seconds, rel=2e-4)


def test_runtime_falls_with_age_and_heat():
    for temp in (25, 35):
        by_age = [sps.battery_state(a, temp).runtime_s for a in range(8)]
        assert all(a > b for a, b in zip(by_age, by_age[1:]))
    for age in (1, 3, 7):
        by_temp = [sps.battery_state(age, t).runtime_s for t in (20, 25, 30, 35, 40)]
        assert all(a > b for a, b in zip(by_temp, by_temp[1:]))


def test_first_order_runtime_is_six_percent_high():
    exact = sps.battery_state(0, 25).runtime_s
    assert tool.first_order_tau(0, 25) / exact - 1 == pytest.approx(0.063, abs=0.005)


def test_table_2_naive_overstates_the_old_warm_battery():
    for age, temp, naive_tau, naive_gb in ((0, 25, 457.2, 1443.2), (5, 25, 365.8, 1150.5),
                                           (3, 35, 320.9, 1007.0), (5, 35, 281.3, 880.0)):
        q, _ = sps.aged(sps.PACK, sps.AGING, age, temp)
        mine = sps.naive_runtime_s(sps.PACK, q)
        for seconds in (mine, tool.naive_tau(age, temp)):
            assert seconds == pytest.approx(naive_tau, abs=0.5)
            assert sps.limit_from_runtime_gb(sps.FLUSH, seconds) == pytest.approx(naive_gb, abs=1.0)
    old = next(r for r in study().sweep if r.age_years == 5 and r.cabinet_c == 35)
    assert old.naive_limit_gb / old.limit_gb == pytest.approx(2.1, abs=0.05)


@pytest.mark.parametrize("temp,years", [(20, 24.4), (25, 12.3), (30, 6.3), (35, 3.3), (40, 1.8)])
def test_table_3_crossing_times(temp, years):
    mine = sps.crossing_years(512, temp)
    theirs = tool.crossing(512, temp)
    assert mine == pytest.approx(years, abs=0.05)
    assert theirs == pytest.approx(years, abs=0.05)
    assert mine == pytest.approx(theirs, abs=0.02)


def test_crossing_edges():
    assert sps.crossing_years(2000, 25) == 0.0
    assert sps.crossing_years(1, 20) is None


def test_table_4_mirrored_pair():
    p = sps.normal_cdf(-sps.failure_z(0.06, 1.25))
    assert p == pytest.approx(4.3e-4, rel=0.01)
    assert sps.pair_loss_probability(0.06, 1.25, 0.0) == pytest.approx(p * p, rel=1e-12)
    for rho, value in ((0.0, 1.8e-7), (0.5, 1.7e-5), (0.9, 1.8e-4)):
        mine = sps.pair_loss_probability(0.06, 1.25, rho)
        assert mine == pytest.approx(value, rel=0.03)
        assert tool.pair_loss(rho) == pytest.approx(mine, rel=1e-4)
    ratio = sps.pair_loss_probability(0.06, 1.25, 0.5) / (p * p)
    assert 85 < ratio < 100  # "about 90 times weaker than independent"


def test_the_weaker_director_sets_the_limit():
    assert sps.weaker_director(0, 5, 35) == sps.battery_state(5, 35)
    assert sps.weaker_director(5, 0, 35) == sps.battery_state(5, 35)


def test_a_measured_runtime_can_be_used_directly():
    assert sps.limit_from_runtime_gb(sps.FLUSH, 135.0) == pytest.approx(412.0)
    assert sps.limit_from_runtime_gb(sps.FLUSH, 1.0) == 0.0


def test_dump_all_needs_a_nearly_new_battery():
    need = study().dump_all_runtime_s
    assert need == pytest.approx(326, abs=0.5)
    assert sps.battery_state(0, 25).runtime_s > need > sps.battery_state(1, 25).runtime_s


FIELDS = ("spsRuntimeS", "spsStrandedSoc", "writePendingLimitGb")


def test_default_trace_is_untouched():
    text = client.get("/api/poweron").text
    assert not any(f in text for f in FIELDS)
    assert client.get("/api/poweron?scenario=power-on&ageYears=5").json() == client.get("/api/poweron").json()


def test_battery_scenario_changes_only_the_self_test_step():
    base, aged = simulate(), simulate(Battery(5, 35))
    changed = [a for a, b in zip(base, aged) if a != b]
    assert [s.label for s in changed] == ["Standby power supply self-test"]
    step = next(s for s in aged if s.write_pending_limit_gb is not None)
    assert step.write_pending_limit_gb == pytest.approx(412, abs=1)
    assert step.description.startswith(changed[0].description)
    assert "Illustrative battery" in step.description


def test_battery_scenario_api():
    wire = client.get("/api/poweron?scenario=battery-aging").json()["trace"]
    step = [s for s in wire if "writePendingLimitGb" in s]
    assert len(step) == 1 and all(f in step[0] for f in FIELDS)
    assert step[0]["writePendingLimitGb"] == pytest.approx(1081.6, abs=1)
    for level in (1, 2, 3, 4, 5):
        s = client.get(f"/api/poweron?scenario=battery-aging&ageYears=5&cabinetC=35&level={level}")
        assert "llustrative" in s.json()["trace"][2]["description"] or level == 1
    assert [x["id"] for x in client.get("/api/scenarios").json()] == ["power-on", "battery-aging"]
    assert client.get("/api/poweron?scenario=nope").status_code == 404
    assert client.get("/api/poweron?scenario=battery-aging&ageYears=99").status_code == 422


def test_study_copy_states_the_correlation_caveat_and_claims_nothing_for_dell():
    body = client.get("/api/sps").json()
    assert "two batteries of one age" in body["mirrorNote"]
    assert "illustrative" in body["caveat"]
    assert body["sources"][0]["url"].startswith("https://cdn2.hubspot.net/")
    assert len(body["sweep"]) == 16 and all(r["stopReason"] == "voltage" for r in body["sweep"])
    assert client.get("/api/sps?level=1").json()["mirrorNote"] != body["mirrorNote"]
