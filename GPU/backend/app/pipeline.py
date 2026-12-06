"""Pipeline-parallel training step on two dies (DCI-040). Pure.

spec_06's MLP split by layer: stage 0 (die 0) holds layer 1, stage 1 (die 1)
layer 2. The batch (the N rows of X) is cut into m microbatches of r = N/m
rows. Per microbatch j:

  F0_j  (die 0)  Z1_j = X_j W1, A1_j = relu(Z1_j)               1 matmul r x N x N
  fwd_j (link)   A1_j to die 1                                    r N elements
  S1_j  (die 1)  Z2_j = A1_j W2, d2_j = Z2_j - Y_j,
                 dW2 += A1_j^T d2_j, G_j = d2_j W2^T               3 matmuls
  bwd_j (link)   G_j back to die 0                                r N elements
  B0_j  (die 0)  d1_j = G_j * relu'(Z1_j), dW1 += X_j^T d1_j      1 matmul N x r x N

then each die applies SGD once with the accumulated gradient. Every matmul is
engine.simulate() at its own M x K x N, unchanged. The weights after a step
equal spec_06's single-die step up to summation order, and the loss is the
same sum (tests pin both).

Schedules (die 1 always runs S1_1 .. S1_m in order):
- gpipe: die 0 runs every F0, then every B0.
- 1f1b: die 0 runs F0_1, then F0_j, B0_{j-1} for j = 2..m, then B0_m, so it
  never holds more than two microbatches' activations.

`makespan()` is an event-driven list schedule over the two dies and the link
(full duplex: a forward and a backward transfer may overlap; transfers of one
direction queue). Each op starts when its die is free and its inputs have
arrived. With idealized costs F0 = B0 = u, S1 = 3u and free transfers it gives
3um + 2u against a single die's 5um: speedup 5m / (3m + 2), capped at 5/3 by
the slower stage, not 2 by the die count.

The trace is one logical sequence with two die views, as in spec_27: ops are
emitted in order of start time, each state tagged with its die (`gpu`), and
the link transfers as `exchange` states. Microbatch and stage per op ride in
`summary.pipeline.timeline` (state index ranges), not as new SimState fields.
"""

from __future__ import annotations

import math

from .engine import simulate
from .matrices import MatrixF, make_mlp_data
from .mlp import (
    ETA,
    MATMULS_PER_STEP,
    OPS_PER_STEP,
    _pointwise_state,
    mse,
    relu,
    relu_mask,
    sgd,
    sub,
    transpose,
)
from .models import (
    GpuProfile,
    MlpInfo,
    MlpOp,
    PipelineInfo,
    PipelineOp,
    SimState,
    Workload,
)

# Op names shared with spec_06's op strip (OpPipeline): index = op position.
OP_NAMES = [
    "Z1 = X·W1",
    "A1 = relu(Z1)",
    "Z2 = A1·W2",
    "δ2 = Z2 − Y",
    "dW2 = A1ᵀ·δ2",
    "δ1 = δ2·W2ᵀ ⊙ relu′",
    "dW1 = Xᵀ·δ1",
    "W ← W − η·dW",
]


def partition(n: int, m: int) -> list[tuple[int, int]]:
    """Row ranges of the m microbatches (m divides n, n / m >= 2)."""
    r = n // m
    return [(j * r, (j + 1) * r) for j in range(m)]


def schedule(m: int, kind: str) -> dict[int, list[tuple[str, int]]]:
    """Issue order per die: [(op, microbatch)], op in F0, B0, S1."""
    if kind == "gpipe":
        die0 = [("F0", j) for j in range(m)] + [("B0", j) for j in range(m)]
    else:
        die0 = [("F0", 0)]
        for j in range(1, m):
            die0 += [("F0", j), ("B0", j - 1)]
        die0.append(("B0", m - 1))
    return {0: die0, 1: [("S1", j) for j in range(m)]}


def stash_microbatches(m: int, kind: str) -> int:
    """Most microbatches die 0 holds forwarded but not yet backwarded."""
    held = peak = 0
    for op, _j in schedule(m, kind)[0]:
        held += 1 if op == "F0" else -1
        peak = max(peak, held)
    return peak


