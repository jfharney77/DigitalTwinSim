# DCI-359 Which slot lets NvidiaConnectX8 reach 800 Gb/s: a PCIe Gen5 x16 link carries about 460 Gb/s of data, so the twin's 64 GB tensor takes about 1.11 s instead of 640 ms unless every link on the path is Gen6 x16 (about 890 Gb/s) or two Gen5 x16 links through the auxiliary connector (about 920 Gb/s) (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

NvidiaConnectX8's trace moves a 64 GB tensor in 640 ms, which is the
800 Gb/s line rate exactly (`transfer_ms(64) = 64 * 8 * 1000 // 800`).
That assumes the adapter can read GPU memory over PCIe as fast as the wire
sends it. NVIDIA's hardware documentation says the SuperNIC "supports PCI
Express Gen6 (5.0 and 4.0 compatible) through an x16 edge connector", and
that an MCIO connector "allows connectivity to an additional PCIe x16
interface". Whether 800 Gb/s is reachable therefore depends on the slot and
on the GPU at the other end of the PCIe path, and the twin never asks.

From the PCIe line rates and their encoding and packet overheads
(estimates where marked):

| Path from GPU memory to the adapter | Raw per direction | Data rate (est.) | 64 GB tensor | Of 800 Gb/s |
|---|---|---|---|---|
| Gen6 x16 (64 GT/s, 256 B FLITs) | 1,024 Gb/s | about 890 Gb/s | 640 ms (wire-bound) | 100 % |
| Gen5 x16 (32 GT/s, 128b/130b) | 504 Gb/s | about 460 Gb/s | about 1,111 ms | 58 % |
| Gen5 x16 + Gen5 x16 over MCIO | 1,008 Gb/s | about 920 Gb/s | 640 ms (wire-bound) | 100 % |
| Gen4 x16 | 252 Gb/s | about 230 Gb/s | about 2,222 ms | 29 % |

Data rates: Gen5 and Gen4 take 256 B payloads with about 24 B of framing,
header and LCRC per packet (256 / 280 = 0.914); Gen6 carries 236 TLP bytes
in each 256 B FLIT and then about 16 B of header per 256 B payload
(0.922 x 0.941). Flow-control and acknowledgement traffic is ignored. All
four rows are estimates to replace with measured figures if NVIDIA or Dell
publish them.

The twin's one idea, "the kernel leaves the data path", is unchanged. This
item adds its physical counterpart: **the slower PCIe link on the path
leaves the line rate on the table**, whichever one it is.

## Motivation

- The twin promises 800 Gb/s without naming the PCIe generation of either
  end. A reader planning a server with Gen5 GPUs would expect 640 ms and
  get nearly twice that.
- The socket path already has its own ceiling (`HOST_COPY_GB_PER_S = 10`),
  so the twin knows how to cap a path; the RDMA path just has none.
- It connects to the server twins that seat these adapters (XE9680,
  XE9780) and to DCI-344, which asks what happens when a SuperNIC is down.

## Current state

- `NvidiaConnectX8/backend/app/engine.py` (`add-ai-factory-twins`
  `5f368ec`): `TENSOR_GB = 64`, `MESSAGE_GB = 1`, `HOST_COPY_GB_PER_S = 10`,
  `transfer_ms(gigabytes) = gigabytes * 8 * 1000 // LINK_GBPS`,
  `socket_transfer_ms` capped by host copies.
- `NvidiaConnectX8/backend/app/anatomy.py`: `LINK_GBPS`, `RDMA_PATH`,
  `SOCKET_PATH`; the anatomy says "PCIe Gen6" in the README but no path
  carries a PCIe rate.
- `DCI-199` (registration cache) and `DCI-344` (dead SuperNIC) touch the
  same twin; neither models PCIe.

## Proposed design

- `NvidiaConnectX8/backend/app/pcie.py` (pure):
  - `PCIE_GENS = {4: (16, 128/130), 5: (32, 128/130), 6: (64, "flit")}`.
  - `raw_gbps(gen, lanes)`, `data_gbps(gen, lanes, payload_b=256)` with the
    overheads above as named constants and a note on each.
  - `path_gbps(links)` = the minimum over the links on the path.
  - `transfer_ms(gb, link_gbps, pcie_path)` = `gb * 8000 /
    min(link_gbps, path_gbps(pcie_path))`.
- A `slot` query on `/api/transfer` with values `gen6x16` (default, keeps
  today's trace byte-identical), `gen5x16`, `gen5x16x2`, `gen4x16`, and a
  `gpuGen` for the GPU's own link. The response gains a
  `pcie` block: each link's data rate, the binding link and the 64 GB time.
- One counter, `lineRateUsedPercent`, 100 on the default and 58 on Gen5.
- `PathView` labels the PCIe hop with its generation and draws it thinner
  than the wire when it binds.

## Implementation steps

1. Read the ConnectX-8 user manual's PCIe and Auxiliary Card Kit pages for
   which lanes the MCIO path supports and which modes (Socket Direct,
   Multi-Host) reach 800 Gb/s; read Dell's XE9780 and XE9680 technical
   guides for how the adapters attach. Record sources.
2. Write `pcie.py` with tests pinning 504 / 1,008 / 1,024 Gb/s raw, the
   four data rates to the nearest 10 Gb/s, and 1,111 ms at Gen5 x16.
3. Add the `slot` query and the `pcie` block; the default must leave the
   golden trace byte-identical.
4. Add the label in `PathView` and one sentence to the `transfer` step and
   the catalog's adapter entry.

## Acceptance criteria

- Default request: trace and golden unchanged, 640 ms.
- `slot=gen5x16`: 64 GB in 1,111 ± 15 ms, `lineRateUsedPercent` 58 ± 2, the
  binding link named.
- `slot=gen5x16x2` and `gen6x16`: wire-bound at 640 ms.
- Every overhead constant has a comment saying whether it is a PCIe
  specification value or an estimate.

## Effort estimate

M (about 4 to 5 hours): one small pure module, one optional query, one
label, plus a sourcing pass on NVIDIA's manual.

## Risks

- PCIe efficiency depends on maximum payload size, read-request size and
  completion behaviour; GPU reads (non-posted) can be less efficient than
  writes. Keep the data rates as labelled estimates and show the formula.
- Some servers put a PCIe switch between GPU and adapter; the minimum
  over links still holds, but contention with a second device sharing the
  uplink does not appear. Say so.
- Do not state which GPUs attach at Gen6 without a source.

## Status history

- 2026-12-16: Proposed (catalog run, 04:00 ET slot, started from the
  channel). NVIDIA's ConnectX-8 "Supported Interfaces" page read through a
  stored copy retrieved 2026-10-27; PCIe arithmetic derived here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
