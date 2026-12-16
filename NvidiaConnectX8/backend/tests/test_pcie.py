"""TI-066: the slot sets the rate.

The path is the slowest of the port and the four PCIe hops. Every figure is a
ceiling; the header sizes are estimates.
"""

from __future__ import annotations

from itertools import product

import pytest
from fastapi.testclient import TestClient

from app import pcie
from app.engine import ARITHMETIC, simulate
from app.main import app
from app.models import PathInputs
from twinkit.testing import assert_engine_is_pure

ADAPTERS = ("gen5", "gen6", "gen5-aux")
GPUS = ("gen5", "gen6")
ALL = [
    PathInputs(adapter_a=a, gpu_a=g, adapter_b=b, gpu_b=h, payload_bytes=p)
    for a, g, b, h, p in product(ADAPTERS, GPUS, ADAPTERS, GPUS, (0, 256))
]


def test_link_ceilings():
    assert abs(pcie.pcie_gbps(5, 16) - 504) < 1
    assert 32 * 16 * 128 / 130 == pcie.pcie_gbps(5)
    assert pcie.pcie_gbps(6) == 944          # 1,024 raw, less the FLIT overhead
    assert pcie.pcie_gbps(5, 8) == pcie.pcie_gbps(5) / 2


@pytest.mark.parametrize("inputs", ALL)
def test_path_is_the_minimum_over_all_hops(inputs):
    plan = pcie.path_plan(inputs)
    assert len(plan.hops) == 5
    assert plan.path_gbps == min(h.gbps for h in plan.hops)
    assert [h.limiting for h in plan.hops] == [h.gbps == plan.path_gbps for h in plan.hops]
    assert plan.path_gbps <= plan.port_gbps


@pytest.mark.parametrize("inputs", ALL)
def test_any_gen5_link_on_the_flow_costs_at_least_a_second(inputs):
    chosen = (inputs.adapter_a, inputs.gpu_a, inputs.adapter_b, inputs.gpu_b)
    if any(c.startswith("gen5") for c in chosen):
        assert pcie.path_plan(inputs).transfer_ms >= 1000


def test_gen6_at_both_ends_reproduces_the_trace():
    for payload in (0, 128, 256, 512):
        plan = pcie.path_plan(PathInputs(
            adapter_a="gen6", gpu_a="gen6", adapter_b="gen6", gpu_b="gen6",
            payload_bytes=payload,
        ))
        assert plan.path_gbps == 800
        assert plan.transfer_ms == 640 == ARITHMETIC.transfer_ms


def test_a_gen5_gpu_behind_a_gen6_adapter_is_still_about_500():
    plan = pcie.path_plan()   # the panel's default
    assert plan.path_gbps == 504.1
    assert plan.transfer_ms == 1016
    assert {h.id for h in plan.hops if h.limiting} == {"gpu-a", "gpu-b"}


def test_two_gen5_links_clear_the_port_only_for_traffic_that_uses_both():
    inputs = PathInputs(adapter_a="gen5-aux", adapter_b="gen5-aux", gpu_a="gen6", gpu_b="gen6")
    plan = pcie.path_plan(inputs)
    assert pcie.adapter_gbps("gen5-aux")[1] > 1000
    assert plan.both_links_gbps == 800
    assert plan.path_gbps == 504.1          # one flow, one link
    assert "only for traffic that can use both" in plan.aux_note
    assert "One GPU on one link cannot" in plan.aux_note
    assert pcie.path_plan().both_links_gbps is None


def test_payload_headers_are_off_by_default_and_only_lower_the_rate():
    assert PathInputs().payload_bytes == 0
    assert round(pcie.link_gbps(5, 256)) == 461
    rates = [pcie.link_gbps(5, p) for p in (128, 256, 512, 0)]
    assert rates == sorted(rates)


def test_table_covers_every_pair():
    rows = pcie.table()
    assert [(r.adapter, r.gpu) for r in rows] == list(product(ADAPTERS, GPUS))
    assert [r.transfer_ms for r in rows] == [1016, 1016, 1016, 640, 1016, 1016]


def test_routes():
    client = TestClient(app)
    assert client.get("/api/path").json() == client.post("/api/path", json={}).json()
    query = "adapterA=gen6&gpuA=gen6&adapterB=gen6&gpuB=gen6"
    assert client.get(f"/api/path?{query}").json()["transferMs"] == 640
    assert client.get("/api/path?gpuA=gen4").status_code == 422
    assert client.get("/api/path?payloadBytes=100").status_code == 422
    assert client.post("/api/path", json={"payloadBytes": 100}).status_code == 422


def test_the_trace_is_untouched_and_the_module_is_pure():
    assert simulate()[6].elapsed_ms - simulate()[4].elapsed_ms == 640
    assert_engine_is_pure(pcie)