def makespan(
    costs: dict[str, int], m: int, kind: str, xfer: int, update: int = 0
) -> tuple[int, list[tuple[str, int, int, int]]]:
    """(makespan, [(op, microbatch, start, end)]) for per-microbatch op costs
    {"F0", "B0", "S1"}, transfer cost `xfer` each way, and a final update of
    `update` cycles on each die."""
    sched = schedule(m, kind)
    done: dict[tuple[str, int], int] = {}
    free = {0: 0, 1: 0, "fwd": 0, "bwd": 0}
    pos = {0: 0, 1: 0}
    events: list[tuple[str, int, int, int]] = []

    def ready(op: str, j: int) -> int | None:
        if op == "F0":
            return 0
        if op == "S1":
            return done.get(("fwd", j))
        return done.get(("bwd", j))  # B0

    # Advance whichever die can make progress; transfers start the moment
    # their producer finishes (their own channel permitting).
    while pos[0] < len(sched[0]) or pos[1] < len(sched[1]):
        progressed = False
        for die in (0, 1):
            if pos[die] >= len(sched[die]):
                continue
            op, j = sched[die][pos[die]]
            r = ready(op, j)
            if r is None:
                continue
            start = max(free[die], r)
            end = start + costs[op]
            free[die] = end
            done[(op, j)] = end
            events.append((op, j, start, end))
            pos[die] += 1
            progressed = True
            chan = "fwd" if op == "F0" else "bwd" if op == "S1" else None
            if chan:
                xs = max(free[chan], end)
                free[chan] = xs + xfer
                done[(chan, j)] = xs + xfer
                events.append((chan, j, xs, xs + xfer))
        if not progressed:  # pragma: no cover - the schedules never deadlock
            raise RuntimeError("pipeline schedule deadlocked")
    for die in (0, 1):
        events.append(("U", die, free[die], free[die] + update))
        free[die] += update
    return max(free[0], free[1]), events


def _op_cost(trace: list[SimState]) -> int:
    return sum(s.cycle_cost for s in trace)


