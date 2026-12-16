# NvidiaConnectX8 — source verification, 2026-11-27

Every source was fetched with `curl` and read as raw text: HTML stripped
locally, PDFs extracted with `mutool draw -F txt`, source files taken from
GitHub's raw endpoint. No summarising fetch was used for any claim below.
Two web searches were used only to find addresses (the firmware release
notes), and the pages they pointed to were then read raw.

No trace number changed. Phase order, the unique longest stage
(`register`) and the signature tour step (`kernel-leaves-the-data-path`)
are unchanged. `leveling.py` is untouched and `engine.py` is still pure.

## Sources

| Source | Outcome | URL read | How read | What it settled or changed |
|---|---|---|---|---|
| NVIDIA ConnectX-8 SuperNIC user manual, Introduction | confirmed | https://networking-docs.nvidia.com/connectx8hw/introduction (last updated October 30, 2026) | raw HTML text | 800 Gb/s InfiniBand and Ethernet; PCIe Gen6 at 64 GT/s on an x16 edge connector, Gen5 on the extension; IBTA 1.7; "Up to 400 Gigabit Ethernet"; RDMA and RoCE; IPsec and PSP; PTP clock, PPS in/out, SyncE; secure boot and secure firmware update; rendezvous protocol offload. New: "The SuperNIC's 32-lane PCIe bus is split into two 16-lane buses" (Socket Direct), now in the catalog. |
| User manual, Specifications | confirmed | https://networking-docs.nvidia.com/connectx8hw/specifications (last updated November 9, 2026) | raw HTML text | C8180 / C8180L (partner-cooled) / C8240, cages, data rates (C8180 InfiniBand XDR, Ethernet 400/200/100; C8240 InfiniBand NDR and below), "Optional: Additional PCIe x16 Gen5 ... through the PCIe auxiliary card and MCIO harness", voltages only with power figures behind NVOnline. |
| User manual, Supported Interfaces, PCIe Auxiliary Card Kit, Document Revision History | confirmed (new) | https://networking-docs.nvidia.com/connectx8hw/supported-interfaces , /pcie-auxiliary-card-kit , /document-revision-history | raw HTML text | Socket Direct and Down Stream Port options; the manual is still maintained (revision of November 2026, which removed a C8220 model added a year earlier; the twin never mentioned that model). |
| NVIDIA ConnectX-8 SuperNIC datasheet | corrected (source replaced) | https://resources.nvidia.com/en-us-accelerated-networking-resource-library/connectx-datasheet-c , whose viewer loads https://dam-cdn.nvd.orangelogic.com/AssetLink/57slw65yka7470k51x846hm17777yoyk.pdf (revision 4248150, SEP25) | PDF text, complete | "PCIe Gen6: up to 48 lanes", "16 million I/O channels", MPI accelerations (burst-buffer offloads, collective operations, enhanced atomic operations, rendezvous protocol offloads) all confirmed verbatim. Confirms 800 Gb/s on one port for InfiniBand only: "1 port x 800/400/200/100 Gb/s" under InfiniBand, "1 port x 400/200/100 Gb/s" under Ethernet. Confirms an OCP 3.0 card ("OCP 3.0 TSFF 1P x OSFP") and a dual mezzanine; the catalog had credited the OCP card to NVIDIA's documentation generally, and the user manual does not list it. The twin now cites this address in place of the reseller mirror. |
| Same datasheet on the reseller mirror (Naddod), March 2025 revision | confirmed, superseded | https://resource.naddod.com/files/Products-NIC/2025-06-03/connectx-datasheet-connectx-8-supernic-nvidia-3679250-011571.pdf | PDF text, complete (the text layer extracts cleanly with `mutool`) | Same figures as above. Differences from the current revision: no OCP 3.0 line, and "2GB messages" where the September 2025 revision says "1 GB messages". No longer cited. |
| NVIDIA Developer blog, "NVIDIA ConnectX-8 SuperNICs Advance AI Platform Architecture with PCIe Gen6 Connectivity", May 18, 2025 | corrected (new source) | https://developer.nvidia.com/blog/nvidia-connectx-8-supernics-advance-ai-platform-architecture-with-pcie-gen6-connectivity/ | raw HTML text | The twin said "integrated PCIe switch" was resellers' wording. NVIDIA writes: "ConnectX-8 addresses this by integrating 48 lanes of PCIe Gen6 connectivity with an integrated PCIe Gen6 switch". Attribution corrected in the catalog and README. Also: "ConnectX-8 SuperNICs are now in full production and integrated with NVIDIA HGX B300 and NVIDIA GB300 NVL72 systems", which replaces reseller listings as the evidence for shipping. |
| NVIDIA Ethernet SuperNICs product page | confirmed | https://www.nvidia.com/en-us/networking/products/ethernet/supernic | raw HTML text | "up to 800 Gb/s of total network bandwidth"; ConnectX-9 "up to 1.6 Tb/s throughput per GPU"; Spectrum-X "1.6x over off-the-shelf (OTS) Ethernet fabrics". |
| NVIDIA Developer, GPUDirect | confirmed | https://developer.nvidia.com/gpudirect | raw HTML text | "enables peripheral PCIe devices direct access to GPU memory"; "eliminates the system CPUs and the required buffer copies of data via the system memory, resulting in 10X better performance"; the GPUDirect Storage description. |
| NVIDIA GPUDirect RDMA guide (CUDA documentation, release 13.5, November 2, 2026) | corrected (was unread) | https://docs.nvidia.com/cuda/gpudirect-rdma/index.html (HTML, complete); https://docs.nvidia.com/cuda/pdf/GPUDirect_RDMA.pdf (PDF text, extracts with `mutool`) | raw HTML text | Three changes. (1) "the two devices must share the same upstream PCI Express root complex": the PCIe region said only that it "depends on the server"; it now states NVIDIA's limitation. (2) "Pinning GPU device memory in BAR is an expensive operation, taking up to milliseconds": the README had said no registration time was published. The trace's 1,500 ms is kept as an illustration and the register step (levels 2 to 4), the tour, the catalog and an anatomy stat now say that NVIDIA's figure is "up to milliseconds" with no region size. (3) Pinnable GPU memory is limited by BAR size; the twin's 64 GB is now labelled an assumption. The guide's "lazy unpinning" and registration cache are the documented form of the trace's `reuse` step, and the tour says so. |
| NVIDIA GPU Operator documentation, GPUDirect RDMA and GPUDirect Storage | confirmed | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-rdma.html | raw HTML text | "NVIDIA recommends using DMA-BUF when it is supported"; "the legacy nvidia-peermem kernel module"; "NCCL supports DMA-BUF and uses DMA-BUF by default when the Linux kernel, GPU driver, and network driver support DMA-BUF". |
| NVIDIA newsroom, Quantum-X800 and Spectrum-X800 announcement | confirmed | https://nvidianews.nvidia.com/news/networking-switches-gpu-computing-ai | raw HTML text | Dated March 18, 2024; the Quantum-X800 platform "includes the NVIDIA Quantum Q3400 switch and the NVIDIA ConnectX-8 SuperNIC"; "Next year, Quantum-X800 and Spectrum-X800 will be available ...". |
| Linux kernel documentation, Userspace verbs access | confirmed, one use corrected | https://docs.kernel.org/infiniband/user_verbs.html (7.4.0-rc4 tree) | raw HTML text | The slow-path and fast-path split is verbatim as the twin quotes it. The memory-pinning paragraph is about `get_user_pages()` on host pages. The twin applied its `RLIMIT_MEMLOCK` accounting to pinned GPU memory; see the next row. |
| Linux kernel source, `drivers/infiniband/core/umem.c` and `umem_dmabuf.c` | corrected (new source) | https://raw.githubusercontent.com/torvalds/linux/master/drivers/infiniband/core/umem.c , .../umem_dmabuf.c | raw source | `umem.c` charges `pinned_vm` and checks `rlimit(RLIMIT_MEMLOCK)`. `umem_dmabuf.c` does neither. The register step (levels 3 and 4) and the registration category's limits line no longer say pinned GPU memory counts against the locked-memory limit. |
| rdma-core: libibverbs manual pages, `libibverbs/cmd.c`, `libibverbs/cmd_mr.c`, `librdmacm/cma.c` | confirmed, one statement corrected (new source) | https://raw.githubusercontent.com/linux-rdma/rdma-core/master/ (files named) | raw source and man-page text | Every call in the control ledger (open device, alloc PD, create CQ, create QP, register MR including `ibv_reg_dmabuf_mr`, three `ibv_modify_qp`, the five teardown calls) is one command to the kernel. The INIT, RTR, RTS sequence is in the `ibv_modify_qp` manual page. But `cma.c` shows the RDMA connection manager making kernel writes of its own, so the connect step's "here through the RDMA connection manager ... Three calls per server" undercounted on its own terms. The step now says the exchange may use the connection manager or a socket and that its kernel calls are outside the count. The ledger numbers (8, 10, 16, 26) are unchanged and are a count of verbs calls. |
| NVIDIA ConnectX-8 firmware release notes | confirmed, updated | https://networking-docs.nvidia.com/connectx8fwrn (redirects to /40.51.1002), /40.50.1002, /40.49.1014 | raw HTML text | Current release 40.51.1002 (November 2026); 40.50.1002 (August 2026); 40.49.1014 (June 2026 GA). The twin said "through February 2026". |
| NVIDIA ConnectX-9 firmware release notes | confirmed, updated | https://networking-docs.nvidia.com/connectx9fwrn (redirects to /82.50.1300), /82.50.1002/changes-and-new-feature-history | raw HTML text | "This is the initial firmware release for the NVIDIA ConnectX-9 SuperNIC. ConnectX-9 provides the same feature set as the ConnectX-8 adapter card." under 82.48.1000 (February 2026 GA). Current release 82.50.1300 (November 2026). |
| NVIDIA ConnectX-9 SuperNIC datasheet (4326500, NOV25) | confirmed (new source) | https://resources.nvidia.com/en-us-accelerated-networking-resource-library/connectx-9-supernic-datasheet , PDF at https://dam-cdn.nvd.orangelogic.com/AssetLink/1xajom0f4mf51d306ki5kj3686wi5575.pdf | PDF text | "up to 1.6 terabits per second (Tb/s) of throughput to NVIDIA Rubin GPUs"; total bandwidth 800 Gb/s per device; Ethernet port speeds up to 800 Gb/s, which ConnectX-8 does not have. Added to the ConnectX-9 catalog entry. |
| NVIDIA newsroom, "NVIDIA Vera Rubin Ramps Into Full Production", May 31, 2026 | confirmed (context only) | https://nvidianews.nvidia.com/news/vera-rubin-full-production-agentic-ai-factory | raw HTML text | "ramping into full production"; "Production shipments of Vera Rubin are set to begin starting this fall." Used for one clause in the ConnectX-9 entry. The release does not name ConnectX-9 in the text read. |
| "NVIDIA ConnectX-8 SuperNIC Product Specifications" (power and thermal) | still unavailable | behind NVOnline, per the user manual | not read | No wattage is quoted anywhere in the twin. |
| Reseller listings (FS, CCNY, OWL360) | dropped | not re-read | — | They carried two things: that cards are on sale, now supported by NVIDIA's "full production" statement, and the "integrated PCIe switch" wording, which is NVIDIA's. |

