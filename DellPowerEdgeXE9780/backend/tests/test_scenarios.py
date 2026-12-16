"""TI-124: the ``port-down`` scenario of ``/api/poweron``."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.anatomy import ANATOMY
from app.engine import (
    GPUS,
    cross_time_factor,
    detour_path,
    port_loads,
    simulate,
)
from app.main import app
from app.scenarios import PORT_DOWN
from twinkit.testing import TraceProfile, assert_deterministic, assert_trace_invariants

PHASES = ["ready", "link-lost", "aborted", "rerouted", "resplit", "repaired"]
client = TestClient(app)


def _by_phase():
    return {s.phase: s for s in simulate(PORT_DOWN)}


def test_the_scenario_keeps_the_trace_invariants():
    assert_trace_invariants(
        simulate(PORT_DOWN), TraceProfile(phases=PHASES, anatomy=ANATOMY)
    )
    assert_deterministic(lambda: simulate(PORT_DOWN))


def test_a_fixed_split_doubles_and_an_even_split_gives_eight_sevenths():
    assert cross_time_factor(7, "fixed") == 2.0
    assert cross_time_factor(7, "even") == pytest.approx(8 / 7)
    steps = _by_phase()
    assert steps["rerouted"].cross_time_factor == 2.0
    assert steps["rerouted"].shares_on_busiest_port == 2.0
    assert round(steps["resplit"].cross_time_factor, 2) == 1.14
    for phase in ("ready", "repaired"):
        assert steps[phase].cross_time_factor == 1.0
    for phase in ("link-lost", "aborted"):
        assert steps[phase].cross_time_factor is None


def test_fixed_stays_at_two_for_up_to_four_dead_ports():
    assert [cross_time_factor(n, "fixed") for n in (8, 7, 6, 5, 4, 3)] == [1, 2, 2, 2, 2, 3]
    for split in ("fixed", "even"):
        for n in range(1, 9):
            # No share is lost: the loads always add to eight.
            assert sum(port_loads(GPUS[n:], split).values()) == pytest.approx(8)
    with pytest.raises(ValueError):
        cross_time_factor(0, "fixed")
    with pytest.raises(ValueError):
        cross_time_factor(7, "magic")


def test_gpu_5_detours_over_nvlink_to_gpu_6():
    path = ["gpu-g5", "nvswitch", "gpu-g6", "supernic-g6", "port-g6"]
    assert detour_path(ANATOMY, "gpu-g5", "gpu-g6") == path
    steps = _by_phase()
    assert steps["rerouted"].detour_paths == [path]
    assert len(steps["resplit"].detour_paths) == 7
    for phase in ("ready", "link-lost", "aborted", "repaired"):
        assert steps[phase].detour_paths == []


def test_ports_slots_and_domain():
    for s in simulate(PORT_DOWN):
        down = s.phase not in ("ready", "repaired")
        assert s.gpu_fabric_ports_up == (7 if down else 8), s.phase
        assert s.pcie_slots_used_for_gpu_networking == 0, s.phase
        assert s.gpus_in_domain == 8, s.phase
        assert s.dead_regions == (["supernic-g5", "port-g5"] if down else [])
        assert not set(s.dead_regions) & set(s.active_regions)


def test_the_route_serves_it_and_leaves_the_default_alone():
    body = client.get("/api/poweron", params={"scenario": PORT_DOWN}).json()
    assert [s["phase"] for s in body["trace"]] == PHASES
    assert [r["id"] for r in body["repairs"]] == ["cable-or-optic", "supernic"]
    assert body["trace"][3]["crossTimeFactor"] == 2.0
    default = client.get("/api/poweron").json()
    assert "crossTimeFactor" not in default["trace"][-1]
    assert "repairs" not in default
    assert [s["id"] for s in client.get("/api/scenarios").json()] == [PORT_DOWN]
    assert client.get("/api/poweron", params={"scenario": "nope"}).status_code == 404


def test_the_scenario_is_levelled():
    one = client.get("/api/poweron", params={"scenario": PORT_DOWN, "level": 1}).json()
    five = client.get("/api/poweron", params={"scenario": PORT_DOWN, "level": 5}).json()
    for a, b in zip(one["trace"], five["trace"]):
        assert len(a["description"]) > len(b["description"])
        assert a["crossTimeFactor"] == b["crossTimeFactor"]
