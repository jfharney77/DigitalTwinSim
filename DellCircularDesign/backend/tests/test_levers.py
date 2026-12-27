"""DCI-200: virgin material per device-year, and the derived 46 %."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import engine, levers
from app.main import app


def _build(repaired=7, second=3, yield_=levers.FEEDSTOCK_YIELD):
    return levers.build(
        mass_kg=10_000,
        devices=5_000,
        reused_kg=6_200,
        reclaimed_kg=3_350,
        first_share=0.34,
        unrepaired_years=4,
        repaired_years=repaired,
        second_life_years=second,
        feedstock_yield=yield_,
    )


def test_module_is_pure():
    assert_engine_is_pure(levers)


def test_the_six_rows():
    rows = {r.id: r for r in _build().rows}
    expected = {
        "baseline": (0.330, 0.0),
        "repair": (0.189, -42.9),
        "reuse": (0.225, -31.7),
        "recycle": (0.270, -18.2),
        "repair-reuse": (0.149, -54.9),
        "all": (0.122, -63.1),
    }
    assert set(rows) == set(expected)
    for case, (kg, change) in expected.items():
        assert round(rows[case].virgin_kg, 3) == kg, case
        assert rows[case].change_percent == change, case


def test_second_pass_share():
    assert round(levers.second_pass_share(3_350, 1.0, 0.34, 10_000), 3) == 0.561
    assert round(levers.second_pass_share(3_350, 0.543, 0.34, 10_000), 2) == 0.46
    assert round(levers.yield_needed(3_350, 0.46, 0.34, 10_000), 3) == 0.543


def test_carry_over():
    out = _build()
    assert out.carry_over_next_percent == 18.2
    assert out.carry_over_after_percent == 3.3
    assert out.refurbished_devices == 3_100


def test_the_typed_46_is_now_derived():
    assert engine.SECOND_PASS_RECYCLED_PERCENT == 46
    assert engine.simulate()[-1].recycled_input_percent == 46


def test_repair_then_reuse_then_recycling_at_the_defaults():
    """The twin's docstring: service life is the largest lever."""
    assert _build().ranking == ["repair", "reuse", "recycle"]


def test_the_ranking_comes_from_the_formula():
    """Shorten the repair gain and repair stops being first."""
    out = _build(repaired=5)
    assert out.ranking == ["reuse", "repair", "recycle"]
    cuts = [r.change_percent for r in out.rows[1:]]
    assert cuts == sorted(cuts, reverse=True)


def test_endpoints():
    client = TestClient(app)
    got = client.get("/api/levers").json()
    assert got["ranking"] == ["repair", "reuse", "recycle"]
    assert client.post("/api/levers", json={}).json() == got
    other = client.get("/api/levers", params={"feedstockYield": 1}).json()
    assert other["nextRecycledPercent"] == 56.1
    assert client.get("/api/levers", params={"feedstockYield": 2}).status_code == 422
    assert client.get("/api/levers?level=1").json()["notes"] != got["notes"]