## What changed in the twin

| Where | Before | After |
|---|---|---|
| `catalog.py`, additional lanes | "Resellers describe this as an integrated PCIe switch; that wording is theirs." | NVIDIA's developer article is quoted for 48 lanes and the integrated switch; the manual's 32-lane Socket Direct split and the downstream-port option are added; the earlier misattribution is stated. |
| `catalog.py`, registration limits | "counts against the process's locked-memory limit" | host pages count against that limit; GPU memory is bounded by what the GPU exposes over PCIe. |
| `catalog.py`, GPUDirect through dma-buf | no registration-time statement | NVIDIA's "taking up to milliseconds", the BAR limit, and that 1.5 s is the twin's. |
| `catalog.py`, MPI over UCX | "(read from a partly legible copy of the datasheet)" | the four MPI accelerations, from NVIDIA's own copy. |
| `catalog.py`, OCP 3.0 and on-board | "NVIDIA also documents an OCP 3.0 card" | the datasheet lists it and a dual mezzanine; the user manual covers the PCIe cards only. |
| `catalog.py`, Ethernet with RoCE | 400 GbE per port | same, with the datasheet's one-port-800 for InfiniBand only. |
| `catalog.py`, ConnectX-8 generation | firmware "through 2025 and 2026" | NVIDIA's May 2025 "full production" statement; 40.51.1002 current in November 2026. |
| `catalog.py`, ConnectX-9 generation | product page and February 2026 release notes | adds the datasheet's 800 Gb/s per port on Ethernet, releases through 82.50.1300, Vera Rubin ramping. |
| `anatomy.py`, PCIe region | root sharing "depends on the server" | NVIDIA's same-root-complex limitation. |
| `anatomy.py`, stats | "datasheet lists up to 48 lanes" | 48 lanes and the integrated switch as NVIDIA's; a new stat for NVIDIA's pinning-cost statement. |
| `anatomy.py`, sources | 8, one a reseller mirror | 16, all NVIDIA, kernel or rdma-core addresses. |
| `engine.py`, register step (plain, standard, technical) | 1.5 s illustrative; locked-memory limit; `RLIMIT_MEMLOCK` | 1.5 s is the twin's against NVIDIA's "up to milliseconds"; the limit is for host pages; BAR bound, 64 GB assumed to fit. |
| `engine.py`, connect step (standard, technical) | "here through the RDMA connection manager"; "(rdma_cm here)" | connection manager or a socket; its kernel calls are not in the count. |
| `tour.py`, `pinning-is-the-price` and `paid-once-used-again` (standard) | — | whose figure 1.5 s is; NVIDIA's "lazy unpinning". |
| `tests/test_anatomy.py` | required one source labelled "search excerpt" | requires the datasheet at NVIDIA's address and no mirror or search-excerpt label; new test for the root-complex attribution. |

