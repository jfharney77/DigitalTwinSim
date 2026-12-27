# DellPowerEdgeXE9780

A digital twin of the Dell PowerEdge XE9780: an air-cooled server, 439.5 mm
tall (a 10U rack space), with two Intel Xeon 6 processors and an NVIDIA HGX
B300 baseboard carrying eight Blackwell Ultra GPUs. The XE9780L is its 3 OU
liquid-cooled sibling for IR7000-class racks.

Dell announced both on May 19, 2025, with the air-cooled models due in the
second half of 2025. Dell's product page lists the XE9780 as a contact-sales
product. This twin did not find a source confirming ship dates, and says so.

## The one idea

The network has moved onto the GPU board.

In the `DellPowerEdgeXE9680/` twin, every GPU reaches the scale-out fabric
through a separate NIC card in a PCIe slot. On HGX B300, NVIDIA integrates
eight ConnectX-8 SuperNICs onto the GPU baseboard, one per GPU, and Dell's
specification lists eight embedded OSFP cages as the default on a B300 build.
The scale-out ports come out of the GPU tray, and no PCIe slot is spent on
GPU networking.

Hero counter: `pcieSlotsUsedForGpuNetworking`, which exists to be 0, beside
`gpuFabricPortsUp`, which goes 0 to 8. The zero is computed:
`engine.slots_on_gpu_fabric_paths()` follows the anatomy's wiring from each
GPU to its port and counts the PCIe slot regions on the way.

Dell's own slot counts show the move: up to 12 card slots on a B200 build of
this chassis (8 at 75 W, 4 at 150 W) and 4 on a B300 build. Eight slots
fewer, eight ports on board.

The honest costs: the NIC is no longer a choice, the port count is fixed at
eight, and a NIC fault is a GPU-tray service event. The trace puts its
longest stage on the tray's bring-up, where GPUs and SuperNICs wake as one
board.

Secondary lesson: this is air cooling near its limit. Fifteen GPU fans and
five CPU fans cool eight 1,100 W GPUs; the GPU fans run before the GPUs draw
power, and fans are a stated share of the server's draw.

## Run, test, build

```
./DellPowerEdgeXE9780/scripts/start_all.sh     # backend :8066, frontend :5239
./DellPowerEdgeXE9780/scripts/stop_all.sh
cd DellPowerEdgeXE9780/backend && . .venv/bin/activate && python -m pytest -q
cd DellPowerEdgeXE9780/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8066`. The trace is
`GET /api/poweron`. Pages: `/` (power-on), `#anatomy`, `#components`,
`#usecases`, `#tour`. Deep links: `#phase=<name>`, `#step=N`,
`#scenario=port-down` (with `&step=N` or `&phase=<name>`), `#tour/<stepId>`.

## Trace

Phases: `off → standby → post → airflow → gpuinit → nvlink → ports → ready`.

`PowerOnState` carries `powerWatts`, `fanWatts`, `fanPercent`, `hbmGbOnline`
(0 then 2,160), `gpusInDomain` (0 or 8), `gpuFabricPortsUp` (0 or 8) and
`pcieSlotsUsedForGpuNetworking` (0).

## Failure scenario: one port down

`GET /api/poweron?scenario=port-down` (listed by `GET /api/scenarios`):
`ready -> link-lost -> aborted -> rerouted -> resplit -> repaired`. GPU 5's
port fails on a working server.

- `crossTimeFactor` is the load on the busiest port in healthy shares, from
  `engine.cross_time_factor(ports_up, split)`: 2.0 with the old shares handed
  whole to GPU 6's port, 8/7 (1.14) re-cut evenly over seven. A bandwidth
  bound: it ignores latency and the NVLink hop.
- `aborted`: NVIDIA's NCCL user guide calls a network failure fatal for a
  communicator, which has to be aborted and created again.
- Which of the two splits a new communicator uses with seven NICs for eight
  GPUs was not found. Both are arithmetic cases, not library behaviour.
- Repair rows: a cable or optic is external; a SuperNIC is on the GPU sled.
  Only the service manual's table of contents was read: it lists a GPU sled
  procedure and none for a SuperNIC.
- A card-based server loses a port the same way. The difference shown is only
  that no spare slot NIC sits on a GPU's road.
- Power, fans and clock are not modelled during the fault; the steps show
  order, not duration.

## One dead SuperNIC: run degraded or repair now (DCI-344)

