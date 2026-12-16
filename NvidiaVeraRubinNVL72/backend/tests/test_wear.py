"""The wear budget (DCI-254): cycles come from the trace's joins, ratings are
tagged, and the reseat habit is what spends the budget."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import wear
from app.anatomy import INTERNAL
from app.engine import SERVICED, simulate
from app.main import app
from app.scenarios import simulate_midplane_fault, simulate_module_not_seated
from twinkit.testing import assert_engine_is_pure


def test_wear_is_pure():
    assert_engine_is_pure(wear)


def test_cycles_sum_to_the_ledgers_mating_actions_on_every_step():
    trace = simulate()
    for s, used in zip(trace, wear.cycles_by_step(trace)):
        assert sum(used.values()) == s.mates_made_total, s.phase
        assert s.cycles_used_max == max(used.values()), s.phase
    assert trace[-1].mates_made_total == 12


def test_only_the_swapped_slot_is_at_two():
    used = wear.cycles_by_connection(simulate())
    swapped = {c.id for c in INTERNAL if c.source == SERVICED}
    assert len(swapped) == 2
    assert used == {c.id: 2 if c.id in swapped else 1 for c in INTERNAL}


def test_a_new_assembly_starts_its_count_again():
    by = {s.phase: s.cycles_used_max for s in simulate_midplane_fault()}
    assert (by["drain"], by["swap-assembly"], by["repopulate"]) == (1, 0, 1)
    assert simulate_module_not_seated()[-1].cycles_used_max == 1


def test_the_lower_rating_binds(monkeypatch):
    assert wear.binding_rating().id == "io"
    low = wear.RATINGS[1].model_copy(update={"cycles": 50})
    monkeypatch.setattr(wear, "RATINGS", [wear.RATINGS[0], low])
    assert wear.binding_rating().id == "liquid"
    # The busbar's published 50 is lower than the 200, and does not bind.
    assert simulate()[-1].cycles_rated == wear.wear_budget().cycles_rated == 50


def test_years_fall_as_reseats_rise_and_the_table_is_reproduced():
    rows = {r.id: r for r in wear.wear_budget().rows}
    ordered = sorted(rows.values(), key=lambda r: r.reseats_per_year)
    years = [r.years_to_budget for r in ordered]
    assert years == sorted(years, reverse=True) and len(set(years)) == len(years)
    table = [r for r in rows.values() if r.in_table]
    assert [r.cycles_per_year for r in table] == [0.05, 1.05, 12.05, 52.05]
    # 199 cycles left after the factory mate.
    assert [r.years_to_budget for r in table] == [3980.0, 189.5, 16.5, 3.8]


def test_years_to_budget_edges():
    assert wear.years_to_budget(0, 200) is None
    assert wear.years_to_budget(1, 200, 250) == 0
    assert wear.years_to_budget(52.05, 200) == pytest.approx(3.84, abs=0.01)


def test_the_api_tags_every_rating():
    body = TestClient(app).get("/api/assemble").json()
    ratings = {r["id"]: r for r in body["wear"]["ratings"]}
    assert {k: r["basis"] for k, r in ratings.items()} == {
        "io": "estimate", "liquid": "estimate", "edge": "source",
    }
    assert ratings["edge"]["cycles"] == 50 and ratings["edge"]["source"]["url"]
    assert "estimates" in body["wear"]["note"]
    assert (body["trace"][-1]["cyclesUsedMax"], body["trace"][-1]["cyclesRated"]) == (2, 200)