## Sentences no source supports

- **"Resellers describe this as an integrated PCIe switch; that wording is
  theirs."** (catalog, and the README's "reseller wording".) Misattributed.
  The wording is NVIDIA's, in its developer article of May 18, 2025.
  Corrected.
- **"Pinned memory is counted against the process's locked-memory limit"**
  and **"Pinned pages count against RLIMIT_MEMLOCK"**, said of the 64 GB of
  GPU memory in the register step, and the registration category's limits
  line. The kernel documentation says this of host pages pinned with
  `get_user_pages()`. The kernel's dma-buf registration path does no such
  accounting. Misapplied; corrected.
- **"here through the RDMA connection manager ... Three calls per server"**
  (connect step). Not a quotation, but internally unsupported: rdma-core
  shows the connection manager making several kernel writes of its own.
  Corrected by saying what the count covers.
- **"Whether the GPU and the adapter must share a PCIe root ... depends on
  the server."** NVIDIA's guide states it as the main limitation. Corrected.
- **"Registration time for GPU memory ... None is quoted"** as unpublished
  (README). NVIDIA publishes "up to milliseconds" per pin. Corrected; the
  1,500 ms stays, labelled as the twin's.
- **"NVIDIA also documents an OCP 3.0 card"** was supported, but only by the
  datasheet revision of September 2025; the mirror revision the first build
  read does not list it, so the first build's basis for the sentence is
  unknown. Now attributed to the datasheet.

