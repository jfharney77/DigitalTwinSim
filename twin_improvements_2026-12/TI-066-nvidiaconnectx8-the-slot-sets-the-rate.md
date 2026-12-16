# TI-066 NvidiaConnectX8: An 800 Gb/s port behind a Gen5 x16 link moves about 500, so both the adapter's slot and the GPU's own link have to be checked
- **Category:** Intelligence
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace moves 64 GB at the port's 800 Gb/s. The data also crosses PCIe on both servers, which the twin never prices. Add a path calculator whose answer is the slowest hop.

## Current state
- `NvidiaConnectX8/backend/app/engine.py`: `_transfer_ms(gigabytes) = gigabytes × 8 × 1000 // LINK_GBPS`, 640 ms. PCIe does not appear in the arithmetic.
- README lists "PCIe Gen6 x16 at 64 GT/s, Gen5 compatible; optional additional x16 link through an auxiliary card", and assumes "one x16 PCIe link per server with the GPU and adapter as peers".
- The socket path is bounded by a stated host copy rate; the RDMA path is bounded only by the network.
- DCI-199 is about registration cost, not link width.

## Proposed design
- `pcie_gbps(gen, lanes)` from transfer rate × lanes × encoding efficiency: Gen5 x16 = 32 × 16 × 128/130 = 504 Gb/s before packet headers; Gen6 x16 = 1,024 Gb/s raw, less FLIT overhead.
- `path_gbps = min(port, adapter host link, GPU link)` at each end.
- A panel: adapter link (Gen5 x16, Gen6 x16, Gen5 x16 plus auxiliary x16) and GPU link (Gen5 x16, Gen6 x16).
- 64 GB results before header overhead: 640 ms when PCIe is not the limit; about 1,016 ms behind Gen5 x16.
- The key case: a Gen5 GPU behind a Gen6 adapter is still about 500 Gb/s, whatever the adapter's slot.
- A "header efficiency" input (payload size) as an estimate, off by default.
- The default trace stays byte-identical.

## Implementation steps
1. Add the two pure functions and the combinations table.
2. Route `GET /api/path`, panel on the trace page.
3. State in the transfer step which links the 640 ms assumes (text only, accept the digest), or leave the trace and put the statement in the panel.
4. Tests; catalog entry for the auxiliary card gains the computed consequence.

## Acceptance criteria
- Gen5 x16 computes to 504 Gb/s within 1.
- Path rate equals the minimum over all hops for all combinations.
- Any path with a single Gen5 x16 hop takes at least 1,000 ms for 64 GB.
- Gen6 x16 at both ends reproduces the trace's 640 ms.
- Two Gen5 x16 links to one adapter clear 800 Gb/s only for traffic that can use both; the panel says so for a single GPU on one link.

## Sources to confirm
- PCIe signalling rates and encodings from PCI-SIG material; FLIT efficiency not read yet.
- NVIDIA's user manual on how the auxiliary link's lanes are presented (multi-host or socket-direct), which decides whether one GPU can use both.
- Which GPUs are Gen5 or Gen6: cite per GPU or speak only of link generations.

## Risks
- Real PCIe throughput is lower than these ceilings. Label them ceilings.
- A CPU root complex between GPU and adapter can cost more than the link; name it and do not model it.
