"""Memory training from the DIMM population (app/training.py, DCI-260)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from twinkit.testing import assert_engine_is_pure

from app import training
from app.engine import simulate
from app.main import app as api
from app.training import (
    DEFAULT,
    POPULATIONS,
    Population,
    population_for,
    training_seconds,
    yearly_minutes_saved,
)

client = TestClient(api)
TRAIN = "DDR5 memory training"


def test_pure():
    assert_engine_is_pure(training)


def test_the_default_is_the_traces_120_seconds():
    assert DEFAULT.dimms == 32
    assert training_seconds() == 120
    assert simulate() == simulate(DEFAULT, warm=False)


def test_the_four_builds():
    got = {(p.dimms, p.ranks_per_dimm): training_seconds(p) for p in POPULATIONS}
    assert got == {(16, 1): 45, (16, 2): 70, (32, 1): 70, (32, 2): 120}


def test_time_rises_with_ranks_and_saved_results_beat_every_full_run():
    by_rank = {p.ranks_per_channel: training_seconds(p) for p in POPULATIONS}
    times = [by_rank[r] for r in sorted(by_rank)]
    assert times == sorted(set(times))
    assert all(training_seconds(p, warm=True) < training_seconds(p) for p in POPULATIONS)


def test_empty_channels_do_not_shorten_the_wait():
    assert training_seconds(Population(2, 2, channels_filled=8)) == 120


@pytest.mark.parametrize("bad", [(0, 1, 16), (3, 1, 16), (1, 4, 16), (1, 1, 0), (1, 1, 17)])
def test_impossible_populations_are_refused(bad):
    with pytest.raises(ValueError):
        Population(*bad)


def test_yearly_saving():
    assert yearly_minutes_saved(DEFAULT) == 22


@pytest.mark.parametrize("warm", [False, True])
@pytest.mark.parametrize("pop", POPULATIONS)
def test_only_the_clock_and_the_training_prose_move(pop, warm):
    base, trace = simulate(), simulate(pop, warm)
    saved = training_seconds() - training_seconds(pop, warm)
    i = next(n for n, s in enumerate(trace) if s.label == TRAIN)
    assert trace[i].elapsed_seconds - trace[i - 1].elapsed_seconds == training_seconds(pop, warm)
    for n, (a, b) in enumerate(zip(base, trace, strict=True)):
        assert b.elapsed_seconds == a.elapsed_seconds - (saved if n >= i else 0)
        free = {"elapsed_seconds", "cycle_cost", "description"}
        assert a.model_dump(exclude=free) == b.model_dump(exclude=free)
        if n not in (i, len(base) - 1):
            assert a.description == b.description
    if saved:
        assert "two minutes" not in trace[i].description
        assert "five minutes" not in trace[-1].description


def test_route():
    plain = client.get("/api/poweron").json()
    assert client.get("/api/poweron?dimms=32&ranks=2&warm=0").json() == plain
    got = client.get("/api/poweron?dimms=16&ranks=1").json()["trace"]
    assert got[6]["elapsedSeconds"] == 92 + 45
    assert got[-1]["elapsedSeconds"] == 300 - 75
    for level in (1, 5):
        prose = client.get(f"/api/poweron?dimms=16&ranks=1&level={level}").json()["trace"][6]
        assert prose["description"] != got[6]["description"]


@pytest.mark.parametrize(
    "q", ["dimms=24", "ranks=4", "warm=2", "dimms=x", "scenario=hpm-replaced&warm=1"]
)
def test_unknown_values_are_a_404(q):
    assert client.get(f"/api/poweron?{q}").status_code == 404


def test_table_route_is_the_function_and_says_estimate():
    body = client.get("/api/training").json()
    assert body["basis"] == "estimate"
    assert "estimate" in body["note"].lower()
    for row in body["cases"]:
        pop = population_for(row["dimms"], row["ranksPerDimm"])
        assert row["fullSeconds"] == training_seconds(pop)
        assert row["savedSeconds"] == training_seconds(pop, warm=True)