`backend/app/nicfault.py` (pure) prices three choices in job-hours when one
SuperNIC dies: run on seven ports until the next window, restart on a spare
node, or stop for a tray swap. `GET /api/nic-fault` serves the worked table
and each GPU's reroute; `POST /api/nic-fault` (`phi`, `overlap`, `split`,
`windowH`, `restartH`, `trayH`, `abortH`, `spare`) answers the panel shown
beside the counters on `#scenario=port-down`. The power-on trace and the
port-down trace are unchanged.

Model: compute `c` and cross-server communication `m` per step,
`phi = m / (c + m)`. The busiest live port carries `k` shares, from
`engine.cross_time_factor(7, split)`: 2 (fixed) or 8/7 (even).

```
no overlap:    slowdown = (c + k m) / (c + m)
full overlap:  slowdown = max(c, k m) / max(c, m)
loss rate l = 1 - 1/slowdown
degrade a + W l    spare r    tray swap R + r
```

| `phi` | Lost, no overlap | Spare pays off after | Tray swap pays off after |
|---|---|---|---|
| 0.10 | 9.1% | 5.5 h | 49.5 h |
| 0.20 | 16.7% | 3.0 h | 27.0 h |
| 0.25 | 20.0% | 2.5 h | 22.5 h |
| 0.30 | 23.1% | 2.2 h | 19.5 h |

(`r` = 0.5 h, `R` = 4 h, `a` = 0, fixed split.) With full overlap nothing is
lost until `phi` passes 1/3 (7/15 on an even split). Past `phi` = 0.414 the
overlapped job loses the larger fraction, because its healthy step was
shorter to begin with.

- Every input is a reader setting. None is Dell's or NVIDIA's figure.
- `abortH` is this twin's addition to the catalog item. NCCL's guide (read
  2026-12-19) says a network failure is fatal for a communicator, which is
  aborted and created again. A framework that rebuilds only by restarting
  from a checkpoint pays `a = r`, and then a spare node always wins.
