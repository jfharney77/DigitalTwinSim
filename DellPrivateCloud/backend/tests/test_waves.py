"""The wave planner (TI-071): where the new hypervisor's hosts come from."""

from __future__ import annotations

import ast
import itertools
from pathlib import Path

from fastapi.testclient import TestClient

from app.engine import simulate
from app.main import app
from app.waves import (
    HOSTS, MIN_NEW_CLUSTER, WaveInputs, free_hosts, plan_waves, target_hosts,
)

GRID = [
    WaveInputs(utilisation=u / 100, ceiling=c / 100, share_moving=s / 100)
    for u, c, s in itertools.product(
        range(0, 96, 5), range(50, 96, 5), (0, 2, 10, 40, 75, 100)
    )
]


def test_the_estate_is_the_traces():
    switch = next(s for s in simulate() if s.phase == "switch")
    assert (HOSTS, plan_waves(WaveInputs()).pool_tb) == (
        switch.compute_units, switch.storage_tb)


def test_the_worked_case():
    p = plan_waves(WaveInputs())
    assert (p.free_hosts, p.target_hosts, p.hosts_to_buy) == (6, 20, 0)
    # Not four waves of six: the old cluster shrinks and can spare fewer.
    assert [w.reinstalled for w in p.waves] == [6, 5, 4, 4, 1]
    assert p.total_days == 25
    assert p.extra_copy_tb == 80


def test_six_a_wave_would_break_the_ceiling():
    assert 48 * 0.70 * (1 - 6 / 48) / (42 - 6) > 0.80


def test_a_full_estate_cannot_start():
    p = plan_waves(WaveInputs(utilisation=0.80))
    assert p.free_hosts == 0 and not p.can_start
    assert p.hosts_to_buy == MIN_NEW_CLUSTER
    assert p.verdict.startswith("Cannot start")
    assert "Buying 3 servers" in p.verdict


def test_too_few_free_hosts_for_a_cluster_cannot_start():
    p = plan_waves(WaveInputs(utilisation=0.76))
    assert p.free_hosts == 2 and not p.can_start and p.hosts_to_buy > 0
    assert "only 2 hosts" in p.verdict


def test_exact_arithmetic_at_the_boundary():
    assert free_hosts(48, 0.70, 0.80) == 6
    assert free_hosts(48, 0.60, 0.80) == 12
    assert free_hosts(48, 0.90, 0.80) == 0
    assert target_hosts(48, 0.40) == 20
    assert target_hosts(48, 0.02) == MIN_NEW_CLUSTER


def test_hosts_always_sum_and_drains_respect_the_ceiling():
    for inputs in GRID:
        p = plan_waves(inputs)
        bought = 0
        for w in p.waves:
            bought += w.bought
            assert bought == p.hosts_to_buy
            assert w.old_hosts + w.new_hosts == HOSTS + bought
            assert min(w.old_hosts, w.reinstalled, w.bought) >= 0
            if w.drain_utilisation is not None:
                assert w.drain_utilisation <= inputs.ceiling + 1e-9
        assert (p.waves[-1].new_hosts if p.waves else 0) == p.target_hosts
        if p.waves:
            assert p.waves[0].new_hosts >= MIN_NEW_CLUSTER
        if p.free_hosts == 0 and p.target_hosts:
            assert not p.can_start and p.hosts_to_buy > 0
            assert p.verdict.startswith("Cannot start")


def test_buying_one_fewer_would_not_do():
    from app.waves import _exact, _schedule

    for i in GRID:
        p = plan_waves(i)
        if p.hosts_to_buy:
            assert _schedule(HOSTS, _exact(i.utilisation), _exact(i.ceiling),
                             p.target_hosts, p.hosts_to_buy - 1) is None


def test_waves_never_rise_as_utilisation_falls_when_nothing_is_bought():
    # Buying changes the question: more servers can mean fewer waves.
    for ceiling, share in itertools.product((0.6, 0.8, 0.95), (0.1, 0.4, 0.75)):
        previous = None
        for u in range(95, -1, -1):
            p = plan_waves(WaveInputs(utilisation=u / 100, ceiling=ceiling,
                                      share_moving=share))
            if not p.can_start:
                continue
            if previous is not None:
                assert len(p.waves) <= previous
            previous = len(p.waves)


def test_the_routes_answer_level_the_prose_and_bound_inputs():
    client = TestClient(app)
    assert client.get("/api/waves").json()["freeHosts"] == 6
    one = client.get("/api/waves?level=1").json()["explanation"]
    five = client.get("/api/waves?level=5").json()["explanation"]
    assert len(one) > len(five)
    full = client.post("/api/waves?level=5", json={"utilisation": 0.8}).json()
    assert full["hostsToBuy"] == 3 and full["explanation"] == five
    assert client.post("/api/waves", json={"ceiling": 1.5}).status_code == 422


def test_the_planner_is_pure():
    tree = ast.parse((Path(__file__).parents[1] / "app" / "waves.py").read_text())
    names = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    names |= {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert names <= {"__future__", "fractions", "math", "pydantic",
                     "twinkit.models", "engine", "leveling"}
