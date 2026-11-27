# NvidiaConnectX8 — ConnectX-8 SuperNIC digital twin

A narrative twin of the **NVIDIA ConnectX-8 SuperNIC**, NVIDIA's 800 Gb/s
network adapter for AI servers (InfiniBand or Ethernet, PCIe Gen6). Same
architecture as every twin in this repo: a pure-engine FastAPI backend, a
React/Vite frontend in the house clean-design skin, a trace the frontend
plays on its own clock.

## The one idea

**The kernel leaves the data path.** With RDMA (remote direct memory access)
and GPUDirect RDMA, a buffer in one server's GPU memory arrives in another
server's GPU memory without a system call per message and without being
written into either host's RAM. The kernel sets the connection up, by
pinning and registering the memory and building the queue pair, and then is
absent while data moves.

The idea is carried three ways:

- **Hero counters** in `TransferState`: `hostMemoryCopies` and
  `kernelCrossingsPerMessage`, both constrained to 0. They are computed, by
  `host_memory_writes(path)` and `kernel_crossings_per_message(path)` in
  `engine.py`, from the RDMA path drawn on the anatomy. The same two
  functions run on the socket path on the same map return 4 and 2, and the
  trace carries those as `cfHostMemoryCopies` /
  `cfKernelCrossingsPerMessage`, with running totals
  (`cfHostBytesWrittenGb`, `cfKernelCrossings`).
- **Geometry**: the RDMA path is the hardware row of the map and nothing
  else; host RAM, the TCP/IP stack and the RDMA control path sit strictly
  above it; the socket path has to leave the row on both servers.
- **Signature tour step** `kernel-leaves-the-data-path`, whose
  `trace_cursor` is the first transfer step.

The honest cost is setup. Registration is the unique longest stage and takes
longer than the transfer it enables (1,600 ms of setup against 640 ms on the
wire, illustrative), pinned memory is unavailable to anything else until
released, and for a small payload a socket finishes first. The `reuse` step
shows the other half: a second tensor that costs no kernel call.

## Layout and commands

