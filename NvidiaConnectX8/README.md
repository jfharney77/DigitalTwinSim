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

The honest cost is setup, and it is a cost in kernel calls and pinned
memory, not in time. Registration is the operation NVIDIA's GPUDirect RDMA
guide calls expensive, "taking up to milliseconds", and tells applications
to do once and cache. The trace gives it 8 ms, so setup is 108 ms against
640 ms on the wire. Pinned memory is unavailable to anything else until
released, and for a single message of about a gigabyte or less a socket
finishes first. The `reuse` step shows the other half: a second tensor that
costs no kernel call.

**Trace decision, 5 December 2026 (DCI-020): rebuilt.** Until then the trace
registered in 1,500 ms and taught that registration was the longest stage
and outlasted the transfer. NVIDIA's one published statement does not
support that, so the figure and the claim were removed. See
`trace_decision.json`, `VERIFICATION.md` and
`../docs/NVIDIA_TRACE_DECISIONS.md`.

Why 8 ms. NVIDIA gives a bound and no figure: "Pinning GPU device memory in
BAR is an expensive operation, taking up to milliseconds", with no region
size and no GPU named. Read literally, "milliseconds" means less than ten;
had NVIDIA meant tens or hundreds it would have said so. The twin takes the
upper end of that reading, 8 ms, for the whole register step on each server
(the pin, the adapter's translation table and the keys), so the stage is as
costly as the source allows and no costlier. It is not a measurement and
the register step, the tour, the catalog and the anatomy page say so. Any
value from 1 to 9 ms would leave every lesson of the trace unchanged; a
test (`test_trace_decision.py`) holds the trace inside the bound.

## Layout and commands

```
NvidiaConnectX8/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaConnectX8/frontend/  src/{api,types,level}.ts, App.tsx, components/{PathView,AnatomyPage,CatalogPage,UseCasePage,TransferControls,TransferCounters,LevelControl,CachePanel,PciePanel}.tsx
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
- Registration is 8 ms, inside NVIDIA's bound, and the whole setup (108 ms)
  is shorter than the transfer; the unique longest stage is the reuse step,
  one whole tensor in one step. (Before 5 December 2026: registration was
  the longest stage and setup took longer than the transfer.) Memory is
  pinned before any byte moves and released at teardown; the queue pair only moves forward and data needs
  ready-to-send.
- Reuse adds exactly its transfer time and no kernel call.
- Payload ledger: `payloadDeliveredGb == messagesCompleted × 1 GB`,
  monotonic, ending at 128.
- Transfer time is exact integer arithmetic: gigabytes × 8,000 ÷ 800 ms,
  no tolerance. The link is busy exactly when payload moves, never above
  800 Gb/s.
- Moving data lights the whole RDMA path and the sending application only.
- The socket comparison includes RDMA's setup, and a small payload goes
  the other way (break-even about 1.2 GB: one 1 GB message loses, 2 GB
  wins).

`test_trace_decision.py`: reads `trace_decision.json` and holds the served
trace to the decided figures (8 ms, 108 ms, 749 ms), to NVIDIA's bound, and
to copy that says whose figure the 8 ms is.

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
- The one visual is local and credited; the datasheet is cited at NVIDIA's
  own address; the root-complex limitation is attributed to NVIDIA.

`test_tour.py`: the shared tour invariants, the signature step pinned to the
transfer step by label and by counters, the counterfactual beat as the only
one that lights host RAM and the TCP/IP stack, registration given its own
beat that says whose figure the 8 ms is, the longest stage (reuse) given
its beat, scripts at levels 1/3/5, and vendor figures labelled as NVIDIA's.

`test_catalog.py`, `test_leveling.py`: as in every twin.

## Pin once or pin per message: the registration cache

`backend/app/regcache.py` (DCI-199), `GET /api/regcache` (the panel's sliders
`POST` the same inputs) and the panel at `#regcache`. On the twin's own
constants (800 Gb/s, 1 GB messages, an 8 ms pin): pinning on every message
takes 18 ms instead of 10, 444 Gb/s of 800. An LRU registration cache of 64
of 192 buffers (hit rate 0.609 by Che's approximation) gives 76.2% of the
link; pipelining the pin hides it for messages of 0.8 GB or more; pinning the
pool once beats both when it fits what the host can pin. A single buffer of
1.2 GB is where setup plus RDMA matches the socket path.

Illustrative: the buffer mix (equal buffers, Zipf popularity). The twin's
choice: the 8 ms pin, inside NVIDIA's "up to milliseconds" and the same at
every size, because the guide states no relation between pin time and region
size. Not charged: unpinning on eviction.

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
  Ethernet on the C8180 at up to 400 GbE per port, and the datasheet lists
  "1 port x 800/400/200/100 Gb/s" under InfiniBand and "1 port x
  400/200/100 Gb/s" under Ethernet, so 800 Gb/s on Ethernet is 2 × 400.
  The twin's single 800 Gb/s link is an InfiniBand XDR link. (Confirmed
  from raw text in the November 2026 verification pass.)
- **The "48-lane integrated PCIe switch" is NVIDIA's own wording**, not
  resellers' as the first build said. An NVIDIA developer article of
  May 18, 2025 describes ConnectX-8 as "integrating 48 lanes of PCIe Gen6
  connectivity with an integrated PCIe Gen6 switch". The plug-in card is a
  narrower thing: the user manual gives it a Gen6 x16 edge connector plus
  an optional auxiliary x16 link, and describes "the SuperNIC's 32-lane
  PCIe bus" split into two 16-lane buses. The datasheet lists "up to 48
  lanes" for the device. The catalog now says all three and corrects the
  attribution in place.
- **ConnectX-9 exists.** NVIDIA's product page gives it up to 1.6 Tb/s per
  GPU; its first firmware release (82.48.1000, February 2026 GA) says it
  "provides the same feature set as the ConnectX-8 adapter card", and
  82.50.1300 was current in November 2026. Its datasheet lists 800 Gb/s
  on one port for Ethernet as well as InfiniBand. ConnectX-8 is no longer
  the newest generation; the catalog says so.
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
  with availability stated for the following year. NVIDIA's developer
  article of May 18, 2025 says ConnectX-8 SuperNICs "are now in full
  production and integrated with NVIDIA HGX B300 and NVIDIA GB300 NVL72
  systems". Firmware releases run through 40.51.1002 (November 2026), and
  the user manual was last revised in November 2026. Shipping.
- Datasheet (September 2025 revision, NVIDIA's own copy): PCIe Gen6 up to
  48 lanes, 16 million I/O channels, MPI accelerations (burst-buffer
  offloads, collective operations, enhanced atomic operations, rendezvous
  protocol offloads), and an OCP 3.0 card and a dual mezzanine beside the
  two PCIe cards. It also lists "1 GB messages" for InfiniBand (the March
  2025 revision said 2 GB). The trace's 1 GB message size was chosen as an
  illustration before that line was read and is not derived from it.
- GPUDirect RDMA guide (CUDA documentation, release 13.5): the GPU and the
  third-party device "must share the same upstream PCI Express root
  complex"; pinning GPU memory is "an expensive operation, taking up to
  milliseconds"; lazy unpinning and registration caches are the
  recommended remedy; the pinnable amount is limited by the GPU's BAR
  size.
- GPUDirect RDMA gives PCIe devices direct access to GPU memory; dma-buf is
  the recommended registration path, nvidia-peermem the legacy one. The
  "10X" and Spectrum-X "1.6x" figures are NVIDIA's claims and are labelled.
- Linux kernel documentation: control operations go through the kernel,
  fast-path operations typically make no system call, and host pages
  pinned by `ib_uverbs` are accounted against `RLIMIT_MEMLOCK`. The kernel
  source (`umem.c` against `umem_dmabuf.c`) shows that accounting on the
  host-page path only; the dma-buf path the trace uses for GPU memory
  makes no such charge. The first build applied the limit to pinned GPU
  memory; the register step and the catalog are corrected.
- rdma-core (libibverbs): every call in the control ledger is one command
  to the kernel (`write()` or `ioctl()` on the uverbs device);
  `ibv_reg_dmabuf_mr` is the dma-buf registration call; the manual page
  for `ibv_modify_qp` gives the INIT, RTR, RTS sequence.

**Illustrative (labelled in the copy)**

- The 64 GB tensor, the 1 GB message size, and every duration: 40 ms open,
  8 ms registration (inside NVIDIA's "up to milliseconds"; the value is the
  twin's), 60 ms connect, 300 ms teardown. The 40 and 60 ms are not sourced
  at all, so the trace does not claim that opening or connecting costs more
  than pinning; NVIDIA's guide singles out pinning as the expensive call.
- The 10 GB/s host copy rate behind the socket path's 6.4 s.
- Transfer time ignores headers and acknowledgements.

**The twin's own reading**

- The path model: 4 writes into host memory and 2 system calls per message
  for a plain `send`/`recv` of a GPU buffer. It is a simple count along a
  drawn route, not a measurement. Zero-copy socket options
  (`MSG_ZEROCOPY`, `sendfile`) and interrupt costs are not modelled, and
  the copy says so.
- The control-call ledger (4 + 1 + 3 per server in setup, 5 in teardown)
  counts the standard verbs calls, each confirmed against rdma-core as one
  kernel command. It is a count of verbs calls only. rdma-core's
  `librdmacm` shows that exchanging addresses through the RDMA connection
  manager makes further kernel calls (`rdma_create_id`,
  `rdma_resolve_addr`, `rdma_resolve_route`, `rdma_connect` or
  `rdma_accept`, and each `rdma_get_cm_event` are writes to the rdma_cm
  device), and an exchange over a socket makes system calls too. Those are
  not in the 8 / 10 / 16 / 26, and the connect step now says so. The first
  build said the exchange went "through the RDMA connection manager" and
  counted three calls, which did not agree with each other.
- The exact registration time, 8 ms, within NVIDIA's published bound of
  "up to milliseconds" per pin (no region size). See "Why 8 ms" above. The
  earlier 1,500 ms, and the claims built on it (longest stage, longer than
  the transfer), were removed on 5 December 2026.
- That 64 GB of one GPU's memory can be pinned at once, as one region.
  NVIDIA's guide says "The maximum BAR size available for GPUDirect RDMA
  differs from GPU to GPU", gives 256 MB as the smallest on Kepler-class
  GPUs, and says "On some Tesla-class GPUs a large BAR feature is enabled,
  e.g. BAR1 size is set to 16GB or larger". It names no figure for a
  current data center GPU, so 64 GB is an assumption, labelled as one in
  the register step and the catalog. The `registration-fails` scenario
  plays the other case, an illustrative 32 GB limit.
- Completion by polling, a second small `SEND` to notify the receiver, and
  one x16 PCIe link per server with the GPU and adapter as peers.

**Unpublished or not found**

- Card power draw: the public user manual gives supply voltages only and
  points to a product specification behind NVIDIA's partner portal. No
  wattage is quoted anywhere in the twin.
- Registration time for a large GPU memory region (NVIDIA publishes only
  "up to milliseconds" per pin), and any NVIDIA latency or throughput
  measurement for ConnectX-8 RDMA. None is quoted as NVIDIA's.

## Sources

Every source below was read as raw text on 2026-11-27 (HTML fetched and
stripped locally, PDFs through `mutool`, source files from GitHub). The
per-source record, with addresses, is in `VERIFICATION.md` and
`sources.json`.

Opened, raw text:

- NVIDIA ConnectX-8 SuperNIC user manual: Introduction, Specifications,
  Supported Interfaces, PCIe Auxiliary Card Kit, Document Revision History
- NVIDIA ConnectX-8 SuperNIC datasheet, NVIDIA's own copy (September 2025
  revision), and the March 2025 revision on the reseller mirror the first
  build used, now fully legible
- NVIDIA Developer blog, ConnectX-8 SuperNICs and PCIe Gen6 (May 18, 2025)
- NVIDIA Ethernet SuperNICs product page
- NVIDIA Developer, GPUDirect
- NVIDIA GPUDirect RDMA guide (CUDA documentation, release 13.5, HTML)
- NVIDIA GPU Operator documentation, GPUDirect RDMA and GPUDirect Storage
- NVIDIA newsroom, Quantum-X800 and Spectrum-X800 announcement
  (March 18, 2024)
- NVIDIA ConnectX-8 and ConnectX-9 firmware release notes
- NVIDIA ConnectX-9 SuperNIC datasheet (November 2025)
- Linux kernel documentation, Userspace verbs access, and the kernel
  source files `umem.c` and `umem_dmabuf.c`
- rdma-core: libibverbs manual pages, `cmd.c`, `cmd_mr.c`, and
  `librdmacm/cma.c`

Not used as sources any more:

- Reseller listings (FS, CCNY, OWL360). The first build took "integrated
  PCIe switch" from them and said the wording was theirs. It is NVIDIA's.

Could not be read:

- "NVIDIA ConnectX-8 SuperNIC Product Specifications", the document with
  the card's power figures. The user manual says it is available through
  NVOnline or an NVIDIA representative. No wattage is quoted.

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

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `connectx3-card` | `the-ordinary-route` | `nic-a` | Not a ConnectX-8: a Mellanox ConnectX-3 adapter (model CX311A, one 10 Gb/s port), an ancestor five generations back in the same line, from before NVIDIA bought Mellanox. The shape of the job is unchanged: a PCIe edge connector on one side, a cage for the cable on the other, one chip under the heatsink between them. (Commons file "Mellanox CX311A 1 2024-02-29.jpeg") | Fastily · CC BY-SA 4.0 · Wikimedia Commons |
| `connectx7-ports-dgx-spark` | `ready-to-send` | `wire` | Not a ConnectX-8: the back of an NVIDIA DGX Spark desktop. The two wide cages on the right are the QSFP ports of its built-in ConnectX-7, the generation before. A cable between two cages like these is the link this twin's transfer crosses. (Commons file "Nvidia DGX Spark rear ports dllu.jpg") | Daniel Lu (User:dllu) · CC BY-SA 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "ConnectX-8", "ConnectX-7", "ConnectX-6", "ConnectX-5", "ConnectX-4", "ConnectX-3", "Mellanox ConnectX", "Mellanox MCX", "Mellanox network card", "OCP NIC 3.0" and the categories "Mellanox" and "NVIDIA ConnectX-7 SmartNIC". No photograph of a ConnectX-8 was found; the two photographs show earlier generations and are captioned as those.

## The slot sets the rate (TI-066, DCI-359)

The trace moves 64 GB at the port's 800 Gb/s. The bytes also cross PCIe on
both servers, so `backend/app/pcie.py` computes a ceiling for each of five
hops (GPU link, adapter link, port, adapter link, GPU link) and takes the
slowest. `GET /api/path` (and `POST`) serves it; the panel is at `#path` on the
trace page. The trace itself is unchanged: its 640 ms assumes Gen6 x16 at both
the GPU and the adapter on both servers, and the panel says so.

| Link | Ceiling, one direction | 64 GB when it is the slowest hop | Line rate used | With 256-byte payloads (estimate) |
|---|---|---|---|---|
| Gen4 x16 | 252 Gb/s | 2,031 ms | 32% | 230 Gb/s, 2,222 ms, 29% |
| Gen5 x16 | 504 Gb/s | 1,016 ms | 63% | 461 Gb/s, 1,111 ms, 58% |
| Gen6 x16 | 944 Gb/s (1,024 raw, 236 of 256 FLIT bytes) | 640 ms, the port's limit | 100% | 889 Gb/s, 640 ms, 100% |

DCI-359 added the Gen4 row (NVIDIA gives the edge connector as "Gen6 (5.0 and
4.0 compatible)"), the `lineRateUsedPercent` figure (the path's ceiling over
the port's 800 Gb/s), and a drawing in the panel: the path as a pipe, each hop
as thick as its ceiling and the flow as thick as the thinnest, so a PCIe hop
that binds is drawn thinner than the wire (`frontend/src/hopPipe.ts`,
`components/HopPipe.tsx`, `npm test`). It is drawn in the panel and not on the
map, because the map plays the trace, which assumes Gen6 everywhere. The
specification's `slot` and `gpuGen` inputs are this route's `adapterA`/`B` and
`gpuA`/`B` (`gen4`, `gen5`, `gen6`, and `gen5-aux` for the adapter); the trace
route takes no such input and is unchanged.

The auxiliary card adds a second Gen5 x16 link (1,008 Gb/s together), which
fills the port only for traffic that uses both.

- **Read:** 16 and 32 GT/s with 128b/130b and 64 GT/s with 236 packet bytes
  in a 256-byte FLIT (a PCI-SIG director's presentation, not the
  specification); the auxiliary card's Gen5 x16 link, Socket Direct and the
  Gen4 and Gen5 compatibility of the edge connector (NVIDIA's manual); the
  PowerEdge XE9780's card slots as Gen5 x16 (Dell's product page), which is
  why the Gen5 case is not hypothetical. All re-read on 2026-12-18.
- **Where NVIDIA says more than the twin draws:** the manual says Socket
  Direct "enables 800Gb/s or 400Gb/s connectivity for servers with PCIe Gen5
  or Gen4 capability, respectively". The twin agrees for traffic that uses
  both links (1,008 Gb/s together on Gen5) and keeps its own reading for one
  GPU's one flow. A Gen4 server with the auxiliary card is not an option in
  the panel.
- **The twin's reading:** that one queue pair from one GPU uses one of the two
  Socket Direct links.
- **Estimated:** the header bytes behind the payload-size input (24 on Gen4
  and Gen5, 16 on Gen6). Off by default.
- **Not modelled:** flow control and acknowledgements, network headers, and the
  processor root complex between GPU and adapter, or a PCIe switch a second
  device shares. No GPU is named; the panel speaks of link generations only.

## Failure scenario: `registration-fails`

`GET /api/transfer?scenario=registration-fails` (listed by
`GET /api/scenarios`, 404 for an unknown id, `#scenario=registration-fails` in
the UI). The applications open the device, ask to register 64 GB of GPU
memory, and are refused because only 32 GB can be pinned. The queue pair stays
in RESET, `payloadDeliveredGb` and `silentFallbacks` are 0 on every step, host
RAM and the TCP/IP stack are never lit, and the control ledger ends at 18
kernel calls (no deregistration). `backend/app/scenarios.py` is pure;
`backend/tests/test_scenarios.py` pins the transfer trace to a digest at every
level.

The cause differs from the specification, which named the locked-memory
limit. This twin's own verification found that the kernel charges
`RLIMIT_MEMLOCK` for host pages (`umem.c`) and not for dma-buf GPU memory
(`umem_dmabuf.c`), so the refusal is the BAR-size limit NVIDIA's GPUDirect
RDMA guide documents. The 32 GB figure, the timings, and an application that
stops and reports instead of choosing another transport are the twin's
reading.

The map also carries one flow path (`flowPaths`, spec 11): the payload along
the RDMA route, at a rate read from the trace's `linkGbps`.
