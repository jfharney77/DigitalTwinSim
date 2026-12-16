"""TI-047: the cohort split by material."""

from __future__ import annotations

from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import engine, materials
from app.leveling import LEVELS, leveled, registry
from app.main import app

ROWS = {r.id: r for r in materials.rows()}


def test_module_is_pure():
    assert_engine_is_pure(materials)


def test_every_material_closes_in_whole_grams():
    for r in ROWS.values():
        assert r.reused_grams + r.reclaimed_grams + r.lost_grams == r.input_grams, r.id
        assert min(r.reused_grams, r.reclaimed_grams, r.lost_grams) >= 0, r.id


def test_columns_are_the_traces_totals():
    final = engine.simulate()[-1]
    assert sum(r.input_grams for r in ROWS.values()) == final.mass_kg * 1000
    assert sum(r.reused_grams for r in ROWS.values()) == final.reused_kg * 1000
    assert sum(r.reclaimed_grams for r in ROWS.values()) == final.reclaimed_kg * 1000
    assert sum(r.lost_grams for r in ROWS.values()) == final.lost_kg * 1000


def test_zero_cobalt_yield_barely_moves_the_mass_rate():
    base = materials.mass_rate(materials.rows())
    none = materials.mass_rate(materials.rows({"cobalt": 0}))
    assert 0 < base - none < 2.5
    assert (round(base, 1), round(none, 1)) == (95.5, 94.6)  # the note's numbers


def test_the_headline_rates():
    out = materials.build()
    assert out.mass_rate_percent == 95.5
    assert (out.lowest_critical_id, out.lowest_critical_percent) == ("gold", 72.8)
    assert ROWS["cobalt"].input_grams == 325_000  # 65 g in each of 5,000
    assert ROWS["gold"].input_grams == 500  # 100 mg each


def test_reuse_floors_every_rate_and_lithium_at_zero_is_62():
    assert all(r.recovery_percent >= 62 for r in ROWS.values())
    zero = {r.id: r for r in materials.rows({"lithium": 0})}
    assert zero["lithium"].recovery_percent == 62.0


def test_every_figure_is_an_estimate_or_the_opened_source():
    for r in ROWS.values():
        for basis in (r.mass_basis, r.yield_basis):
            assert basis in (materials.ESTIMATE, materials.SOURCE_URL), r.id


def test_notes_are_authored_at_five_levels():
    for note in materials.build().notes:
        assert set(registry()[note]) == set(LEVELS)
    assert leveled(materials.build(), 1).notes != leveled(materials.build(), 5).notes


def test_endpoint():
    client = TestClient(app)
    got = client.get("/api/materials").json()
    assert got["massRatePercent"] == 95.5 and len(got["rows"]) == 9
    assert client.get("/api/materials?level=1").json()["rows"] == got["rows"]
