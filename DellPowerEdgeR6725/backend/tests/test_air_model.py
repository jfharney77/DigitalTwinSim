"""Air density from the inlet (DCI-320): ``airModel`` on
``POST /api/cooling`` sizes the airflow for air at the order's class limit.
The default keeps 1.2 kg/m^3."""

from __future__ import annotations

import pytest

from fastapi.testclient import TestClient

from app.engine import RHO_AIR, air_density, simulate
from app.main import app
from twinkit import air

client = TestClient(app)


def test_the_constant_is_the_default():
    assert simulate() == simulate(air_model="constant")
    assert client.post("/api/cooling", json={}).json() == client.get("/api/cooling").json()
    assert air_density("constant", 45) == RHO_AIR == 1.2


def test_ideal_gas_at_20_c_is_the_constant_within_half_a_percent():
    assert abs(air_density("ideal-gas", 20) / RHO_AIR - 1) < 0.005


@pytest.mark.parametrize("order, limit", [(("9015", "8x25-a", "A2"), 35), (("9015", "8x25-a", "A3"), 40)])
def test_only_the_airflow_moves_and_by_the_density(order, limit):
    const, ideal = simulate(*order), simulate(*order, air_model="ideal-gas")
    assert len(const) == len(ideal)
    air_fields = {"description", "airflow_m3h", "face_velocity_ms",
                  "face_velocity_two_u_ms", "all_air_velocity_ms"}
    assert const[-1].airflow_m3h > 0, "this order has to run on air"
    for a, b in zip(const, ideal):
        assert a.model_dump(exclude=air_fields) == b.model_dump(exclude=air_fields)
        assert b.airflow_m3h == pytest.approx(
            a.airflow_m3h * RHO_AIR / air.density(0, limit), abs=0.2)
    # The words quote the run's own figure.
    assert f"{ideal[-1].airflow_m3h}" in " ".join(s.description for s in ideal)


def test_an_unknown_model_is_refused():
    assert client.post("/api/cooling", json={"airModel": "wet"}).status_code == 422
