"""The HTTP surface: every route answers, and the cost route takes a reader's assumptions."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app as api
from app.menu import MENU

client = TestClient(api)


@pytest.mark.parametrize("path", ["/api/health", "/api/anatomy", "/api/licence", "/api/scenarios", "/api/menu",
                                  "/api/catalog", "/api/usecases", "/api/tour", "/api/levels"])
def test_routes_answer(path):
    assert client.get(path).status_code == 200


def test_menu_is_the_eighteen_rows_with_both_sources_figures():
    rows = client.get("/api/menu").json()
    assert [r["id"] for r in rows] == [c.id for c in MENU]
    f = next(r for r in rows if r["id"] == "9175f")
    assert (f["cores"], f["tdpW"], f["baseGhz"], f["cacheMb"]) == (16, 320, 4.2, 512)
    assert (f["allCoreGhz"], f["maxGhz"], f["amdListUsd"]) == (4.55, 5.0, 3703)
    assert f["listedPriceUsd"] == 13492.86 and f["fSeries"] and not f["fitsDefaultHeatsink"]
    assert sum(r["fitsDefaultHeatsink"] for r in rows) == 5


def test_cost_with_no_body_is_the_story_at_no_licence():
    v = client.post("/api/cost", json={}).json()
    assert v["best"] == "9845" and v["licencePerCoreYear"] == 0 and v["licenceSharePct"] == 0
    assert [c["licencePerCoreYear"] for c in v["crossovers"]] == [14.92, 268.35, 12617.1]
    assert v["fitsDefaultHeatsink"] is False and v["basis"]["estimate"] is False


def test_cost_takes_a_licence_and_other_assumptions():
    v = client.post("/api/cost", json={"licencePerCoreYear": 2000}).json()
    assert v["best"] == "9575f" and v["licenceSharePct"] == 96.6
    est = client.post("/api/cost", json={"licencePerCoreYear": 2000, "model": "cube-root", "hardware": "flat"}).json()
    assert est["best"] == "9175f" and est["basis"]["estimate"] is True
    years = client.post("/api/cost", json={"years": 1}).json()
    assert years["crossovers"][0]["licencePerCoreYear"] > 14.92  # dearer hardware a year: later crossovers


@pytest.mark.parametrize("body", [{"licencePerCoreYear": -1}, {"years": 0}, {"years": 11}, {"model": "spec-int"},
                                  {"hardware": "street"}, {"energyUsdPerKwh": -0.1}])
def test_out_of_range_assumptions_are_refused(body):
    assert client.post("/api/cost", json=body).status_code == 422
