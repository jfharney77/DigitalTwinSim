# DellPowerEdgeR7725 — memory outside the DIMM slots

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge R7725**: a 2U two-socket server on AMD EPYC 9005 (up to 192 cores
and 500 W per socket), with twelve DDR5 memory channels per socket at one DIMM
per channel, so 24 RDIMM slots and a 6 TB maximum; up to 40 E3.S Gen5 NVMe
drives; up to eight PCIe Gen5 slots; iDRAC10. Announced October 2024 and
shipping.

The one idea: **memory outside the 24 slots.** With up to 384 cores sharing 24
slots, DIMM slots are what runs out. Dell's **CXL Memory Expansion Add-In
Card** is a CXL 2.0 Type 3 (memory-only) device: a full-height, half-length
PCIe card with four RDIMMs behind a CXL controller. Described to the operating
system as a separate range, its memory comes up as a NUMA node with no
processors, and applications use it unchanged. It is slower (every access
crosses the link), so the OS tiers: hot pages stay in DIMMs, cold pages move
out. **Placement decides speed, not fit** — the same shape of trade as
`DellProMaxGB300/`'s HBM versus LPDDR5X.

Hero counters: `applicationChanges` (exists to be 0, constrained in the
model) and `swappedToDiskGb` (0, computed by `place()`); `memoryOnlineGb`
passes the 6,144 GB slot ceiling to 8,192 GB exactly at CXL enumeration.

**Departure from the assignment, forced by research.** The brief put CXL
modules in E3.S drive bays. Dell's R7725 documents do not: CXL on this server
is the add-in card in a PCIe riser slot, and the E3.S bays are described as
NVMe only. The twin draws the cards in the riser column and says so. The idea
itself survives, sharpened: Dell's larger supported build (24 x 256 GB plus
four cards of 4 x 128 GB) is 8,192 GB, which is more than the DIMM slots can
hold at all.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ServerView,AnatomyPage,BandwidthPanel,
           CatalogPage,UseCasePage,MemoryControls,MemoryCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8067 background, frontend :5240
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8067`. Trace endpoint is
  `GET /api/memory` returning `MemoryResponse`. Pages: `/` (trace), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` /
  `#step=N` deep links.

Phases: `off → power → post → enumerate → boot → fill → spill → tier → steady`.

Key invariants (enforced in `backend/tests/`):

- **No application change** — `applicationChanges` is 0 on every step.
- **Memory online passes the slot ceiling exactly at CXL enumeration** — 0
  until POST, 6,144 GB (24 x 256 GB, every slot full) after it, 8,192 GB from
  the step on which the CXL cards first light.
- **One extra NUMA node, with no processors** — `numaNodes` is 3 and
  `cpulessNodes` is 1 from boot, and both are checked against the map (the
  number of bands, and the number of bands covering no processor).
- **The DIMMs fill first** — nothing is resident in CXL memory while a DIMM
  page is free.
- **The workload is larger than the DIMMs and resident anyway** — 7,200 GB
  (illustrative) as 6,000 GB + 1,200 GB, which is what `place()` computes.
- **Nothing is swapped, and without CXL something would be** —
  `swappedToDiskGb` is recomputed from the placement on every step; the same
  function with no CXL capacity puts 1,200 GB on a swap device.
- **Tiering changes which pages, not how many** — the split is identical at
  spill, tier and steady; `hotInCxlGb` goes from the load-order share (400 GB)
  to 0; `migratedGb` is twice that and moves only in the tier phase.
- **Placement decides speed, not fit** — `cxlAccessPercent` and
  `meanAccessNs` are recomputed from the placement: 16.7% and 133 ns after the
  spill, 2.5% and 105 ns after tiering, 300 ns if everything sat behind the
  link.
- **The CXL tier has less bandwidth by link arithmetic** — one DDR5-6400
  channel outruns one card's x8 link, and 24 channels outrun four cards.
- **Tiering is the longest stage** (unique max `cycleCost`) — the honest cost:
  the kernel has to observe page heat before it can sort, and promotion is
  rate-limited.
- **CXL pages are always reached across the link**; CXL is dark until
  firmware enumerates it; fans turn whenever a processor is awake; power
  stays under one supply of the pair.
- **Geometry carries the lesson** — each DIMM bank sits directly on its own
  processor with nothing between; the CXL cards lie outside the DIMM field,
  behind the link strip, in the riser column; exactly one NUMA band covers no
  processor and it is the one over the cards; memory areas are drawn in
  proportion to capacity.

The signature tour step is `memory-outside-the-slots` (trace cursor 3, the
enumeration step). The longest stage has its own beat,
`sorting-hot-from-cold`.

## Sourced, illustrative, the twin's reading, unpublished

