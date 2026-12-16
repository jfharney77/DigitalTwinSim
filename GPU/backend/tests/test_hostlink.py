"""TI-001: operands that start on the host, and the link's second roof."""

import pytest
from fastapi.testclient import TestClient

from app.engine import analyze, host_transfer, simulate
from app.main import app
from app.models import DTYPE_BITS, Workload
from app.profiles import GENERIC_128, H100_SXM, HOST_LINKS, RTX_4060_LAPTOP

client = TestClient(app)


def _host(n=4, **kw):
    return Workload(N=n, operands="host", **kw)


def _post(profile, **workload):
    return client.post(
        "/api/simulate",
        json={
            "profile": profile.model_dump(by_alias=True),
            "workload": {"N": 4, **workload},
        },
    )


@pytest.mark.parametrize("dtype", ["fp32", "bf16", "int8", "fp4"])
@pytest.mark.parametrize("m,k,n", [(4, 4, 4), (6, 3, 5), (64, 64, 64)])
def test_bytes_each_way(dtype, m, k, n):
    w = _host(n, M=m, K=k, dtype=dtype)
    t = host_transfer(H100_SXM, w)
    bits = DTYPE_BITS[dtype]
    ceil = lambda cells: -(-cells * bits // 8)
    assert t.up_bytes == ceil(m * k) + ceil(k * n)
    assert t.down_bytes == ceil(m * n)


def test_worked_example_h100_n64():
    s = analyze(H100_SXM, _host(64))
    assert s.compute_cycles_total == 16_384
    assert s.host.up_bytes + s.host.down_bytes == 49_152
    assert s.host.bytes_per_cycle == pytest.approx(0.3009, abs=1e-4)
    assert s.host.link_cycles == pytest.approx(163_350, abs=50)
    assert 9 <= s.host.link_cycles / s.compute_cycles_total <= 11
    assert s.host.regime == "link"


def test_crossover_in_both_units():
    t = host_transfer(H100_SXM, _host())
    assert t.crossover_n == pytest.approx(638, abs=1)
    assert t.crossover_n_real == pytest.approx(6381, abs=1)
    # the closed form is where the two sides are equal
    n = t.crossover_n
    assert 3 * 4 * n * n / t.bytes_per_cycle == pytest.approx(n**3 / 16)
    assert host_transfer(H100_SXM, _host(dtype="bf16")).crossover_n_real is None
    assert host_transfer(RTX_4060_LAPTOP, _host()).crossover_n_real is None


def test_crossover_scales_inversely_with_the_ratio(monkeypatch):
    base = host_transfer(H100_SXM, _host()).crossover_n
    link = HOST_LINKS["H100-SXM"]
    monkeypatch.setitem(
        HOST_LINKS, "H100-SXM",
        link.model_copy(update={"ratio_to_memory": 2 * link.ratio_to_memory}),
    )
    assert host_transfer(H100_SXM, _host()).crossover_n == pytest.approx(base / 2)


def test_tensor_mode_raises_the_crossover():
    cuda = host_transfer(H100_SXM, _host(dtype="bf16"))
    tensor = host_transfer(H100_SXM, _host(dtype="bf16", execution="tensor"))
    assert tensor.crossover_n == pytest.approx(4 * cuda.crossover_n)


def test_reuse_leaves_a_up_and_c_down():
    once = host_transfer(H100_SXM, _host(64))
    many = host_transfer(H100_SXM, _host(64, reuseCount=1000))
    a_and_c = 2 * 64 * 64 * 4
    assert many.link_cycles_per_multiply == pytest.approx(
        a_and_c / many.bytes_per_cycle, rel=0.01
    )
    assert many.link_cycles_per_multiply < once.link_cycles_per_multiply
    assert many.link_cycles == once.link_cycles  # the first multiply carries B


@pytest.mark.parametrize("double_buffer", [False, True])
def test_the_trace_gains_two_link_steps(double_buffer):
    kw = dict(tileSize=2, doubleBuffer=double_buffer)
    plain = simulate(H100_SXM, Workload(N=4, **kw))
    host = simulate(H100_SXM, _host(**kw))
    assert [s.phase for s in host] == (
        ["idle", "upload", *[s.phase for s in plain[1:-1]], "download", "done"]
    )
    assert [s.cycle for s in host] == list(range(len(host)))
    t = host_transfer(H100_SXM, _host(**kw))
    for step, cost, mac in (
        (host[1], t.upload_cycles, 0),
        (host[-2], t.download_cycles, host[-1].mac_total),
    ):
        assert step.cycle_cost == cost
        assert step.mac_done == mac
        assert step.stalled and not step.mem_active and step.active_cores == 0
    drop = {"cycle"}
    assert [s.model_dump(exclude=drop) for s in host[2:-2]] == [
        s.model_dump(exclude=drop) for s in plain[1:-1]
    ]


def test_resident_answers_carry_nothing_new():
    body = _post(H100_SXM).json()
    assert "host" not in body["summary"]
    assert "operands" not in body["workload"] and "reuseCount" not in body["workload"]
    assert _post(H100_SXM, operands="resident", reuseCount=1).json() == body


def test_api_host_answer_and_refusals():
    body = _post(H100_SXM, operands="host", reuseCount=4).json()
    assert body["summary"]["host"]["reuseCount"] == 4
    assert body["trace"][1]["phase"] == "upload"
    refused = _post(GENERIC_128, operands="host")
    assert refused.status_code == 422
    assert "no host link" in refused.json()["detail"]
    for bad in ({"kind": "mlp_step"}, {"gpus": 2}, {"thermal": True},
                {"reuseCount": 0}, {"reuseCount": 1001}):
        assert _post(H100_SXM, **{"operands": "host", **bad}).status_code == 422
    assert [r["profile"] for r in client.get("/api/host-links").json()] == [
        "H100-SXM", "RTX-4060-Laptop",
    ]
