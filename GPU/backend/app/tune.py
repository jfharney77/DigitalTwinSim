"""Tile-size and double-buffer autotuner (DCI-005). Pure: no FastAPI, no I/O.

Given a profile and a matmul shape, search every tile size the slider offers
(the whole matrix, then T = 1 .. max(M, K, N) - 1, ragged edges included),
serial and double-buffered, on the scalar (cuda) path and, where the die
declares the workload's dtype, the tensor path. Report each configuration's
metrics and the winner per objective.

The two metrics are the ones the simulator page already shows for a run:

- cycles: `Summary.serial_cycles` with double buffering off,
  `Summary.pipelined_cycles` with it on (analyze(), spec_04/05/23). This is the
  "cycles" read-out in the Counters panel.
- energy: `Summary.energy_joules`, the spec_25 ledger Σ powerWatts x cycleCost
  over the trace. Building the trace costs O(states) and a T = 1 run at N = 64
  has about 270k states, so `ledger()` below evaluates the same sum in closed
  form, one term per tile shape. tests/test_tune.py checks it against
  `attach_energy(simulate(...))` on many small runs.

The dtype, shape, block size and seed are the user's; the tuner never changes
precision (that changes the numbers computed, not just the schedule). Two-GPU
runs are not searched: the tuner works on one die.
"""

from __future__ import annotations

import math

from .engine import (
    _load_bytes,
    analyze,
    effective_tile_size,
    resolve_dims,
    span_counts,
    tensor_multiplier,
)
from .smem import replay_cycles
from .models import (
    DTYPE_BITS,
    GpuProfile,
    TuneConfig,
    TuneResult,
    TuneSkip,
    Workload,
)


def tile_candidates(workload: Workload) -> list[int]:
    """0 (one tile: the whole matrix), then every T below the largest dim.
    T >= max(M, K, N) is the same run as 0, so it is not listed twice."""
    m, k, n = resolve_dims(workload)
    return [0, *range(1, max(m, k, n))]


def _active_lanes(r: int, c: int, t: int, cores_per_sm: int) -> int:
    """Distinct lanes an r x c output tile lights (mapping.tile_aware_core:
    lane = (local_i * T + local_j) mod cores_per_sm, all on one SM)."""
    # c <= T, so local_i*T + local_j is injective; when its largest value
    # is below cores_per_sm no two cells share a lane.
    if (r - 1) * t + (c - 1) < cores_per_sm:
        return r * c
    return len({(i * t + j) % cores_per_sm for i in range(r) for j in range(c)})


def ledger(profile: GpuProfile, workload: Workload) -> tuple[float, int]:
    """(Σ powerWatts x cycleCost, Σ cycleCost) of `simulate(profile, workload)`
    for a single-die matmul, without building the trace.

    The trace (engine._simulate_serial / _simulate_pipelined) is: an idle and
    a done bookend (cost 1, idle watts); per tile pair a LOAD (stalled: idle +
    memory watts, cost max(1, ceil(bytes / bpc))), except that double
    buffering keeps only the first; ceil(depth / ranks) compute states per
    pair (cost 1, idle + lane watts; background prefetch adds no watts); one
    writeback per output tile (cost 1, idle + lane + memory watts)."""
    m_dim, k_dim, n = resolve_dims(workload)
    t = effective_tile_size(max(m_dim, k_dim, n), workload.tile_size)
    bits = DTYPE_BITS[workload.dtype]
    bpc = profile.bandwidth.bytes_per_cycle
    pw = profile.power
    cps = profile.cores_per_sm.rows * profile.cores_per_sm.cols
    mma_k = (
        profile.tensor.mma_k
        if tensor_multiplier(profile, workload) is not None and profile.tensor
        else None
    )
    idle_w = pw.idle_w
    mem_w = pw.byte_w * bpc

    energy = 2 * idle_w  # idle and done bookends
    cycles = 2
    if workload.double_buffer:  # only the prologue load is a state
        cost = max(1, math.ceil(_load_bytes(
            0, min(t, m_dim), 0, min(t, n), 0, min(t, k_dim), bits) / bpc))
        cost += replay_cycles(workload.smem_layout, t, min(t, m_dim), min(t, k_dim), bits)
        energy += (idle_w + mem_w) * cost
        cycles += cost
    # Every sum depends only on span lengths, and each dimension has at most
    # two (engine.span_counts), so add shape x count instead of walking tiles.
    for r, nr in span_counts(m_dim, t):
        for c, nc in span_counts(n, t):
            tiles = nr * nc
            lanes = _active_lanes(r, c, t, cps)
            compute_w = idle_w + pw.lane_w * (cps if mma_k else lanes)
            for d, nk in span_counts(k_dim, t):
                pairs = tiles * nk
                if not workload.double_buffer:
                    cost = max(1, math.ceil(_load_bytes(0, r, 0, c, 0, d, bits) / bpc))
                    cost += replay_cycles(workload.smem_layout, t, r, d, bits)
                    energy += (idle_w + mem_w) * cost * pairs
                    cycles += cost * pairs
                steps = math.ceil(d / mma_k) if mma_k else d
                energy += compute_w * steps * pairs
                cycles += steps * pairs
            energy += (idle_w + pw.lane_w * lanes + mem_w) * tiles  # writebacks
            cycles += tiles
    return energy, cycles