def simulate_pipeline(
    profile: GpuProfile, workload: Workload
) -> tuple[list[SimState], MlpInfo, PipelineInfo, tuple[MatrixF, MatrixF]]:
    """Trace, op strip, pipeline read-out, and the weights after the run."""
    n, m, kind = workload.n, workload.microbatches, workload.pipeline or "gpipe"
    steps = workload.steps
    r = n // m
    total_cores = profile.total_cores()
    grand_total = steps * MATMULS_PER_STEP * n**3
    x, y, w1, w2 = make_mlp_data(n, workload.seed)
    base = workload.model_copy(update={
        "kind": "matmul", "gpus": 1, "pipeline": None, "microbatches": 1,
        "roofline": False, "waves": False,
    })

    def mm_trace(rows: int, k: int, cols: int) -> list[SimState]:
        w = base.model_copy(update={
            "n": cols, "m": 0 if rows == cols else rows, "k_dim": 0 if k == cols else k,
        })
        return simulate(profile, w)[1:-1]

    # Engine sub-traces per op shape (the same for every microbatch).
    t_fwd = mm_trace(r, n, n)  # Z1_j, Z2_j, G_j: r x N times N x N
    t_dw = mm_trace(n, r, n)  # dW_j: N x r times r x N
    pw = _pointwise_state(profile, n)
    link = profile.link
    assert link is not None  # main.py refuses linkless profiles
    bits = {"fp32": 32, "fp16": 16, "bf16": 16, "int8": 8, "fp8": 8, "fp4": 4}[
        workload.dtype
    ]
    xfer = max(1, math.ceil(r * n * bits / 8 / link.bytes_per_cycle))
    costs = {
        "F0": _op_cost(t_fwd) + 1,  # matmul + relu
        "S1": 2 * _op_cost(t_fwd) + _op_cost(t_dw) + 1,  # Z2, dW2, G + loss
        "B0": _op_cost(t_dw) + 1,  # mask + dW1
    }
    span, events = makespan(costs, m, kind, xfer, update=1)
    one_die = m * (costs["F0"] + costs["S1"] + costs["B0"]) + 2
    busy = one_die
    stash = stash_microbatches(m, kind) * 2 * r * n * bits // 8  # X_j and Z1_j

    trace: list[SimState] = []
    timeline: list[PipelineOp] = []
    losses: list[float] = []
    ops = [MlpOp(name=nm, kind="pointwise" if i in (1, 3, 7) else "matmul")
           for _s in range(steps) for i, nm in enumerate(OP_NAMES)]
    cycle = 0
    mac_done = 0

    def emit(states, gpu, op_index, step, extra=None):
        nonlocal cycle, mac_done
        base_mac = mac_done
        for s in states:
            cycle += 1
            upd = {
                "cycle": cycle, "gpu": gpu, "mac_total": grand_total,
                "mac_done": base_mac + s.mac_done,
                "op_index": op_index, "op_count": steps * OPS_PER_STEP,
                "op_name": OP_NAMES[op_index % OPS_PER_STEP] if op_index is not None else None,
                "step_index": step,
            }
            if extra:
                upd.update(extra)
            trace.append(s.model_copy(update=upd))
        if states:
            mac_done = trace[-1].mac_done

    def pointwise(gpu, op_index, step):
        emit([pw.model_copy(update={"mac_done": 0})], gpu, op_index, step)

    trace.append(SimState(
        cycle=0, phase="idle", k=0, mac_done=0, mac_total=grand_total,
        mem_active=False, core_state=["idle"] * total_cores, active_cores=0,
        utilization=0.0, power_watts=profile.power.idle_w,
    ))

    exch_w = profile.power.idle_w + profile.power.byte_w * link.bytes_per_cycle
    order = sorted(events, key=lambda e: (e[2], 0 if e[0] in ("F0", "B0") else 1
                                          if e[0] == "S1" else 2))
    for step in range(steps):
        o = step * OPS_PER_STEP
        z1 = [None] * m
        a1 = [None] * m
        g = [None] * m
        dw1 = [[0.0] * n for _ in range(n)]
        dw2 = [[0.0] * n for _ in range(n)]
        loss = 0.0
        rows = partition(n, m)
        for op, j, start, end in order:
            first = len(trace)
            if op == "F0":
                lo, hi = rows[j]
                z1[j] = [[sum(x[i][k] * w1[k][c] for k in range(n)) for c in range(n)]
                         for i in range(lo, hi)]
                a1[j] = relu(z1[j])
                emit(t_fwd, 0, o + 0, step)
                pointwise(0, o + 1, step)
            elif op == "S1":
                lo, hi = rows[j]
                z2 = [[sum(a1[j][i][k] * w2[k][c] for k in range(n)) for c in range(n)]
                      for i in range(r)]
                loss += mse(z2, y[lo:hi])
                d2 = sub(z2, y[lo:hi])
                emit(t_fwd, 1, o + 2, step)
                pointwise(1, o + 3, step)
                at = transpose(a1[j])
                part = [[sum(at[i][k] * d2[k][c] for k in range(r)) for c in range(n)]
                        for i in range(n)]
                dw2 = [[u + v for u, v in zip(ra, rb)] for ra, rb in zip(dw2, part)]
                emit(t_dw, 1, o + 4, step)
                w2t = transpose(w2)
                g[j] = [[sum(d2[i][k] * w2t[k][c] for k in range(n)) for c in range(n)]
                        for i in range(r)]
                emit(t_fwd, 1, o + 5, step)
            elif op == "B0":
                lo, hi = rows[j]
                d1 = relu_mask(z1[j], g[j])
                pointwise(0, o + 5, step)
                xt = transpose(x[lo:hi])
                part = [[sum(xt[i][k] * d1[k][c] for k in range(r)) for c in range(n)]
                        for i in range(n)]
                dw1 = [[u + v for u, v in zip(ra, rb)] for ra, rb in zip(dw1, part)]
                emit(t_dw, 0, o + 6, step)
            elif op in ("fwd", "bwd"):
                cycle += 1
                trace.append(trace[-1].model_copy(update={
                    "phase": "exchange", "gpu": None, "cycle": cycle,
                    "stalled": True, "mem_active": False, "cycle_cost": xfer,
                    "core_state": ["idle"] * total_cores, "active_cores": 0,
                    "utilization": 0.0, "power_watts": exch_w,
                    "op_index": None, "op_name": None, "prefetching": False,
                    "tile_row": None, "tile_col": None, "k_tile": None,
                }))
            elif op == "U":
                pointwise(j, o + 7, step)
            timeline.append(PipelineOp(
                op=op, microbatch=j if op != "U" else None,
                die=0 if op in ("F0", "B0") else 1 if op == "S1" else (j if op == "U" else None),
                start=start, end=end, first_state=first, last_state=len(trace) - 1,
                step=step,
            ))
        losses.append(loss)
        w1 = sgd(w1, dw1, ETA)
        w2 = sgd(w2, dw2, ETA)

    cycle += 1
    trace.append(trace[0].model_copy(update={
        "cycle": cycle, "phase": "done", "mac_done": grand_total,
    }))

    info = MlpInfo(ops=ops, ops_per_step=OPS_PER_STEP, loss=losses, eta=ETA)
    pinfo = PipelineInfo(
        schedule=kind,  # type: ignore[arg-type]
        microbatches=m,
        rows_per_microbatch=r,
        stage_cycles=[costs["F0"] + costs["B0"], costs["S1"]],
        op_cycles=[costs["F0"], costs["B0"], costs["S1"]],
        transfer_cycles=xfer,
        makespan_cycles=span * steps,
        one_die_cycles=one_die * steps,
        speedup=one_die / span,
        bubble_fraction=1 - busy / (2 * span),
        stash_bytes=stash,
        timeline=timeline,
    )
    return trace, info, pinfo, (w1, w2)
