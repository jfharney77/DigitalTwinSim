"""The all-reduce across the chassis wall (DCI-230): the table, the limit,
and the copy that states the two bandwidths."""

from __future__ import annotations

import ast
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app import collective, engine
from app.main import app as api
from twinkit.testing import assert_engine_is_pure

GB = 1_000_000_000
APP = pathlib.Path(__file__).resolve().parents[1] / "app"


def _total(phases: tuple[float, float, float]) -> float:
    return sum(phases) * 1000


def test_the_module_is_pure():
    assert_engine_is_pure(collective)


def test_the_bandwidths_are_the_twins():
    assert engine.NVLINK_GBPS_BIDIR == 900 and engine.NIC_GBITS == 400
    assert collective.nvlink_bytes_per_s() == 450e9
    assert collective.nic_bytes_per_s() == 50e9


def test_inside_one_server():
    ring = collective.ring_allreduce_s(GB, 8, collective.nvlink_bytes_per_s())
    assert ring * 1000 == pytest.approx(3.89, abs=0.005)


@pytest.mark.parametrize("servers,hier,flat", [(2, 6.39, 37.50), (16, 8.58, 39.69), (128, 8.85, 39.96)])
def test_the_table(servers, hier, flat):
    assert _total(collective.hierarchical_s(GB, servers)) == pytest.approx(hier, abs=0.01)
    assert collective.flat_ring_s(GB, servers) * 1000 == pytest.approx(flat, abs=0.01)


def test_one_shared_nic_at_16_servers():
    phases = collective.hierarchical_s(GB, 16, nics_per_server=1)
    assert _total(phases) == pytest.approx(41.39, abs=0.01)
    assert phases[1] * 1000 == pytest.approx(37.5, abs=0.01)
    assert phases[1] > 9.5 * collective.ring_allreduce_s(GB, 8, 450e9)
    ratio = _total(phases) / _total(collective.hierarchical_s(GB, 16))
    assert ratio == pytest.approx(4.8, abs=0.05)


def test_the_cross_wall_phase_tends_to_five_milliseconds_and_never_passes_it():
    crosses = [collective.hierarchical_s(GB, n)[1] for n in (2, 4, 16, 128, 1024, 10**6)]
    assert crosses == sorted(crosses)
    assert all(c <= 0.005 for c in crosses)
    assert crosses[-1] == pytest.approx(2 * (GB / 8) / 50e9, rel=1e-5)
    assert crosses[2] * 1000 == pytest.approx(4.69, abs=0.005)


def test_one_server_has_no_wall_and_latency_only_adds():
    assert collective.hierarchical_s(GB, 1)[1] == 0
    assert collective.ring_allreduce_s(GB, 8, 450e9, 1e-6) > collective.ring_allreduce_s(GB, 8, 450e9)


def test_a_b200_board_changes_only_the_inside():
    h, b = (collective.compare(GB, 16, board=x)["layouts"][1] for x in ("h100", "b200"))
    assert b["crossWallMs"] == h["crossWallMs"]
    assert b["reduceScatterMs"] == pytest.approx(h["reduceScatterMs"] / 2, abs=0.01)


def test_the_route():
    client = TestClient(api)
    body = client.get("/api/allreduce").json()
    assert body["estimate"] == "bandwidth-only estimate, lower bound"
    by_id = {row["id"]: row for row in body["layouts"]}
    assert by_id["inside"]["totalMs"] == 3.89
    assert by_id["hierarchical"]["totalMs"] == 8.58
    assert by_id["shared-nic"]["totalMs"] == 41.39
    assert by_id["hierarchical"]["timesInside"] == 2.2
    assert by_id["shared-nic"]["timesInside"] == 10.6
    assert client.get("/api/allreduce?nicsPerServer=9").status_code == 422
    assert client.get("/api/allreduce?board=a100").status_code == 422


def test_no_copy_types_the_two_bandwidths_by_hand():
    """Every sentence that states them formats the engine's constants, so the
    copy and the arithmetic cannot drift apart. An f-string is split into
    pieces by the parser, so only hand-typed figures survive as one literal."""
    typed = re.compile(r"\b900\b(?=[ -](GB/s|gigabytes)|/| in)|\b400(?=[ -](GbE|Gb/s|gigabit))")
    for name in ("engine", "anatomy", "catalog", "usecases", "tour"):
        tree = ast.parse((APP / f"{name}.py").read_text())
        docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                      if isinstance(n, (ast.Module, ast.FunctionDef)) and n.body
                      and isinstance(n.body[0], ast.Expr)}
        # A citation's label quotes its source, not this twin's constants.
        docstrings |= {id(k.value) for n in ast.walk(tree) if isinstance(n, ast.Call)
                       and getattr(n.func, "id", "") == "SourceLink"
                       for k in n.keywords if k.arg == "label"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                    and id(node) not in docstrings:
                assert not typed.search(node.value), f"{name}.py:{node.lineno}: {node.value[:80]}"
