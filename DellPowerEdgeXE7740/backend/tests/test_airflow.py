"""The fan cube-law estimate (DCI-244)."""

import pytest
from fastapi.testclient import TestClient

import app.airflow as airflow
from app import engine
from app.airflow import airflow_fraction, card_cap_watts, estimate
from app.fanmodel import FAN_MODEL
from app.main import app as api
from twinkit.testing import assert_engine_is_pure


def test_pure():
    assert_engine_is_pure(airflow)


def test_constants_are_the_twins():
    assert airflow.FULL_FAN_WATTS == engine.GPU_FAN_WATTS
    assert airflow.OTHER_WATTS == engine.BASEBOARD_WATTS + engine.NIC_WATTS
    assert airflow.CAL_WATTS == engine.DW_CARDS * engine.DW_CAP_WATTS
    assert airflow.CAL_INLET_C == engine.MAX_INLET_C["dw"]
    assert FAN_MODEL.guaranteed_watts == 5800


@pytest.mark.parametrize("cards,inlet,k,fans,load,headroom", [
    (4800, 30, 1.00, 2160, 8160, -2360),
    (4800, 25, 0.89, 1517, 7517, -1717),
    (4800, 20, 0.80, 1106, 7106, -1306),
    (1200, 35, 0.29, 58, 2458, 3342),
    (8 * 455, 30, 0.76, 942, 5782, 18),
])
def test_table(cards, inlet, k, fans, load, headroom):
    e = estimate(cards, inlet)
    assert round(e.airflow, 2) == k
    assert e.fan_watts == pytest.approx(fans, abs=1)
    assert e.zone_load_watts == pytest.approx(load, abs=1)
    assert FAN_MODEL.guaranteed_watts - e.zone_load_watts == pytest.approx(headroom, abs=1)


def test_over_capacity_has_no_fan_figure():
    e = estimate(4800, 35)
    assert round(e.airflow, 2) == 1.14
    assert (e.coolable, e.fan_watts, e.zone_load_watts) == (False, None, None)


def test_fans_rise_with_heat_and_inlet_and_never_pass_full():
    for inlet in range(20, 36):
        last = 0.0
        for cards in range(0, 4801, 100):
            e = estimate(cards, inlet)
            if not e.coolable:
                break
            assert last <= e.fan_watts <= airflow.FULL_FAN_WATTS + 1e-6
            assert airflow_fraction(cards, inlet) <= airflow_fraction(cards, inlet + 1)
            last = e.fan_watts


def test_the_cap_fits_and_one_more_watt_does_not():
    assert card_cap_watts(5800, 30) == pytest.approx(455, abs=5)
    for inlet, cap in enumerate(FAN_MODEL.caps, FAN_MODEL.caps_from_inlet_c):
        assert estimate(8 * cap, inlet).zone_load_watts <= 5800
        over = estimate(8 * (cap + 1), inlet)
        assert over.zone_load_watts is None or over.zone_load_watts > 5800
    caps = FAN_MODEL.caps
    assert len(caps) == 16 and caps[10] == 456
    assert caps == sorted(caps, reverse=True)
    assert card_cap_watts(99999, 30) == 600
    with pytest.raises(ValueError):
        card_cap_watts(1000, 30)


def test_no_room_is_cold_enough_for_eight_600_watt_cards():
    assert airflow.CAL_WATTS + airflow.OTHER_WATTS == 6000 > FAN_MODEL.guaranteed_watts


def test_sensitivity_to_the_assumed_air_limit():
    assert estimate(4800, 25, 60).fan_watts == pytest.approx(1360, abs=1)
    assert estimate(4800, 25, 80).fan_watts == pytest.approx(1623, abs=1)
    for limit in (60, 80):
        assert estimate(1200, 35, limit).fan_watts == pytest.approx(58, abs=1)


def test_trace_estimates_sit_beside_the_nameplate_figures():
    for s in engine.simulate():
        e = estimate(s.accel_watts, s.max_inlet_c)
        assert s.gpu_fan_watts == 2160
        assert s.gpu_fan_watts_estimate == round(e.fan_watts)
        assert s.gpu_zone_load_estimate_watts == round(e.zone_load_watts)
        assert (
            s.gpu_zone_load_estimate_watts + s.gpu_zone_headroom_estimate_watts
            == s.gpu_zone_guaranteed_watts
        )
        if s.population == "dw" and s.cards:
            assert s.gpu_zone_headroom_estimate_watts == s.gpu_zone_headroom_watts
    assert s.gpu_zone_headroom_estimate_watts == 3342


def test_the_copy_never_claims_to_predict_dells_limit():
    client = TestClient(api)
    texts = [client.get(f"/api/poweron?level={n}").json()["fanModel"]["caveat"] for n in (1, 3, 5)]
    assert len(set(texts)) == 3
    assert "cannot explain" in texts[0] and "does not predict" in texts[1]
    assert "is an input" in texts[2]
    assert all("Gaudi 3" in t for t in texts)
