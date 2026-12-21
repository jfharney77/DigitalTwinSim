"""TI-066 and DCI-359: the slot sets the rate.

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

ADAPTERS = ("gen4", "gen5", "gen6", "gen5-aux")
GPUS = ("gen4", "gen5", "gen6")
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
    assert [r.transfer_ms for r in rows] == [
        2031, 2031, 2031,      # Gen4 adapter
        2031, 1016, 1016,      # Gen5 adapter
        2031, 1016, 640,       # Gen6 adapter
        2031, 1016, 1016,      # Gen5 plus auxiliary: one flow, one link
    ]


def test_routes():
    client = TestClient(app)
    assert client.get("/api/path").json() == client.post("/api/path", json={}).json()
    query = "adapterA=gen6&gpuA=gen6&adapterB=gen6&gpuB=gen6"
    assert client.get(f"/api/path?{query}").json()["transferMs"] == 640
    assert client.get("/api/path?gpuA=gen4").json()["transferMs"] == 2031
    assert client.get("/api/path?gpuA=gen3").status_code == 422
    assert client.get("/api/path?adapterB=gen4-aux").status_code == 422
    assert client.get("/api/path?payloadBytes=100").status_code == 422
    assert client.post("/api/path", json={"payloadBytes": 100}).status_code == 422


def test_the_trace_is_untouched_and_the_module_is_pure():
    assert simulate()[6].elapsed_ms - simulate()[4].elapsed_ms == 640
    assert_engine_is_pure(pcie)


# --- DCI-359 -------------------------------------------------------------

def test_raw_rates_from_first_principles():
    """GT/s x 16 lanes, then the line code: nothing from the module."""
    assert round(16 * 16 * 128 / 130) == 252 == round(pcie.pcie_gbps(4))
    assert round(32 * 16 * 128 / 130) == 504 == round(pcie.pcie_gbps(5))
    assert 2 * round(32 * 16 * 128 / 130) == 1008
    assert 64 * 16 == 1024                       # Gen6 before the FLIT overhead
    assert 1024 * 236 / 256 == 944 == pcie.pcie_gbps(6)


def test_data_rates_with_256_byte_payloads_to_the_nearest_ten():
    """The estimate: payload / (payload + header) on top of the encoding."""
    by_hand = {
        4: 16 * 16 * (128 / 130) * 256 / (256 + 24),
        5: 32 * 16 * (128 / 130) * 256 / (256 + 24),
        6: 64 * 16 * (236 / 256) * 256 / (256 + 16),
    }
    for gen, want in {4: 230, 5: 460, 6: 890}.items():
        assert abs(pcie.link_gbps(gen, 256) - by_hand[gen]) < 1e-9
        assert round(pcie.link_gbps(gen, 256) / 10) * 10 == want
    assert round(2 * pcie.link_gbps(5, 256) / 10) * 10 == 920   # both Socket Direct links


def test_gen5_with_headers_is_1111_ms_and_58_percent():
    plan = pcie.path_plan(PathInputs(
        adapter_a="gen5", gpu_a="gen5", adapter_b="gen5", gpu_b="gen5", payload_bytes=256,
    ))
    assert plan.transfer_ms == 1111 == round(64 * 8000 / (32 * 16 * (128 / 130) * 256 / 280))
    assert plan.line_rate_used_percent == 58
    assert all(h.limiting for h in plan.hops if h.id != "port")
    assert pcie.path_plan().line_rate_used_percent == 63       # headers left out


def test_gen4_anywhere_is_the_slowest_hop():
    plan = pcie.path_plan(PathInputs(adapter_a="gen4", gpu_a="gen6", adapter_b="gen6", gpu_b="gen6"))
    assert [h.id for h in plan.hops if h.limiting] == ["adapter-a"]
    assert (plan.path_gbps, plan.transfer_ms, plan.line_rate_used_percent) == (252.1, 2031, 32)
    with_headers = pcie.path_plan(PathInputs(
        adapter_a="gen4", gpu_a="gen6", adapter_b="gen6", gpu_b="gen6", payload_bytes=256,
    ))
    assert (with_headers.transfer_ms, with_headers.line_rate_used_percent) == (2222, 29)


@pytest.mark.parametrize("inputs", ALL)
def test_line_rate_used_is_the_path_over_the_port(inputs):
    plan = pcie.path_plan(inputs)
    assert plan.line_rate_used_percent == round(100 * plan.path_gbps / plan.port_gbps)
    assert (plan.line_rate_used_percent == 100) == (plan.transfer_ms == 640)
    assert plan.transfer_ms == round(plan.tensor_gb * 8000 / min(
        [800.0] + [pcie.link_gbps(pcie.GPU_GEN[g], inputs.payload_bytes) for g in (inputs.gpu_a, inputs.gpu_b)]
        + [max(pcie.link_gbps(g, inputs.payload_bytes) for g in pcie.ADAPTER_LINKS[a])
           for a in (inputs.adapter_a, inputs.adapter_b)]
    ))


def test_every_hop_carries_what_the_drawing_needs():
    plan = pcie.path_plan(PathInputs(adapter_a="gen5-aux"))
    assert [h.role for h in plan.hops] == [
        "GPU link", "Adapter link", "Port and cable", "Adapter link", "GPU link",
    ]
    assert [h.link for h in plan.hops] == [
        "Gen5 x16", "Gen5 x16 + aux", "800 Gb/s", "Gen6 x16", "Gen5 x16",
    ]


def test_every_overhead_constant_covers_every_generation():
    assert set(pcie.GT_PER_S) == set(pcie.ENCODING) == set(pcie.HEADER_BYTES) == {4, 5, 6}


def test_the_frontend_fixture_is_the_served_answer():
    import json
    from pathlib import Path

    fixture = json.loads(
        (Path(__file__).resolve().parents[2] / "frontend" / "test" / "fixtures" / "path.json").read_text()
    )
    client = TestClient(app)
    gen6 = "adapterA=gen6&gpuA=gen6&adapterB=gen6&gpuB=gen6"
    for name, query in (("default", ""), ("allGen6", gen6), ("gen4", gen6.replace("adapterA=gen6", "adapterA=gen4"))):
        served = client.get(f"/api/path?{query}").json()
        assert fixture[name] == {k: served[k] for k in fixture[name]}, name
