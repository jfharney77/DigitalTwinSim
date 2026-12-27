# DCI-385 Bandwidth per core in DellPowerEdgeR9810: 16 channels at 12,800 MT/s give 1,638.4 GB/s, 8.53 GB/s for each of 192 cores against the R770's 4.76, so the twin's 160-thread workload (409.6 GB/s of cache-line traffic) loads this socket's memory to about 31 % where the R770 runs at about 63 %, about 121 ns against 152 ns of loaded latency, and no thread count at the twin's access rate can saturate it (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

The R9810 twin proves its one point carefully: with one socket, no
access crosses a socket (`cross_socket_accesses_m` is computed, zero
here and not zero for the two-socket counterfactual). It already carries
everything needed for the second thing a buyer of a 192-core socket
asks, **is there enough memory bandwidth per core?**, but never
multiplies it out: 16 channels (`MEMORY_CHANNELS`), 12,800 MT/s
(`MEMORY_MTS`), 192 cores, and a workload of 160 threads making 40
million accesses a second each (`THREADS`, `ACCESSES_PER_THREAD_M`).
The R770 comparison constants are already in the engine
(`R770_CHANNELS_PER_SOCKET` 8, `R770_MEMORY_MTS` 6,400, 86 P-cores per
socket).

This item adds the bandwidth arithmetic and a loaded-latency curve, so
the page can say how much of the memory the workload uses and what a
less generous memory system would cost it.

## The model

Peak bandwidth: `B = channels × 8 bytes × MT/s`.

- R9810: 16 × 8 × 12.8 GT/s = **1,638.4 GB/s**, **8.53 GB/s per core**
  at 192 cores.
- R770 (two sockets): 2 × 8 × 8 × 6.4 GT/s = **819.2 GB/s**,
  **4.76 GB/s per core** at 172 P-cores (the figure DCI-137 also uses).

Demand: `D = threads × accesses/s × 64 bytes` (one cache line per
access, the twin's access count read as line fills; reads and writes
are not split, an estimate). The twin's workload: 160 × 40 M × 64 B =
**409.6 GB/s**.

Utilisation against a sustained ceiling `η B` (η = 0.80, an estimate of
what streaming reaches against peak): `ρ = D / (η B)`.

- R9810: ρ = 409.6 / 1,310.7 = **0.31**.
- R770: ρ = 409.6 / 655.4 = **0.63**.

Loaded latency, a queueing form with an idle latency `L0` and a
service scale `S`: `L(ρ) = L0 + S · ρ / (2 (1 − ρ))` (the M/D/1 waiting
term; `L0` = 110 ns and `S` = 50 ns are estimates):

| | ρ | Loaded latency |
|---|---|---|
| R9810, twin's workload | 0.31 | about **121 ns** |
| R770, same workload | 0.63 | about **152 ns** |
| R770, all 172 cores at 40 M/s | 0.67 | about 161 ns |
| R9810, all 192 cores at 40 M/s | 0.38 | about 125 ns |

Saturation: to reach ρ = 0.9 the R9810 needs 1,179.6 GB/s, which at the
twin's 40 M accesses/s per thread is about 461 threads, more than the
192 cores can run; on 192 cores it needs about 96 M accesses/s per core
(107 M to reach the sustained ceiling). So the twin's workload is
latency-bound on this machine, and becomes bandwidth-bound only at about
2.4 times its access rate.

## Motivation

The page compares the R9810 with two-socket machines on placement only.
Memory bandwidth per core is the other reason a one-socket, 16-channel
design exists (the previous generation had 128 cores on fewer, slower
channels), and the twin has every input but shows none of the result.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerEdgeR9810/backend/app/engine.py`: the constants named above;
  `PlacementState` carries `channels_trained`, `memory_gb_online`,
  `memory_accesses_m` and `cross_socket_accesses_m`; nothing in GB/s or
  ns.
- `frontend/src/components/PlacementCounters.tsx` and `NodeView.tsx`.
- Related: DCI-219 (sub-NUMA clustering on this machine) and DCI-220
  (one memory-placement model in `twinkit`, including the R960's
  two-ceiling bandwidth). If DCI-220 lands first, this item's bandwidth
  and latency functions belong in that module, and the R9810 calls them.

## Proposed design

- `backend/app/bandwidth.py` (pure): `peak_gbps(channels, mts)`,
  `demand_gbps(threads, accesses_m, line=64)`, `utilisation(d, b, eta)`,
  `loaded_latency_ns(rho, l0, s)`, `threads_to(rho, ...)`.
- Two additive fields on `PlacementState`: `memory_demand_gbps` and
  `memory_utilisation` (0 before the workload runs), and an
  `Arithmetic`-style block with the R770 comparison so the page can show
  the sums.
- A small "Bandwidth" panel: two bars (R9810, R770) of peak and the
  workload's demand, and the latency curve with both machines' points.

## Implementation steps

1. Look for Intel's Diamond Rapids memory type at 12,800 MT/s (MRDIMM
   and DIMMs per channel) and a published idle latency; replace `L0`
   and η if found.
2. Write `bandwidth.py` with tests pinning 1,638.4 / 819.2 GB/s, 8.53 /
   4.76 GB/s per core, 409.6 GB/s, ρ 0.3125 / 0.625, 121.4 / 151.7 ns,
   and about 461 threads to ρ = 0.9.
3. Add the two fields with a golden re-pin limited to them; the
   cross-socket counter and every other field stay byte-identical.
4. Panel.

## Acceptance criteria

- `loaded_latency_ns` is increasing in ρ and raises for ρ ≥ 1.
- The trace's other fields are unchanged (golden test on all but the
  two new ones).
- The page labels η, `L0` and `S` as estimates and the channel count,
  speed and cores as Dell's or Techzine's, as the engine already does.

## Effort estimate

M (2 to 6 hours): a closed-form module with tests, two additive fields
and a two-bar panel.

## Risks

- One access is not always one line fill; prefetch and write-backs can
  double traffic. The demand is shown as a lower bound with that note.
- 12,800 MT/s may hold only with one module per channel; the engine's
  16 × 64 GB fit is one per channel, and the panel says so.

## Status history

- 2026-12-17: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Constants read from `engine.py` on `5f368ec`; arithmetic by
  hand, latency constants estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