```
NvidiaConnectX8/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaConnectX8/frontend/  src/{api,types,level}.ts, App.tsx, components/{PathView,AnatomyPage,CatalogPage,UseCasePage,TransferControls,TransferCounters,LevelControl}.tsx
NvidiaConnectX8/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8100 background, frontend :5273
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8100`. Trace endpoint is
  `GET /api/transfer`, returning `TransferResponse` (the trace plus an
  `arithmetic` block with both paths' counts and the timings they imply).
  Pages: `/` transfer, `#anatomy`, `#components`, `#usecases`, `#tour`.

## The trace

Phases: `idle → open → register → connect → armed → transfer → complete →
reuse → teardown` (10 steps; `transfer` has two). One 64 GB tensor
(illustrative) goes from GPU memory on server A to GPU memory on server B
as 64 RDMA writes of 1 GB over one 800 Gb/s link, then a second tensor
reuses the registration.

## Invariants (tests/)

`test_engine.py`

- Shared: steps from zero, phase order never regresses and every phase is
  reached, the clock advances, only real regions lit, determinism, engine
  purity (AST-checked).
- `hostMemoryCopies == 0` and `kernelCrossingsPerMessage == 0` on every
  step, and equal to the path model run on the RDMA path.
- The same path model gives 4 and 2 on the socket path, and 2 and 0 on a
  host-memory RDMA path (no GPUDirect), so the zeros are a result.
- Counterfactual ledgers: `cfHostBytesWrittenGb == 4 × payloadDeliveredGb`
  and `cfKernelCrossings == 2 × messagesCompleted` on every step.
- No kernel-row region is lit from `armed` through `reuse`; the TCP/IP
  stack and host RAM are never lit at all; the RDMA control blocks are lit
  in exactly `{open, register, connect, teardown}`.
- `controlPathKernelCalls` grows by exactly the ledger's listed calls in
  each control phase (8, 10, 16, then 26 at teardown) and by nothing
  elsewhere.
- Registration is the unique longest stage; setup takes longer than the
  transfer; memory is pinned before any byte moves and released at
  teardown; the queue pair only moves forward and data needs
  ready-to-send.
- Reuse adds exactly its transfer time and no kernel call.
- Payload ledger: `payloadDeliveredGb == messagesCompleted × 1 GB`,
  monotonic, ending at 128.
- Transfer time is exact integer arithmetic: gigabytes × 8,000 ÷ 800 ms,
  no tolerance. The link is busy exactly when payload moves, never above
  800 Gb/s.
- Moving data lights the whole RDMA path and the sending application only.
- The socket comparison includes RDMA's setup, and a small payload goes
  the other way.

`test_anatomy.py`

- Two servers, mirror images about the centre line; the link is the only
  region crossing it.
- The RDMA path is one row, left to right, GPU memory to GPU memory, and
  every region in that row is on it.
- Every kernel-side region lies strictly above that row and off the path;
  user space lies above the kernel.
- The socket path shares both endpoints, the adapters and the link, and
  leaves the row for host RAM and the kernel stack on both servers.
- No path visits the RDMA control block.
- The one visual is local and credited; second-hand sources say so.

`test_tour.py`: the shared tour invariants, the signature step pinned to the
transfer step by label and by counters, the counterfactual beat as the only
one that lights host RAM and the TCP/IP stack, registration given its own
beat, scripts at levels 1/3/5, and vendor figures labelled as NVIDIA's.

`test_catalog.py`, `test_leveling.py`: as in every twin.

## Where research changed the brief

- The brief's idea held. Two refinements came from reading the sources.
- **The kernel is not removed, it is moved to the edges.** The Linux
  kernel's own documentation states the split: resource management goes
  through the kernel, fast-path operations are typically done with no
  system call. So the twin counts the kernel's control work
  (`controlPathKernelCalls`, 26 calls in all) instead of leaving it out,
  and adds a `teardown` phase where the kernel returns.
- **"Copies" needed a definition.** A hardware DMA write by the adapter
  into a kernel buffer is not a CPU copy. The counter is therefore defined
  as the number of times each payload byte is written into host memory (a
  user buffer or a socket buffer), which is what the path model counts.
  The field keeps the brief's name `hostMemoryCopies`.
- **800 Gb/s as one port is InfiniBand only.** NVIDIA's user manual lists
  Ethernet on the C8180 at up to 400 GbE per port, so 800 Gb/s on Ethernet
  is 2 × 400. The twin's single 800 Gb/s link is an InfiniBand XDR link.
- **The "48-lane integrated PCIe switch"** is reseller wording. NVIDIA's
  user manual says PCIe Gen6 x16 plus an optional auxiliary x16 link; the
  datasheet lists "up to 48 lanes". The twin says exactly that.
- **ConnectX-9 exists.** NVIDIA's product page gives it up to 1.6 Tb/s per
  GPU and firmware release notes for it are dated February 2026.
  ConnectX-8 is no longer the newest generation; the catalog says so.
- A `reuse` step and an `armed` step were added to the suggested
  register / connect / transfer / complete trace, because amortization is
  what makes the setup cost a fair trade.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA unless noted)**

- Up to 800 Gb/s, InfiniBand and Ethernet; RDMA and RoCE; PCIe Gen6 x16 at
  64 GT/s, Gen5 compatible; optional additional x16 link through an
  auxiliary card; IBTA 1.7; IPsec/PSP, PTP/SyncE, secure boot.
- Models: C8180 and C8180L (single OSFP cage, InfiniBand XDR, Ethernet to
  400 GbE), C8240 (dual QSFP112, 400 GbE default, InfiniBand NDR).
- Announced March 18, 2024 as the adapter of the Quantum-X800 platform,
  with availability stated for the following year. General-availability
  firmware releases exist through February 2026, and resellers list the
  cards. Shipping.
