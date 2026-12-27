"""The board-leak scenario (TI-079): one board out, 35 domains carry on."""

from __future__ import annotations

from fastapi.testclient import TestClient
from twinkit.testing import (
    TraceProfile,
    assert_deterministic,
    assert_engine_is_pure,
    assert_trace_invariants,
)
from twinkit.viz import assert_viz

from app import scenarios
from app.anatomy import ANATOMY, board_regions
from app.engine import simulate
from app.leveling import LEVELS, leveled
from app.main import app as api
from app.scenarios import BOARD_LEAK, FAULT_BOARD, board_leak, board_leak_response

OUTAGE = ("boardoff", "service", "reverify")
client = TestClient(api)


def _by_phase():
    return {s.phase: s for s in board_leak()}


def test_trace_invariants():
    phases = [s.phase for s in simulate()] + ["leak", *OUTAGE, "rejoin"]
    assert_trace_invariants(board_leak(), TraceProfile(phases=phases, anatomy=ANATOMY))
    assert_deterministic(board_leak)
    assert_engine_is_pure(scenarios)


def test_the_bring_up_is_the_default_trace():
    head = board_leak()[: len(simulate())]
    for ours, nominal in zip(head, simulate()):
        assert ours.model_dump(exclude={"gpus_available"}) == nominal.model_dump()


def test_the_outage_takes_exactly_one_board_of_load():
    for phase in OUTAGE:
        s = _by_phase()[phase]
        assert s.it_watts == 35 * 8_330 == 291_550, phase
        assert s.liquid_watts == s.it_watts and s.air_watts == 0 and s.fans_installed == 0
    assert _by_phase()["leak"].it_watts == _by_phase()["rejoin"].it_watts == 299_880


def test_one_domain_of_four_is_lost_and_no_other_changes():
    for phase in OUTAGE:
        s = _by_phase()[phase]
        assert (s.domains_fused, s.gpus_available, s.gpus_in_domain) == (35, 140, 4), phase
    for phase in ("steady", "leak", "rejoin"):
        s = _by_phase()[phase]
        assert (s.domains_fused, s.gpus_available, s.gpus_in_domain) == (36, 144, 4), phase


def test_flow_never_stops_on_a_loaded_step():
    assert all(s.flow_lpm > 0 for s in board_leak() if s.it_watts > 0)


def test_the_failed_board_draws_nothing_until_its_branch_is_checked():
    electronics = {r for r in board_regions(FAULT_BOARD)
                   if not r.startswith(("sensor-", "branch-"))}
    for phase in OUTAGE:
        s = _by_phase()[phase]
        assert not electronics & set(s.active_regions), phase
        assert electronics <= set(s.failed_regions), phase
    reverify = _by_phase()["reverify"]
    assert {f"sensor-{FAULT_BOARD}", f"branch-{FAULT_BOARD}"} <= set(reverify.active_regions)
    assert _by_phase()["rejoin"].failed_regions == []
    # Only the one board is ever marked failed.
    for s in board_leak():
        assert set(s.failed_regions) <= set(board_regions(FAULT_BOARD))


def test_the_unsourced_step_says_so_and_the_last_step_states_the_trade():
    service = _by_phase()["service"]
    assert "twin's reading" in service.label
    for level in LEVELS:
        trace = {s.phase: s for s in leveled(board_leak_response(), level).trace}
        assert "NVL72" in trace["service"].description or "72-chip" in trace["service"].description
        assert "NVL72" in trace["rejoin"].description or "72-chip" in trace["rejoin"].description \
            or "larger rack" in trace["rejoin"].description


def test_the_route_serves_both_and_refuses_the_rest():
    default = client.get("/api/poweron").json()
    assert client.get("/api/poweron?scenario=nominal").json() == default
    assert "comparison" not in default and "sources" not in default
    assert "gpusAvailable" not in default["trace"][-1]
    assert "failedRegions" not in default["trace"][-1]
    leak = client.get(f"/api/poweron?scenario={BOARD_LEAK}").json()
    assert leak["comparison"]["directory"] == "DellPowerEdgeXE9712"
    assert "72 to 0" in leak["comparison"]["text"]
    assert_viz(leak)
    assert [s["id"] for s in client.get("/api/scenarios").json()] == ["nominal", BOARD_LEAK]
    assert client.get("/api/poweron?scenario=nope").status_code == 404