**Sourced (URLs below, all opened):** 2U, two EPYC 9005, up to 192 cores and
500 W per socket; 12 channels per socket, 24 RDIMM slots, 6 TB, up to
6,400 MT/s; DIMM sizes to 256 GB; drive bay options including 40 E3.S; eight
PCIe Gen5 slots, two OCP NIC 3.0 positions; PSU ratings 800–3,200 W; up to six
fans, optional DLC; iDRAC10; CXL 2.0 Type 3 only; the add-in card's form
factor and four RDIMM slots; the two supported builds (24 x 96 GB + 2 cards of
4 x 96 GB = 3,072 GB; 24 x 256 GB + 4 cards of 4 x 128 GB = 8,192 GB) and
their rules (native slots fully populated, four DIMMs per card, at most two
cards per processor, 256 GB not thermally supported on the card); the cards'
4,400 MT/s running speed; firmware's two presentation modes; Dell's "idle CXL
latency is up to 300 ns"; Linux's demotion switch, memory-tiering NUMA
balancing mode and promotion rate limit; CXL memory as a CPU-less NUMA node
and the ~100 ns DRAM figure (TPP paper).

**Illustrative:** the 7,200 GB workload, its 2,400 GB hot set and 90% access
share, the 144 GB OS reservation, every wattage and timing, the choice of
2,400 W supplies, and the latency model itself (a two-point mix of 100 ns and
300 ns; 300 ns is Dell's upper bound for idle latency, not a measurement of
this card under load).

**The twin's reading, not documented Dell behaviour:** the Linux tiering
sequence on this card (it follows the kernel documentation; Dell publishes no
tiering procedure, and its guide lists CXL features with partial support in
Ubuntu 24.04); that the trace uses the separate (special-purpose) presentation
mode; that spilled pages are as hot as the workload on average; the bandwidth
ceilings (DDR5-6400 channel arithmetic against about 4 GB/s per PCIe Gen5
lane).

**Unpublished or unverified:** the card's PCIe generation and controller
(Gen5 is assumed, the generous case); which mixes of GPUs and CXL cards Dell
supports; the R7715's CXL builds; EPYC 9005 facts are taken from Dell's
documents because no amd.com page could be opened. Launch date: SiliconANGLE's
October 2024 announcement coverage was opened; "available November 2024" was
seen only in search snippets, and the spec sheet's footnote reads "November,
2025". Dell's two CXL documents disagree: the card's user guide shows only the
3,072 GB build, the newer technical guide (Rev. A05) adds the 8,192 GB build
the twin draws.

## Sources (opened)

- KIOXIA CM7-R E3.S product page (ready and active power, operating range; its table does not map values to capacities) — https://americas.kioxia.com/en-ca/business/ssd/enterprise-ssd/cm7-r-e3s.html
- Dell, R7725 spec sheet — https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r7725-spec-sheet.pdf
- Dell, R7725 Technical Guide Rev. A05 — https://www.delltechnologies.com/asset/en-in/products/servers/technical-support/poweredge-r7725-technical-guide.pdf
- Dell, CXL Memory Expansion Add-In Card User's Guide, introduction — https://www.dell.com/support/manuals/en-us/poweredge-r7725/cxl_user_guide_amd/Introduction?guid=guid-f82c7eb5-7b85-4923-b237-276503cc7262&lang=en-us
- Dell, CXL card guide, server hardware configuration — https://www.dell.com/support/manuals/en-us/poweredge-r7725/cxl_user_guide_amd/server-hardware-configuration?guid=guid-2ac37950-69db-4267-9d59-4ad2b7c8955f&lang=en-us
- Dell, CXL card guide, Ubuntu 24.04.01 features (README only) — https://www.dell.com/support/manuals/en-us/poweredge-r7725/cxl_user_guide_amd/ubuntu-240401-features?guid=guid-cac00baa-64ba-46c1-9165-0e6fa66c24bf&lang=en-us
- Dell, PowerEdge memory page — https://www.dell.com/en-us/work/lp/hmc-poweredge-memory
- StorageReview, R7725 review — https://www.storagereview.com/review/dell-poweredge-r7725-review-the-swiss-army-knife-of-ai-compute-and-nvme-storage
- ITPro, R7725 review (fetch was truncated) — https://www.itpro.com/infrastructure/servers-and-storage/dell-poweredge-r7725-review-a-mighty-amd-rack-server-with-an-astonishing-core-density
- SiliconANGLE, October 2024 announcement (README only) — https://siliconangle.com/2024/10/10/dell-introduces-amd-based-ai-servers-tightens-hugging-face-ties/
- Linux kernel docs: CXL device types, early boot, DAX driver, reclaim — https://docs.kernel.org/driver-api/cxl/devices/device-types.html , https://docs.kernel.org/driver-api/cxl/linux/early-boot.html , https://docs.kernel.org/driver-api/cxl/linux/dax-driver.html , https://docs.kernel.org/driver-api/cxl/allocation/reclaim.html
- Linux kernel ABI, demotion_enabled — https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-kernel-mm-numa
- Linux kernel docs, kernel.numa_balancing — https://docs.kernel.org/admin-guide/sysctl/kernel.html
- Maruf et al., TPP — https://arxiv.org/abs/2206.02878
- Sun et al., Demystifying CXL Memory — https://arxiv.org/abs/2303.15375