No quoted phrase attributed to NVIDIA or to the kernel documentation was
found to be absent from its source. The quoted figures ("10X", "1.6x",
"up to 48 lanes", "16 million I/O channels") are verbatim.

## Still the twin's own reading, or unverified

- The 1,500 ms registration time, and with it the claims that registration
  is the longest stage and takes longer than the 640 ms transfer. NVIDIA's
  one published statement ("up to milliseconds", no region size) does not
  support a figure of that size for GPU memory. No sourced figure for a
  64 GB region was found, so nothing was substituted. (Settled on
  5 December 2026: the trace now uses 8 ms inside the bound, and both
  claims are gone. See "Trace decision, 5 December 2026" below.)
- That 64 GB of a GPU's memory can be pinned at once (BAR size for current
  data center GPUs was not looked up in a primary source).
- The 4-writes, 2-system-calls socket path model, the 10 GB/s host copy
  rate, completion by polling, the second small `SEND`.
- The number of kernel calls the address exchange makes. It is stated as
  uncounted, not estimated.
- What "16 million I/O channels" and "1 GB messages" mean precisely. The
  datasheet lists them without definition and the twin does not interpret
  them.
- ConnectX-9 hardware availability as a card. Firmware has been GA since
  February 2026 and the platform it belongs to was ramping in May 2026; no
  NVIDIA statement that ConnectX-9 cards are shipping in volume was read.
- Card power draw (document behind NVOnline).

## Trace decision, 5 December 2026 (DCI-020)

| Twin | Verdict | Source | Date | Decided by |
|---|---|---|---|---|
| `NvidiaConnectX8` | **Rebuild** | NVIDIA GPUDirect RDMA guide, release 13.5, sections 3.1, 3.2 and 3.5, https://docs.nvidia.com/cuda/gpudirect-rdma/index.html | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

