"""Wave quantization: when the tiles do not fill the SMs (DCI-024). Pure.

analyze() charges compute as mac_total / effective_macs_per_cycle, as if the
work spread evenly over every SM. But mapping.tile_aware_core puts each output
tile on one SM (tile index mod S), so SMs with one tile fewer than the busiest
sit idle while it finishes. This module measures that, and the stream-K
alternative that cuts the K loop across SMs to even the load.

Notation: S SMs, per-SM rate r = eff_macs / S MACs per cycle, tile tau of
m x n output cells over the full K.

- Data-parallel (today's mapping): SM s gets tiles {tau : index mod S = s},
  work_s = Σ m n K. makespan_dp = ceil(max_s work_s / r).
  wave_efficiency = (mac_total / S) / max_s work_s, the share of the busiest
  SM's time the average SM is busy: 1 when the tiles split evenly, 1/S with
  one tile. (Equal to ideal / makespan before rounding to whole cycles.)
- Stream-K: a unit is one K-step of one tile, m x n x (k-span) MACs. Units
  are ordered tile-major and cut into S contiguous runs of (nearly) equal
  MACs: a unit belongs to the SM whose share [s/S, (s+1)/S) of the total
  MACs it starts in, so no SM exceeds mac_total / S by more than one unit.
  (The spec's draft said runs of ceil(U / S) units; that starves the last
  SMs and can lose to data-parallel.) A tile whose units land on p > 1 SMs
  is split: the first p - 1 write an m x n fp32 partial to global memory and
  the finishing SM reads each back (2 x 4 bytes per cell per partial).
  fixup = max over split tiles of ceil(partials x m x n x 8 / bytes_per_cycle),
  on the finishing SM's critical path. makespan_sk = ceil(max_s work / r) +
  fixup.
- The launch runs whichever is shorter (ties go to data-parallel, which needs
  no fix-up pass).

Occupancy does not change any of this: two resident blocks on one SM share
its lanes, so r is unchanged. The animation draws one tile at a time; these
numbers assume all SMs run at once, as spec_27's two-die cost already does.
Real stream-K kernels (and the hardware block scheduler) are subtler; this is
the mental model.
"""

from __future__ import annotations

import math

from .models import GpuProfile, WaveInfo, Workload

ACC_BYTES = 4  # fp32 accumulators in every dtype mode
SM_WORK_CAP = 512  # longest per-SM list put on the wire


def _spans(n: int, t: int) -> list[int]:
    return [min(t, n - s) for s in range(0, n, t)]


def num_sms(profile: GpuProfile) -> int:
    cps = profile.cores_per_sm.rows * profile.cores_per_sm.cols
    return profile.total_cores() // cps


def dp_assignment(rows: list[int], cols: list[int], k_dim: int, sms: int) -> list[int]:
    """MACs per SM under the round-robin tile mapping (tile_aware_core)."""
    work = [0] * sms
    idx = 0
    for m in rows:
        for n in cols:
            work[idx % sms] += m * n * k_dim
            idx += 1
    return work


def stream_k_assignment(
    rows: list[int], cols: list[int], ks: list[int], sms: int
) -> tuple[list[int], list[tuple[int, int]]]:
    """(MACs per SM, [(cells, partials) for each split tile]).

    Units in tile-major order, cut into S runs of nearly equal MACs."""
    tiles = [(m * n) for m in rows for n in cols]
    units = [(ti, cells * k) for ti, cells in enumerate(tiles) for k in ks]
    total = sum(macs for _ti, macs in units)
    work = [0] * sms
    owners: dict[int, set[int]] = {}
    start = 0
    for ti, macs in units:
        s = start * sms // total  # the SM whose MAC share this unit starts in
        start += macs
        work[s] += macs
        owners.setdefault(ti, set()).add(s)
    splits = [(tiles[ti], len(o) - 1) for ti, o in sorted(owners.items()) if len(o) > 1]
    return work, splits


def wave_info(
    profile: GpuProfile,
    workload: Workload,
    m_dim: int,
    k_dim: int,
    n: int,
    t: int,
    eff_macs: float,
    load_side: int,
    first_load: int,
) -> WaveInfo:
    sms = num_sms(profile)
    rows, cols, ks = _spans(m_dim, t), _spans(n, t), _spans(k_dim, t)
    mac_total = m_dim * k_dim * n
    tiles = len(rows) * len(cols)
    bpc = profile.bandwidth.bytes_per_cycle

    dp = dp_assignment(rows, cols, k_dim, sms)
    sk, splits = stream_k_assignment(rows, cols, ks, sms)
    # cycles = MACs / (eff_macs / S), rounded up to whole cycles
    makespan_dp = math.ceil(max(dp) * sms / eff_macs)
    fixup = max(
        (math.ceil(p * cells * ACC_BYTES * 2 / bpc) for cells, p in splits),
        default=0,
    )
    makespan_sk = math.ceil(max(sk) * sms / eff_macs) + fixup
    schedule = "stream_k" if makespan_sk < makespan_dp else "data_parallel"
    best = min(makespan_dp, makespan_sk)

    return WaveInfo(
        sms=sms,
        tiles=tiles,
        waves=math.ceil(tiles / sms),
        idle_sms=sum(1 for w in dp if w == 0),
        wave_efficiency=(mac_total / sms) / max(dp),
        ideal_cycles=math.ceil(mac_total / eff_macs),
        makespan_dp_cycles=makespan_dp,
        makespan_sk_cycles=makespan_sk,
        split_tiles=len(splits),
        fixup_cycles=fixup,
        schedule=schedule,
        serial_cycles_waves=load_side + best,
        pipelined_cycles_waves=first_load + max(best, load_side - first_load),
        sm_work_macs=dp[:SM_WORK_CAP],
        sm_work_macs_sk=sk[:SM_WORK_CAP],
    )