def _measure(profile: GpuProfile, w: Workload) -> list[TuneConfig]:
    """Both schedules for one (tile, execution): analyze() once, the ledger twice."""
    s = analyze(profile, w)
    m, k, n = resolve_dims(w)
    macs = m * k * n
    out = []
    for db in (False, True):
        wd = w.model_copy(update={"double_buffer": db})
        energy, ledger_cycles = ledger(profile, wd)
        cycles = s.pipelined_cycles if db else s.serial_cycles
        exposed = cycles - s.compute_cycles_total  # load cycles not hidden
        hidden = (
            1 - exposed / s.load_cycles_total if s.load_cycles_total else 0.0
        )
        out.append(
            TuneConfig(
                tile_size=w.tile_size,
                effective_tile=effective_tile_size(max(m, k, n), w.tile_size),
                double_buffer=db,
                execution=w.execution,
                cycles=cycles,
                energy_joules=energy,
                joules_per_mac=energy / macs,
                ledger_cycles=ledger_cycles,
                bytes_moved=s.bytes_moved,
                load_cycles=s.load_cycles_total,
                compute_cycles=s.compute_cycles_total,
                hidden_load_fraction=max(0.0, hidden),
                regime=s.regime,
            )
        )
    return out


def _tile_words(c: TuneConfig, max_dim: int) -> str:
    if c.effective_tile >= max_dim:
        return "one tile (the whole matrix)"
    return f"{c.effective_tile}x{c.effective_tile} tiles"


def _reason_cycles(c: TuneConfig, max_dim: int) -> str:
    parts = [f"{_tile_words(c, max_dim)} move {c.bytes_moved} bytes"]
    if c.double_buffer and c.load_cycles:
        parts.append(
            f"double buffering hides {round(100 * c.hidden_load_fraction)}% of "
            "the load time behind compute"
        )
    elif c.effective_tile >= max_dim:
        parts.append("with one tile there is nothing to overlap")
    else:
        parts.append("every load is paid in full")
    if c.execution == "tensor":
        parts.append("tensor cores shorten the compute")
    return "; ".join(parts) + "."


def _reason_energy(c: TuneConfig, max_dim: int) -> str:
    words = (
        f"{_tile_words(c, max_dim)} move {c.bytes_moved} bytes and take "
        f"{c.ledger_cycles} ledger cycles"
    )
    if c.execution == "tensor":
        words += "; tensor cores do each MAC in fewer steps"
    return words + "."


def _key(metric: str):
    other = "energy_joules" if metric == "cycles" else "cycles"

    def k(c: TuneConfig):
        # Ties go to the simpler setting: serial before double-buffered,
        # cuda before tensor, larger tiles before smaller.
        return (
            getattr(c, metric),
            getattr(c, other),
            c.double_buffer,
            c.execution != "cuda",
            -c.effective_tile,
        )

    return k


def pareto_front(configs: list[TuneConfig]) -> list[int]:
    """Indices of configurations no other beats on both cycles and energy."""
    front = []
    for i, a in enumerate(configs):
        dominated = any(
            (b.cycles <= a.cycles and b.energy_joules <= a.energy_joules)
            and (b.cycles < a.cycles or b.energy_joules < a.energy_joules)
            for b in configs
        )
        if not dominated:
            front.append(i)
    return front


def autotune(profile: GpuProfile, workload: Workload) -> TuneResult:
    """Exhaustive search over tile size x double buffering x execution."""
    base = workload.model_copy(
        update={"kind": "matmul", "gpus": 1, "roofline": False,
                "l2_blocks": 0, "tile_order": "row"}
    )
    m, k, n = resolve_dims(base)
    max_dim = max(m, k, n)
    executions = ["cuda"]
    skipped: list[TuneSkip] = []
    supported = sorted(profile.tensor.multipliers) if profile.tensor else []
    if base.dtype in supported:
        executions.append("tensor")
    else:
        skipped.append(
            TuneSkip(
                execution="tensor",
                reason=(
                    f"{profile.name} has no tensor path for {base.dtype}"
                    if supported
                    else f"{profile.name} has no tensor units"
                ),
            )
        )
    if workload.l2_blocks or workload.tile_order != "row":
        skipped.append(
            TuneSkip(execution="cuda", reason=(
                "the L2 cache and tile order are not part of the search; "
                "it runs row-major with no cache"))
        )
    if workload.gpus == 2:
        skipped.append(
            TuneSkip(execution="cuda", reason="two-GPU runs are not searched; this is one die")
        )

    configs: list[TuneConfig] = []
    for ex in executions:
        for t in tile_candidates(base):
            configs.extend(
                _measure(profile, base.model_copy(update={"tile_size": t, "execution": ex}))
            )

    def best(metric: str) -> int:
        return min(range(len(configs)), key=lambda i: _key(metric)(configs[i]))

    bc, be, bj = best("cycles"), best("energy_joules"), best("joules_per_mac")
    return TuneResult(
        dtype=base.dtype,
        configs=configs,
        best_cycles=bc,
        best_energy=be,
        best_joules_per_mac=bj,
        pareto=pareto_front(configs),
        reason_cycles=_reason_cycles(configs[bc], max_dim),
        reason_energy=_reason_energy(configs[be], max_dim),
        skipped=skipped,
    )