The row belongs to the table in
[`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md); the
machine-readable copy is `trace_decision.json`, and
`backend/tests/test_trace_decision.py` holds the trace to it.

The guide was fetched again today with `curl`, stripped to text locally and
read directly. It still says, in section 3.1: "Pinning GPU device memory in
BAR is an expensive operation, taking up to milliseconds. Therefore the
application should be designed in a way to minimize that overhead." It goes
on: "lazily unpinning memory is key to a high performance RDMA
implementation", and section 3.2 describes the registration cache ("or
pin-down cache") that middleware keeps for the same reason. Section 3.5:
"The maximum BAR size available for GPUDirect RDMA differs from GPU to GPU.
For example, currently the smallest available BAR size on Kepler class GPUs
is 256 MB"; "On some Tesla-class GPUs a large BAR feature is enabled, e.g.
BAR1 size is set to 16GB or larger". No figure, no region size and no
current GPU is named anywhere in it.

What moved in the trace:

| Item | Before | After |
|---|---|---|
| `REGISTER_MS` (register step's own time) | 1,500 ms | 8 ms |
| `SETUP_MS`, `arithmetic.setupMs` | 1,600 ms | 108 ms |
| `elapsedMs` at register / connect / armed | 1,540 / 1,600 / 1,601 | 48 / 108 / 109 |
| `elapsedMs` at half / all delivered / complete | 1,921 / 2,241 / 2,242 | 429 / 749 / 750 |
| `elapsedMs` at reuse / teardown | 2,882 / 3,182 | 1,390 / 1,690 |
| Register step `cycleCost` | 6 (unique longest) | 1 |
| Unique longest stage | `register` | `reuse` (640 ms, `cycleCost` 3, unchanged) |
| RDMA total for the first tensor, setup included | 2.24 s against the socket's 6.4 s | 0.75 s against 6.4 s |
| Payload below which the socket path finishes first | about 17.8 GB (test used 8 GB) | about 1.2 GB (test uses 1 GB and 2 GB) |

Unchanged: phase order, step count (10), every counter (0 and 0; 4 and 2;
8, 10, 16, 26 kernel calls; 64 and 128 GB), the 640 ms transfer, the
6,400 ms socket figure, the 40 ms open, 60 ms connect and 300 ms teardown,
the `registration-fails` scenario trace (it never used `REGISTER_MS`; its
refusal takes its own illustrative 5 ms), every tour step id and cursor.

Why 8 ms: the bound read literally is single-digit milliseconds, and the
twin takes its upper end so the stage costs as much as the source allows.
It is the twin's choice, not a measurement, and is labelled so wherever it
appears. The reasoning is in the README.

What no longer holds, stated plainly. The signature claim
(`kernel-leaves-the-data-path`: zero host-memory copies and zero kernel
crossings per message) never depended on the figure and holds. The
secondary claim did not survive: registration is not the longest stage and
setup does not outlast the transfer. The tour beat `pinning-is-the-price`
no longer argues from time. It now says what the guide supports: pinning
is the expensive control-path operation, paid per call and not per byte,
and paying it per message would put the kernel back on the path.
`paid-once-used-again` and the `reuse` step now rest on the kernel-call
counter staying at 16 and on NVIDIA's "lazy unpinning", not on a
second-and-a-half saved. A small imbalance remains and is disclosed: the
unsourced 40 ms open and 60 ms connect are now larger than the registration
NVIDIA singles out as expensive. They were left alone because nothing read
gives a figure for either, and tuning them to restore the old shape would
be inventing support for it.

The 64 GB single region is kept as a labelled assumption. Section 3.5
supports "16GB or larger" on some GPUs and nothing more specific.

Checks run on 2026-12-05 are in the agent's report for DCI-020.

## PCIe path, 2026-12-12 (TI-066)

- NVIDIA user manual, PCIe Auxiliary Card Kit and Specifications, re-read with
  `curl`: the second link is PCIe x16 Gen5; Socket Direct splits 32 lanes into
  two x16 buses that can function as separate x16 cards. The kit page's
  part-number table says "Gen6x16" for the additional connection while its
  package contents say Gen5. The twin models Gen5.
- The manual does not say whether one GPU's traffic can use both links. That a
  single queue pair uses one is the twin's reading and is labelled so.
- D. Das Sharma (PCI-SIG board), OFA 2022, PDF read with `mutool`: 32 GT/s
  128b/130b; 64 GT/s with 256-byte FLITs, 236 bytes of them for TLPs. The PCIe
  base specification itself was not read.
- Packet header sizes are estimates. No GPU's link generation is stated.