- GPUDirect RDMA gives PCIe devices direct access to GPU memory; dma-buf is
  the recommended registration path, nvidia-peermem the legacy one. The
  "10X" and Spectrum-X "1.6x" figures are NVIDIA's claims and are labelled.
- Linux kernel documentation: control operations go through the kernel,
  fast-path operations typically make no system call, pinned memory is
  accounted against `RLIMIT_MEMLOCK`.

**Illustrative (labelled in the copy)**

- The 64 GB tensor, the 1 GB message size, and every duration: 40 ms open,
  1,500 ms registration, 60 ms connect, 300 ms teardown.
- The 10 GB/s host copy rate behind the socket path's 6.4 s.
- Transfer time ignores headers and acknowledgements.

**The twin's own reading**

- The path model: 4 writes into host memory and 2 system calls per message
  for a plain `send`/`recv` of a GPU buffer. It is a simple count along a
  drawn route, not a measurement. Zero-copy socket options
  (`MSG_ZEROCOPY`, `sendfile`) and interrupt costs are not modelled, and
  the copy says so.
- The control-call ledger (4 + 1 + 3 per server in setup, 5 in teardown)
  uses the standard verbs names; real counts vary with the library and
  the connection manager.
- Completion by polling, a second small `SEND` to notify the receiver, and
  one x16 PCIe link per server with the GPU and adapter as peers.

**Unpublished or not found**

- Card power draw: the public user manual gives supply voltages only and
  points to a product specification behind NVIDIA's partner portal. No
  wattage is quoted anywhere in the twin.
- Registration time for GPU memory, and any NVIDIA latency or throughput
  measurement for ConnectX-8 RDMA. None is quoted.

## Sources

Opened:

- NVIDIA ConnectX-8 SuperNIC user manual, Introduction and Specifications
  (`networking-docs.nvidia.com/connectx8hw/...`)
- NVIDIA Ethernet SuperNICs product page
- NVIDIA Developer, GPUDirect
- NVIDIA GPU Operator documentation, GPUDirect RDMA and GPUDirect Storage
- NVIDIA newsroom, Quantum-X800 and Spectrum-X800 announcement
  (March 18, 2024)
- Linux kernel documentation, Userspace verbs access

Read second-hand:

- NVIDIA ConnectX-8 SuperNIC datasheet: fetched from a reseller mirror
  (Naddod) as a PDF whose text layer could be only partly decoded, and read
  through a search excerpt. Used for "up to 48 lanes", "16 million I/O
  channels" and the MPI offload list.
- ConnectX-8 and ConnectX-9 firmware release notes: titles and excerpts
  from search results (GA release dates, "same feature set").
- Reseller listings (FS, CCNY, OWL360): excerpts only, used for the
  observation that cards are on sale and for the "integrated PCIe switch"
  wording, which is attributed to resellers.

Could not be read:

- NVIDIA's GPUDirect RDMA guide (CUDA documentation PDF): downloaded, text
  not extractable here. Nothing rests on it alone.
- NVIDIA's own datasheet URL (an asset-CDN link) was not opened; the
  mirror above stands in.

## Cross-references

- `DellProMaxGB300/`: the template, and the same move inside one machine
  (`explicitCopiesGb` exists to be 0). That workstation has a ConnectX-8.
- `DellExascale/`: metadata leaves the data path; this twin is that idea
  one layer down, and GPUDirect Storage joins the two.
- `DellPowerEdgeXE9780/`: where the ConnectX-8 device sits (on the GPU
  board). This twin is about what it does, not where it is.
- `DellQuantumX800/`: the InfiniBand fabric on the other end of the link,
  whose subnet manager also programs and then leaves.
- `DellPowerSwitchSN6000/`: the Ethernet fabric that has to keep RoCE from
  seeing loss.

## For the lead

Not registered in `ports.json`, `components.json` or the root docs, per the
brief. Suggested table row: family `network`, backend 8100, frontend 5273,
trace `/api/transfer`.
