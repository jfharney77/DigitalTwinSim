"""The growth planner (DCI-170): the spec's table, and the properties that make
"idle" mean something."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app
from app.planner import GrowthPlan, plan

# (cores growth, TB growth) -> cores, TB, HCI nodes, HCI idle cores, HCI idle TB,
# pools idle cores, pools idle TB at year five.
TABLE = [
    ((0.10, 0.35), (4947, 897, 216, 8877, 3, 45, 3)),
    ((0.20, 0.20), (7644, 498, 120, 36, 2, 36, 2)),
    ((0.35, 0.10), (13775, 322, 216, 49, 578, 49, 28)),
]


@pytest.mark.parametrize("growth,expected", TABLE)
def test_the_spec_table_reproduces(growth, expected):
    r = plan(GrowthPlan(cores_growth=growth[0], tb_growth=growth[1])).rows[-1]
    assert (
        r.cores_needed, r.tb_needed, r.hci_nodes, r.hci_idle_cores,
        round(r.hci_idle_tb), r.pools_idle_cores, round(r.pools_idle_tb),
    ) == expected


def test_the_defaults_are_the_tables_first_row_and_the_twins_estate():
    d = GrowthPlan()
    pooled = next(s for s in simulate() if s.phase == "pools")
    assert d.cores_now == pooled.compute_units * d.cores_per_server
    assert d.tb_now == pooled.storage_tb
    assert (d.cores_growth, d.tb_growth, d.hci_bay_headroom) == (0.10, 0.35, 1.0)


def test_spare_bays_move_the_year_stranding_starts():
    tripled = plan(GrowthPlan(hci_bay_headroom=3.0))
    assert tripled.stranding_year is None
    assert "No capacity is stranded through year 5" in tripled.verdict
    doubled = plan(GrowthPlan(hci_bay_headroom=2.0))
    assert doubled.stranding_year == 4
    assert "year 4" in doubled.verdict
    assert not any(r.hci_bays_full for r in doubled.rows[:3])
    assert all(r.hci_bays_full for r in doubled.rows[3:])


def test_equal_growth_leaves_the_same_idle_cores_both_ways():
    for g in (0.0, 0.05, 0.13, 0.20, 0.5, 1.0):
        for r in plan(GrowthPlan(cores_growth=g, tb_growth=g)).rows:
            assert r.hci_idle_cores == r.pools_idle_cores
            assert not (r.hci_stranded_cores or r.hci_stranded_tb)


def _random_plan(rng: random.Random) -> GrowthPlan:
    return GrowthPlan(
        cores_growth=rng.randint(0, 60) / 100,
        tb_growth=rng.randint(0, 60) / 100,
        hci_bay_headroom=rng.choice([1.0, 1.5, 2.0, 3.0]),
        storage_increment_tb=rng.choice([10.0, 30.0, 50.0, 75.0]),
        cores_per_server=rng.choice([32, 64, 96]),
    )


def test_idle_is_never_negative_and_nothing_is_sold_back():
    rng = random.Random(170)
    for _ in range(300):
        rows = plan(_random_plan(rng)).rows
        for r in rows:
            assert min(r.hci_idle_cores, r.pools_idle_cores) >= 0
            assert min(r.hci_idle_tb, r.pools_idle_tb) >= 0
        for a, b in zip(rows, rows[1:]):
            assert b.hci_nodes >= a.hci_nodes and b.hci_tb >= a.hci_tb
            assert b.pools_servers >= a.pools_servers and b.pools_tb >= a.pools_tb


def test_hci_idle_cores_never_fall_as_storage_outgrows_compute_with_full_bays():
    for cores_growth in (0.0, 0.10, 0.25):
        for headroom in (1.0, 2.0):
            previous = None
            for tb_pct in range(0, 61, 5):
                r = plan(GrowthPlan(cores_growth=cores_growth, tb_growth=tb_pct / 100,
                                    hci_bay_headroom=headroom)).rows[-1]
                if not r.hci_bays_full:
                    continue
                if previous is not None:
                    assert r.hci_idle_cores >= previous
                previous = r.hci_idle_cores


def test_estimates_are_labelled():
    bases = {a.label: a.basis for a in plan(GrowthPlan()).assumptions}
    assert bases["Cores per server or node"] == "estimate"
    assert bases["Storage pool increment"] == "estimate"
    assert bases["Day-one servers"] == "twin"


def test_the_routes_answer_and_bound_their_inputs():
    client = TestClient(app)
    assert client.get("/api/plan").json()["strandingYear"] == 1
    body = {"coresGrowth": 0.1, "tbGrowth": 0.35, "hciBayHeadroom": 2}
    assert client.post("/api/plan", json=body).json()["strandingYear"] == 4
    assert client.post("/api/plan", json={"tbGrowth": 5}).status_code == 422


def test_the_planner_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "planner.py").read_text())
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names <= {"__future__", "fractions", "math", "pydantic", "twinkit.models", "engine"}