- PXN (sending through another GPU's NIC over NVLink) is in NCCL's guide and
  on by default. How the payload is split over seven NICs is not.
- Dell's XE9780 and XE9680 service manuals returned HTTP 403, so the tray
  swap time is an estimate and no XE9680 slot-NIC figure is shown.

## Invariants

Engine (`backend/tests/test_engine.py`):

- No PCIe slot carries GPU networking on any step. The count is recomputed in
  the test by graph reachability over the anatomy's `fabric` links, and must
  equal both the engine's helper and every state's counter.
- The claim can fail: rewiring one GPU's NIC through a slot makes the same
  computation return 1, and a broken path raises an error.
- Every GPU's path out is exactly GPU, its own SuperNIC, its own OSFP cage.
- The slots that went away equal the ports that moved on board
  (12 − 4 = 8), and the map draws 4 slots, fewer than the GPUs.
- `gpuFabricPortsUp` is 0 before the `ports` phase and 8 from then on; that
  step lights every SuperNIC and port and no slot. No step lights a slot.
- The SuperNICs first light in the same step as the GPUs (`gpuinit`): one
  board, one bring-up.
- Tray bring-up holds the unique maximum `cycleCost`.
- Fans draw power before any GPU does; from the first GPU step on, every fan
  region is lit and fan watts are nonzero.
- Fan watts are inside the total, never fall, and are 10–20% of the draw at
  full load; what remains still covers 8 × 1,100 W.
- Power is monotonic with its largest jump at `gpuinit`, and the peak stays
  under six 3,200 W supplies (19.2 kW).
- HBM comes online at `gpuinit` as 8 × 270 GB.
- The NVLink domain is atomic (0 or 8) and precedes the ports.
- The host boots before the fans are proven, which precedes the tray.
- Per-GPU regions light in lockstep. The wire keys are pinned by name.
- Shared: phase order, determinism, engine purity (`twinkit.testing`).

Anatomy (`backend/tests/test_anatomy.py`):

- Every SuperNIC and OSFP cage lies inside the band the GPUs occupy.
- No host part and no slot is in that band; the host band is strictly above.
- Along the tray: GPUs, NVLink switches, SuperNICs, ports, with each GPU's
  SuperNIC and port in one row and the ports at the tray's edge.
- The 24 links are complete and every end is a baseboard part.
- Four identical slots, eight ports.
- The three GPU fan banks span the full height of the tray and sit left of
  every GPU.
- The GPU field out-draws every other kind; two equal power banks sit below
  everything; `kinds == EXPECTED_KINDS`.

Tour (`backend/tests/test_tour.py`): signature step
`network-on-the-gpu-board`, whose `trace_cursor` is the `ports` step with the
label "Eight on-board ports train: the network leaves from the GPU board".

## What is sourced, illustrative, unpublished

Sourced, with the URL in the anatomy's `sources` (all five were opened):

- Dell XE9780 product page: 439.5 mm high, up to 156 kg; two Xeon 6 with up
  to 86 cores; 8× HGX B300 NVL8 at 270 GB and 1,100 W, or 8× HGX B200 at
  180 GB and 1,000 W; "Embedded OSFP: B300: 8 x CX8 OSFP (default)"; PCIe
  slots 4 (B300) or up to 12 (B200); one OCP 3.0; 15 hot-swap GPU fans and 5
  cold-swap CPU fans; 12× 3,200 W Titanium supplies; 32 DDR5 RDIMM, 4 TB;
  16 E3.S or 10 U.2 NVMe; BOSS-N1; iDRAC10.
- Dell XE9780L product page: 3 OU, 140.5 mm, 92.6 kg; liquid-cooled CPUs,
  GPUs and NVLink switches; 4 + 8 fans; 33 kW power shelf of six 5,500 W
  supplies.
- Dell press release, May 19, 2025: the announcement, availability wording,
  and "up to 256 Blackwell Ultra GPUs per Dell IR7000 rack".
- NVIDIA HGX AI Factory reference architecture: ConnectX-8 "integrated onto
  the NVIDIA HGX B300 baseboard", 1:1 with GPUs, up to 800 Gb/s each;
  BlueField-3 recommendation; host core and memory minimums.
- NVIDIA HGX page: 2.1 TB total memory, NVLink 5 at 1.8 TB/s per GPU and
  14.4 TB/s total.

The B300 memory figure disagrees between sources. This twin uses Dell's
270 GB per GPU (2,160 GB), which matches NVIDIA's 2.1 TB. NVIDIA's reference
architecture says 288 GB per GPU (2,304 GB). The copy states both.

"10U" does not appear on Dell's page, which gives 439.5 mm. That height is a
10U rack space, and reseller listings use the term.

Illustrative (labelled in the copy):

- Whole-server watts at every step, fan watts, fan duty, and all timings.
  Dell publishes fan counts, not fan power. The 12% fan share at full load
  is this twin's number.
- Use-case sizing and outcomes. The three use cases are representative, not
  customer stories.

The twin's own reading (labelled in the copy):

- The `airflow` step: iDRAC proving the GPU fans before releasing the tray.
  Sensible, but not a documented Dell interlock.
- `nvlink` before `ports` is a drawing of inside first, outside second.
- Reading the B200 build's eight 75 W slots as the per-GPU NIC slots. Dell
  gives the counts, not the purpose.
- The six-plus-six split of the power supplies. Dell says "hot swap
  redundant"; the split comes from reseller listings that were not opened.
- "One board to service": that a SuperNIC fault means pulling the GPU tray
  follows from the integration, but no service manual was opened.

Unpublished in what this twin opened:

- Where each part sits inside the chassis, and which face the OSFP cages
  open on. The map is logical, in three bands, and says so.
- Which link speeds and protocols (Ethernet, InfiniBand) Dell qualifies on
  the embedded ports. 800 Gb/s is NVIDIA's ceiling for the SuperNIC.
- Whether Dell offers BlueField-3 on this server.
- Ship dates.

Leads not opened, so not listed as sources:

- iThome review, `ithome.com.tw/review/173530` (returned HTTP 403).
- Reseller listings: `expresscomputersystems.com` (HTTP 429),
  `itcreations.com`, `networkdevicesinc.com`.
- Dell's XE9780 technical guide (HTTP 403) and the procedure pages of the
  installation and service manual (only its table of contents was read).
- StorageReview and ServeTheHome coverage.
- Ubuntu certification entry `ubuntu.com/certified/202602-38416`.

## Cross-references

`DellPowerEdgeXE9680/` (the per-GPU NIC cards this twin moves on board, and
the NVLink boundary), `DellPowerEdgeXE9785L/` (the switchless AMD
counterpart), `DellIR7000/` and `PhysicsCDU/` (what the XE9780L plugs into),
`DellPowerEdgeR760Thermal/` (fan power as physics), `DellIDRAC/`,
`DellPowerSwitchSN6000/` and `DellQuantumX800/` (where the eight ports go).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