## Leads not opened (unverified, not cited in the app)

- AMD EPYC 9005 series and EPYC 9965 pages on amd.com (timed out); AMD's EPYC
  9005 architecture overview PDF (returned an empty shell).
- Dell R7725 Installation and Service Manual; the older (March 2025) variant
  of the CXL card user's guide; two topics of the current guide that returned
  "Data is not available".
- CXL Consortium: only the "about" page was opened and it does not define
  Type 3, so no Consortium page is cited.
- Micron CZ120 and Samsung CMM-D E3.S module pages were opened in research
  (via StorageReview and Samsung) but are not cited: they are not R7725
  options.

Cross-references: `DellProMaxGB300/` (the same placement-decides-speed trade
between two memory pools), `DellPowerEdgeR770/` (the Intel 2U sibling of this
generation), `DellPowerEdgeR760Thermal/` (what 2U of this density costs in
heat), `DellIDRAC/` (the controller that wakes first), `GPU/` (memory-bound
regimes as a roofline).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.

## Latency or bandwidth (TI-112)

The trace page asks what the program is limited by. "Latency" is the view above. "Bandwidth" (`#limit=bandwidth`) draws the `bandwidthCurve` block of `GET /api/memory`: the ceiling `min(dimm/(1-share), cxl/share)` against the share of traffic on CXL, from `engine.mixed_ceiling()`. From the twin's own peaks (DIMMs 1,228.8 GB/s, four x8 cards 128 GB/s): 768 GB/s after the spill (16.7% on CXL, below DIMMs alone), 1,260 GB/s after tiering (2.5%), 1,357 GB/s at 9.4%. Mean latency at that split is 119 ns against 105 ns after tiering. Linux weighted interleave weights of 24, 24, 5 ask for it. Trace steps are unchanged.

- **A limit of the peak:** reading all 7,200 GB evenly puts at least 16.7% of traffic on CXL (1,200 GB does not fit the DIMMs), so its ceiling stays 768 GB/s. An even scan can sit at the peak only up to about 6,625 GB. The 2.5% point is the 90/10 access mix.
- **Assumed:** PCIe Gen5 x8 at about 4 GB/s a lane, card DRAM not binding, one DRAM pool across both sockets (see the section on two sockets below). Arithmetic peaks, not measurements.
- **Versions:** weighted interleave arrived in Linux 6.9; Dell's card guide lists Ubuntu 24.04.01 and does not mention it; Ubuntu 24.04 shipped kernel 6.8. Whether that distribution backports the policy was not checked.
- **Not modelled:** interleave and tiering running together.
- Sources: https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html , https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-kernel-mm-mempolicy-weighted-interleave , https://kernelnewbies.org/Linux_6.9 , https://ubuntu.com/about/release-cycle

## Drives as a heat source (DCI-178)

`GET /api/memory?scenario=drives-heat-the-processors-25c` (or `-35c`) is the same memory trace with a `thermal` block on every powered step, from `twinkit/nvme_thermal.py`: 40 E3.S drives in front of two 500 W processors, with the fans either raised for whichever part needs more air or held at the processors' need while the drives throttle. UI: `#scenario=drives-heat-the-processors-35c&phase=steady`. Without a scenario the answer is byte for byte what it was. Proofs: `twinkit/spec_nvme_thermal.md`.

- **Sourced:** 40 E3.S bays and 500 W per socket (Dell); 5 W ready power for a KIOXIA CM7-R E3.S.
- **Estimates:** every thermal resistance, airflow share, exponent, temperature limit and fan figure; 20 W of sustained write (the same KIOXIA page lists 21 to 25 W typical active); the watts each step asks of a drive. The same page gives operating ranges topping out at 73 and 76 °C composite and no throttle threshold, so 75 °C is an estimate. Each constant carries its basis in the response.
- **Assumed:** drive throughput proportional to the active power range used.
- **Not read:** Dell's R7725 thermal tables (refused), and no datasheet states WCTEMP or host thermal-management thresholds for these drives. The model does not say the build is supported at either temperature.
- **Not robust:** with every estimate moved by up to 30%, the drives set the fans in 56 to 64% of draws at 20 W a drive.

## Two sockets: DIMM accesses are counted as local (DCI-220, IMP-403)

The latency figure is `twinkit/numa.py` over two tiers, DIMM and CXL. The
server has two sockets, and the twin counts every DIMM access as local, at
100 ns. That is the case it tells: memory is placed on first touch, so a
program whose threads stay where they started fills and reads its own
socket's DIMMs.

It is the good case. A program that interleaves its memory over both sockets
sends half of its DIMM accesses across the link. With the R960's illustrative
ratio of 1.7 that makes the DIMM tier 135 ns, `spill` 162.5 ns and `tier`
139.1 ns, against the 133 and 105 ns served. The lesson is the same either
way: bringing the hot pages back from CXL is what lowers the mean.
`backend/tests/test_numa_question.py` holds both sets of figures.
