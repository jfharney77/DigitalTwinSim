# DCI-400 What NvidiaBlueField3's hardware pipeline is worth in host cores: the three data-path tasks the twin prices at 0 cores cost the host about 21 cores at 400 Gb/s of 1,518-byte packets and about 54 of its 64 at a typical packet mix, because a software data path scales with packets per second, not with a task list (per-core rates are estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

`NvidiaBlueField3`'s first hero counter, `hostCoresSpentOnInfrastructure`,
is 0 in DPU mode and 5 in NIC mode. Both numbers come from a fixed task
list: policy agents (1 core), the virtual switch control plane (2) and
storage emulation (2) run as software, and overlay encapsulation, the
stateful firewall and encryption on the wire are marked "done by the
hardware pipeline" and cost 0 cores in every mode. The engine says the core
counts are illustrative.

That leaves the card's biggest contribution out of the counter. The three
data-path tasks are the ones whose cost grows with traffic, and their cost
is set by **packets per second** (switching and connection tracking) and
**bytes per second** (encryption), not by a count of tasks. This item adds
a third column to the twin's mode table: the same six tasks with the data
path in host software, priced from the traffic.

The worked numbers use the card's 400 Gb/s (NVIDIA's port figure, already
sourced in the twin's `anatomy.py`) and two per-core rates that are
estimates, flagged: about 3 Mpps per core for a software virtual switch
with overlay encapsulation and connection tracking, and about 5 GB/s per
core for AES-GCM with the processor's AES instructions.

Packets per second at line rate, counting Ethernet's 20 bytes of preamble
and inter-frame gap per frame:

| Link | Packet size | Packets per second | Switching cores (3 Mpps each) | Encryption cores (5 GB/s each) | Data-path total |
|---|---|---|---|---|---|
| 400 Gb/s | 1,518 B | 32.5 M | 10.8 | 10.0 | about 21 |
| 400 Gb/s | simple IMIX (7:4:1 of 64, 594, 1,518 B; mean 361.8 B) | 130.9 M | 43.6 | 10.0 | about 54 |
| 400 Gb/s | 64 B | 595.2 M | 198.4 | 10.0 | more than the host has |
| 200 Gb/s | simple IMIX | 65.5 M | 21.8 | 5.0 | about 27 |

Add the twin's own five control-plane cores and the 64-core host gives
away about 26 cores at large packets and about 59 at the IMIX mix; at
minimum-size packets it cannot keep up at all, and the twin can show the
drop rate instead of a core count. In DPU mode the same column reads 0,
which is the counter's lesson made quantitative: the card does not save
"5 cores", it saves whatever the traffic would have cost.

## Motivation

- The counter exists to be 0, and its NIC-mode comparison (5) makes the
  card look like a small saving. The honest comparison is traffic-driven,
  and the twin already has the traffic (`PacketBatch` records, the
  1,000,000-packet flow).
- It teaches a real sizing rule (cores = packet rate ÷ per-core rate) that
  applies to every software data path in the suite.
- It keeps the twin's existing modes intact and adds a counterfactual
  column, the same honest-counterfactual pattern `NvidiaJetsonAGXThor`
  uses for remote inference.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `NvidiaBlueField3/backend/app/engine.py`: `DPU_ARM_CORES = 16`,
  `HOST_CORES = 64` (illustrative), `FLOW_PACKETS = 1_000_000`,
  `FORBIDDEN_PACKETS = 5_000`, `QUARANTINED_PACKETS = 2_000`;
  `_TASK_SPECS` lists six tasks with cores and a `hardware` flag (overlay,
  firewall, encryption at 0 cores, done by the pipeline);
  `host_cores_spent_on_infrastructure()` sums cores of tasks placed in a
  host-zone region; the mode table gives 0 (DPU mode) and 5 (NIC mode).
- `anatomy.py`: "One or two bracket ports, up to 400 Gb/s Ethernet or"
  InfiniBand; stat "Network ports (NVIDIA): 1 or 2, up to 400 Gb/s".
- Catalog items on this twin: DCI-201 (draw the refusals on `DpuView`). No
  item prices the data path.

## Proposed design

- New pure module `backend/app/datapath.py`:
  - `wire_bits(frame_bytes) = 8 · (frame_bytes + 20)`;
  - `pps(link_gbps, mix)` for a packet-size mix given as (size, weight)
    pairs, using the weighted mean frame size;
  - `software_cores(link_gbps, mix, utilisation, pps_per_core,
    crypto_gbytes_per_core, encrypted_share)` returning switching,
    encryption and total cores, and the shortfall when the total exceeds
    the cores left on the host;
  - `MIXES = {"large": ((1518, 1),), "imix": ((64, 7), (594, 4), (1518, 1)),
    "small": ((64, 1),)}`.
- Constants with provenance: `LINK_GBPS = 400` (NVIDIA, already in the
  twin), `SW_PPS_PER_CORE = 3e6` and `AES_GBYTES_PER_CORE = 5.0`
  (estimates, flagged; the spec cites any public benchmark found in step
  1 and keeps the estimate if none is citable).
- The mode table gains a third row, "NIC without offload (software data
  path)", computed from `datapath.py` at a chosen load (default: the
  IMIX mix at 50 % of line rate, which gives about 27 data-path cores plus
  5 control-plane cores, 32 of 64). The existing DPU and NIC rows and the
  hero counter's 0 and 5 are unchanged.
- `/api/datapath?gbps=&mix=&load=` returns the table above for the compare
  view; the frontend adds a small slider pair (load, mix) beside the mode
  table and a stacked bar of the host's 64 cores (tenant, control plane,
  data path, shortfall).

## Implementation steps

1. Look for citable per-core figures (a software virtual switch with
   overlay and connection tracking, and AES-GCM throughput per core) in
   public vendor or project benchmarks; record what was found and keep
   the estimates flagged if nothing citable exists.
2. Write `datapath.py` with tests pinning: 32.5 / 130.9 / 595.2 Mpps at
   400 Gb/s; 361.8 B IMIX mean; 10.8 / 43.6 / 198.4 switching cores;
   10.0 encryption cores; the shortfall at 64-byte packets; 0 cores in DPU
   mode for any load.
3. Add the third mode row and `/api/datapath`; keep the golden trace and
   the two hero counters unchanged.
4. Frontend slider pair and the 64-core stacked bar; README paragraph
   "What the pipeline is worth".

## Acceptance criteria

- `datapath.py` tests pass with the pinned values; every estimate is
  flagged in constants and UI text.
- The default trace, `hostCoresSpentOnInfrastructure` (0) and the NIC-mode
  comparison (5) are unchanged.
- The new row shows about 32 host cores at the default load and mix, and
  the bar shows a shortfall rather than a core count at 64-byte packets.

## Effort estimate

M (about 4 to 6 hours). The arithmetic is exact and small; the time goes
into finding citable per-core rates (or flagging the estimates clearly),
adding a row to a mode table that tests already pin, and the slider and
bar.

## Risks

- Per-core software rates vary by a factor of several with the processor,
  the flow-table size and the features enabled; a single number would
  mislead, so the UI shows the rate as a setting with the estimate as its
  default.
- A ConnectX NIC (the twin's NIC-mode comparison) can itself offload
  switching, so "NIC without offload" must be named as a third case, not
  as what NIC mode means.
- Encryption on the wire is not always on; `encrypted_share` defaults to 1
  in the table and the UI says so.

## Status history

- 2026-12-17: Proposed (catalog run, 12:00 ET slot, started from the
  channel). Engine and anatomy read on `5f368ec`; line-rate packet counts
  computed by script; per-core rates are estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
