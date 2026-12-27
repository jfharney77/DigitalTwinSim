# DCI-230 What the chassis wall costs an all-reduce in DellPowerEdgeXE9680: with the twin's own 900 GB/s NVLink and eight 400 GbE NICs, a 1 GB all-reduce takes 3.9 ms inside one server and 8.6 ms across 16 when each GPU uses its own NIC (bandwidth-only estimate), against about 41 ms if the eight GPUs shared one NIC, so one NIC per GPU is what keeps crossing the wall to about 2.2 times the inside cost instead of about 10.6

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The XE9680 twin's idea is "NVLink stops at the chassis wall": eight GPUs
fuse into one NVLink domain (`gpusInDomain` 8, never more) and scale past
the wall goes through eight 400 GbE NICs, one per GPU (`nicsUp` 8). Its
copy warns about the units (900 GB/s is bytes, 400 GbE is bits) but never
says what the wall costs the job that crosses it most: the gradient
all-reduce.

This item adds the standard bandwidth-only (α-β with α = 0) all-reduce
cost, read over the twin's own figures. For a payload of S bytes on a
ring of n members with per-direction link bandwidth B, each member
sends and receives 2(n−1)/n · S, so t = 2(n−1)/n · S / B. NVLink's
900 GB/s is both directions, so B = 450 GB/s each way; a 400 Gb/s NIC
gives B = 50 GB/s each way.

For S = 1 GB (about 500 million bf16 gradients):

| Layout | 2 servers | 16 servers | 128 servers |
|---|---|---|---|
| Inside one server only (8 GPUs on NVLink) | 3.89 ms | 3.89 ms | 3.89 ms |
| Hierarchical, one NIC per GPU: reduce-scatter in, each GPU all-reduces its 1/8 over its own NIC, all-gather in | 6.39 ms | **8.58 ms** | 8.85 ms |
| Flat ring whose wall crossings carry the whole stream at one NIC's speed | 37.50 ms | 39.69 ms | 39.96 ms |
| Hierarchical through one NIC per server (the counterfactual) | — | **41.39 ms** | — |

- In the hierarchical layout each NIC carries only 1/8 of the gradient,
  so eight NICs act together like a 400 GB/s pipe: the cross-wall phase
  is 4.69 ms at 16 servers and tends to 5.0 ms however many servers join.
- With one shared NIC the cross-wall phase alone is 37.5 ms at 16
  servers, nearly ten times the whole inside all-reduce.
- So the twin's "one NIC per GPU" design choice is worth about 4.8 times
  on this collective at 16 servers (41.39 / 8.58).

These are bandwidth-only estimates: no per-step latency, no protocol
overhead, no congestion. The spec states that each is a lower bound.

## Motivation

- It gives the twin's two hero counters a reason the reader can feel:
  `nicsUp = 8` is not decoration, it is what keeps the wall cheap.
- It connects to the twins on either side: `DellPowerEdgeXE9712` moves
  the wall out to a 72-GPU rack, and PhysicsFabric (DCI-106, DCI-109)
  models the leaf-spine those NICs plug into.
- The XE9680 twin has had only one mention in this catalog (as the
  template for DCI-192).

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellPowerEdgeXE9680/backend/app/engine.py`: phases off to ready;
  `gpus_in_domain` 0 then 8 from `fuse`; `nics_up` 0 then 8 from
  `fabric`. The copy names 900 GB/s per GPU for H100/H200 NVLink and
  eight 400 GbE NICs, and explains bytes against bits (step `fabric`).
- `anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `leveling.py`;
  frontend `ChassisView`, `PowerOnCounters`.
- No collective or timing model.

## Proposed design

- `backend/app/collective.py` (pure): `ring_allreduce_s(S, n, B)`,
  `hierarchical_s(S, servers, gpus=8, nvlink_B, nic_B, nics_per_server)`
  and `flat_ring_s(S, servers, gpus, nic_B)`, with `alpha_s = 0` by
  default and an optional per-step latency for a reader who wants it.
- Constants read from one place: `NVLINK_GBPS_BIDIR = 900` and
  `NIC_GBITS = 400` moved from the copy strings into `engine.py`
  constants that the copy then formats, so the numbers cannot drift.
- `GET /api/allreduce?bytes=&servers=&nicsPerServer=` returning the
  three phases per layout.
- Use-case page: a small three-bar chart (reduce-scatter, cross-wall,
  all-gather) with sliders for servers (2 to 128) and NICs per server
  (1, 2, 4, 8). No change to the power-on trace or its counters.

## Implementation steps

1. Move the 900 GB/s and 400 GbE figures into named constants and
   check every copy string that states them still reads the same.
2. Write `collective.py` with the table above pinned in tests, plus the
   limit test (cross-wall phase → 2 · (S/8) / 50 GB/s as servers grow).
3. Add the endpoint and the use-case chart, labelled "bandwidth-only
   estimate, lower bound".
4. Cross-link from the `fabric` tour stop.

## Acceptance criteria

- `collective` reproduces every table cell to 0.01 ms.
- With `nicsPerServer = 8` the cross-wall phase never exceeds 5.0 ms for
  S = 1 GB at any server count.
- The power-on trace is byte-identical (golden digest).

## Effort estimate with reasoning

M (about 4 hours): a closed-form module, one endpoint and one chart.
Moving the two constants out of the copy is the only refactor.

## Risks

- B200 boards (named in the twin's catalog) use NVLink 5 at 1.8 TB/s;
  the module must take the board as input rather than fix 900 GB/s.
- Real collective libraries pick ring, tree or other algorithms by size;
  the item must say it shows one textbook schedule, not what a library
  would choose.

## Status history

- 2026-12-11: Proposed (20:00 ET slot). `engine.py` and `README.md` read
  on `add-ai-factory-twins` 5a22ed8. Table from a scratch script; 1 GB
  payload and α = 0 are estimates.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
