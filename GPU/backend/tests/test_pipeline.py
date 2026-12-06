"""DCI-040: pipeline-parallel training step on two dies."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.matrices import make_mlp_data
from app.mlp import ETA, matmul, mse, relu, relu_mask, sgd, simulate_mlp, sub, transpose
from app.models import Workload
from app.pipeline import makespan, partition, schedule, simulate_pipeline, stash_microbatches
from app.profiles import B300_ULTRA, H100_SXM, RTX_4060_LAPTOP

client = TestClient(app)


def reference_step(n, seed, steps):
    """spec_06's single-die SGD steps, written out (simulate_mlp's math)."""
    x, y, w1, w2 = make_mlp_data(n, seed)
    losses = []
    for _ in range(steps):
        z1 = matmul(x, w1)
        a1 = relu(z1)
        z2 = matmul(a1, w2)
        losses.append(mse(z2, y))
        d2 = sub(z2, y)
        dw2 = matmul(transpose(a1), d2)
        d1 = relu_mask(z1, matmul(d2, transpose(w2)))
        dw1 = matmul(transpose(x), d1)
        w1, w2 = sgd(w1, dw1, ETA), sgd(w2, dw2, ETA)
    return w1, w2, losses


def pw(**kw):
    return Workload(kind="mlp_step", gpus=2, **kw)


# --- the schedule -----------------------------------------------------------


def test_partition_and_schedules():
    assert partition(8, 4) == [(0, 2), (2, 4), (4, 6), (6, 8)]
    assert schedule(3, "gpipe")[0] == [("F0", 0), ("F0", 1), ("F0", 2),
                                       ("B0", 0), ("B0", 1), ("B0", 2)]
    assert schedule(3, "1f1b")[0] == [("F0", 0), ("F0", 1), ("B0", 0),
                                      ("F0", 2), ("B0", 1), ("B0", 2)]
    assert schedule(3, "1f1b")[1] == [("S1", 0), ("S1", 1), ("S1", 2)]


@pytest.mark.parametrize("m", [1, 2, 3, 4, 8, 16])
def test_stash(m):
    assert stash_microbatches(m, "gpipe") == m
    assert stash_microbatches(m, "1f1b") == min(m, 2)


@pytest.mark.parametrize("kind", ["gpipe", "1f1b"])
@pytest.mark.parametrize("m", [1, 2, 4, 8, 32])
def test_idealized_speedup_is_5m_over_3m_plus_2(kind, m):
    # F0 = B0 = u, S1 = 3u (two matmuls against three), free transfers.
    u = 10
    span, _ = makespan({"F0": u, "B0": u, "S1": 3 * u}, m, kind, 0)
    assert span == 3 * u * m + 2 * u
    speedup = 5 * u * m / span
    assert speedup == pytest.approx(5 * m / (3 * m + 2))
    assert speedup < 5 / 3


@pytest.mark.parametrize("m", [1, 2, 4, 8])
def test_balanced_stages_bubble_is_one_over_m_plus_1(m):
    u = 6
    span, _ = makespan({"F0": u // 2, "B0": u // 2, "S1": u}, m, "gpipe", 0)
    assert span == u * (m + 1)
    bubble = 1 - m * 2 * u / (2 * span)
    assert bubble == pytest.approx(1 / (m + 1))


def test_one_microbatch_has_no_overlap():
    span, _ = makespan({"F0": 3, "B0": 4, "S1": 9}, 1, "gpipe", 5)
    assert span == 3 + 5 + 9 + 5 + 4


# --- the engine-built step --------------------------------------------------


@pytest.mark.parametrize("kind", ["gpipe", "1f1b"])
@pytest.mark.parametrize("m", [1, 2, 4])
def test_weights_and_loss_match_the_single_die_step(kind, m):
    trace, info, p, (w1, w2) = simulate_pipeline(
        H100_SXM, pw(N=8, pipeline=kind, microbatches=m, tile_size=4))
    r1, r2, losses = reference_step(8, 0, 1)
    for got, want in ((w1, r1), (w2, r2)):
        for gr, wr in zip(got, want):
            for g, w in zip(gr, wr):
                assert g == pytest.approx(w, rel=1e-9, abs=1e-12)
    assert info.loss[0] == pytest.approx(losses[0], rel=1e-12)
    _, single = simulate_mlp(H100_SXM, Workload(kind="mlp_step", N=8, tile_size=4))
    assert info.loss[0] == pytest.approx(single.loss[0], rel=1e-12)


@pytest.mark.parametrize("kind", ["gpipe", "1f1b"])
def test_mac_conservation_and_phases(kind):
    trace, _, p, _w = simulate_pipeline(
        H100_SXM, pw(N=8, pipeline=kind, microbatches=4, steps=2))
    assert trace[0].phase == "idle" and trace[-1].phase == "done"
    macs = [s.mac_done for s in trace]
    assert macs == sorted(macs) and macs[-1] == 2 * 5 * 8**3
    per_die = {0: 0, 1: 0}
    prev = 0
    for s in trace:
        if s.gpu is not None:
            per_die[s.gpu] += s.mac_done - prev
        prev = s.mac_done
    # die 0: Z1 and dW1 (2 of 5 matmuls); die 1: Z2, dW2, G (3 of 5)
    assert per_die == {0: 2 * 2 * 8**3, 1: 2 * 3 * 8**3}
    assert sum(1 for s in trace if s.phase == "exchange") == 2 * 2 * 4
    # the timeline indexes the trace exactly
    for op in p.timeline:
        if op.op in ("F0", "B0", "S1"):
            assert {trace[i].gpu for i in range(op.first_state, op.last_state + 1)} == {op.die}


def test_compute_bound_speedup_follows_the_schedule():
    # Tensor fp16 on B300 with whole-matrix tiles: compute dominates, the
    # per-op costs come from the engine, and the reported speedup is exactly
    # one die's sum over the event schedule's makespan; it stays under 5/3.
    for m in (1, 2, 4, 8):
        w = pw(N=16, pipeline="gpipe", microbatches=m)
        _, _, p, _w = simulate_pipeline(B300_ULTRA, w)
        span, _ = makespan(dict(zip(("F0", "B0", "S1"), p.op_cycles)), m, "gpipe",
                           p.transfer_cycles, update=1)
        assert p.makespan_cycles == span
        assert p.speedup == pytest.approx(p.one_die_cycles / span, rel=0.02)
        assert p.speedup < 5 / 3
    speeds = [simulate_pipeline(B300_ULTRA, pw(N=16, pipeline="1f1b", microbatches=m))[2].speedup
              for m in (1, 2, 4)]
    assert speeds[0] < 1 < speeds[1] < speeds[2]


def test_stash_bytes_by_schedule():
    for m in (1, 2, 4, 8):
        g = simulate_pipeline(H100_SXM, pw(N=16, pipeline="gpipe", microbatches=m))[2]
        f = simulate_pipeline(H100_SXM, pw(N=16, pipeline="1f1b", microbatches=m))[2]
        assert g.stash_bytes >= f.stash_bytes
        assert (g.stash_bytes == f.stash_bytes) == (m <= 2)


def test_more_microbatches_more_bytes_per_mac():
    # Memory-bound: each microbatch reloads the whole weight matrix.
    from app.engine import analyze
    n = 16
    per_mac = []
    for m in (1, 2, 4, 8):
        r = n // m
        a = analyze(RTX_4060_LAPTOP, Workload(N=n, M=r, tile_size=4))
        per_mac.append(a.bytes_moved * m / n**3)
    assert per_mac == sorted(per_mac) and per_mac[0] < per_mac[-1]


# --- validation and the API -------------------------------------------------


def test_validator():
    pw(N=8, pipeline="gpipe", microbatches=4)
    with pytest.raises(ValidationError):
        pw(N=8, microbatches=2)  # gpus=2 mlp_step without a pipeline
    with pytest.raises(ValidationError):
        pw(N=8, pipeline="gpipe", microbatches=3)  # does not divide
    with pytest.raises(ValidationError):
        pw(N=8, pipeline="gpipe", microbatches=8)  # one row per microbatch
    with pytest.raises(ValidationError):
        Workload(kind="mlp_step", N=8, pipeline="gpipe")  # needs two dies
    with pytest.raises(ValidationError):
        Workload(kind="llm_decode", N=8, gpus=2, pipeline="gpipe")


def test_api():
    p = H100_SXM.model_dump(by_alias=True)
    body = client.post("/api/simulate", json={"profile": p, "workload": {
        "kind": "mlp_step", "N": 8, "gpus": 2, "pipeline": "1f1b", "microbatches": 2,
    }}).json()
    pl = body["summary"]["pipeline"]
    assert pl["schedule"] == "1f1b" and pl["microbatches"] == 2
    assert {"stageCycles", "makespanCycles", "oneDieCycles", "speedup",
            "bubbleFraction", "stashBytes", "timeline", "transferCycles"} <= set(pl)
    assert body["mlp"]["opsPerStep"] == 8
    assert any(s.get("gpu") == 1 for s in body["trace"])
    r = client.post("/api/simulate", json={
        "profile": RTX_4060_LAPTOP.model_dump(by_alias=True),
        "workload": {"kind": "mlp_step", "N": 8, "gpus": 2, "pipeline": "gpipe",
                     "microbatches": 2}})
    assert r.status_code == 422  # no die-to-die link
