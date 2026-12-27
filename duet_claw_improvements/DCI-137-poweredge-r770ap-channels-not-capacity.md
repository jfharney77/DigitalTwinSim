# DCI-137 PowerEdge R770AP twin: twelve memory channels a socket at one DIMM each, so the "Advanced Performance" box buys bandwidth per socket while bandwidth per core stays where the R770 left it

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The **Dell PowerEdge R770AP** is the 2U, two-socket sibling of the R770
built on Intel's Xeon 6 6900-series P-core processors. Dell sells it today
(dell.com US product page, `shop/ipovw/poweredge-r770ap`, read 2026-12-09,
with "Contact Sales" and no configurator price). Neither branch models it:
`R770AP` appears only in `DellPERC13/backend/app/catalog.py`, as a server
the PERC13 supports.

Dell's own figures for it (product page and spec sheet, both read
2026-12-09):

| Item | R770AP (Dell) |
|---|---|
| Processors | Two Intel Xeon 6 6900-series P-core, "up to 128 cores" |
| Memory | 24 DDR5 DIMM slots, RDIMM only, up to 6400 MT/s, 3 TB max |
| Storage | up to 16 × 2.5-inch Gen5 NVMe (245.76 TB) or 32 × E3.S Gen5 NVMe (491.52 TB); BOSS-N1 DC-MHS |
| PCIe | up to five x16 Gen5 slots; up to two OCP 3.0 NICs |
| GPU | N/A |
| Cooling | air cooling; up to 6 hot-swap fans |
| PSUs | 1500, 1800, 2400 and 3200 W Titanium (a 277 V / HVDC 3200 W marked not at launch) |
| Size | 2U, 86.8 × 482 × 802.40 mm with bezel |

Intel's page for the top part, the Xeon 6980P (stored copy retrieved
2026-12-08): 128 cores, 2.0 GHz base, 500 W TDP, 504 MB cache, **12 memory
channels**, DDR5 6400 MT/s or **MRDIMM 8800 MT/s**, 96 PCIe lanes.

The twin's one idea: **the AP buys channels, not capacity.** Two sockets
of twelve channels fill all 24 slots at one DIMM per channel, so every slot
is a channel and the capacity ceiling is 24 DIMMs (3 TB). The R770 twin's
own figures are eight channels a socket, 32 slots (two DIMMs per channel)
and up to 86 P-cores. Per socket at 6400 MT/s:

| | Channels | Peak GB/s per socket (channels × 6400 MT/s × 8 B) | Cores | GB/s per core |
|---|---|---|---|---|
| R770 (twin's figures) | 8 | 409.6 | 86 | 4.76 |
| R770AP (Dell's figures) | 12 | 614.4 | 128 | 4.80 |
| R770AP with MRDIMM 8800 (Intel supports it; Dell's sheet does not list it) | 12 | 844.8 | 128 | 6.60 |

So the AP raises bandwidth per socket by 1.5 times and cores by 1.49
times: a memory-bound code gets 1.5 times per socket and almost exactly
the same per core. Per-core bandwidth rises only with a lower-core 6900P
part (the twin reads Intel's part list when it is built; no other part is
quoted here) or with MRDIMMs, which Dell's sheet does not offer. The
counterfactual row is drawn dashed and labelled "not on Dell's spec
sheet", never as a buyable option.

## Motivation

- The catalog's server twins cover thermals (R6725, XR7620), lanes
  (R670), sockets (R960, R7625) and boot (R770). None makes memory
  bandwidth the binding constraint, though it is the reason the AP exists.
- The GPU twin's roofline (DCI-016, Implemented) teaches memory-bound
  against compute-bound on a die; this twin carries the same idea to a
  server buyer's question: "does the AP make my job faster?"
- It answers a common confusion with arithmetic from Dell's and Intel's
  own pages: more channels is not more bandwidth per core when the cores
  grow with the channels.
- 1,000 W of processors in an air-cooled 2U box (two 500 W parts if the
  top SKU is fitted) is a second, honest constraint the twin can state
  without inventing a thermal table: Dell's sheet lists air cooling only.

## Current state

- `DellPowerEdgeR770/`: power-on twin (DC-MHS, DC-SCM, iDRAC10); its
  engine text gives 16 channels, 32 slots, up to 6,400 MT/s, and the
  README gives up to 86 P-cores per processor. No bandwidth model.
- `DellPERC13/backend/app/catalog.py`: names the R770AP in its support
  matrix and its DC-MHS front PERC variant.
- `GPU/` has the roofline (`analyze()`, DCI-016) as the pattern for a
  ridge point.
- No twin on `main` or `add-ai-factory-twins` is named for the R770AP;
  `git grep R770AP` finds only the PERC13 catalog lines.

## Proposed design

Scaffold `DellPowerEdgeR770AP/` from `DellPowerEdgeR770/` (same
`twinkit` layout, DC-MHS anatomy reused and relabelled), and replace the
power-on story with a **memory story**:

- **Phases:** `off → populate → train → stream → scale → mrdimm-ghost`.
  `populate` fills DIMMs channel by channel; `train` is memory training
  (reuse R770's narration); `stream` runs a STREAM-triad-like kernel on
  one socket; `scale` adds cores 8 at a time from 8 to 128; `mrdimm-ghost`
  shows the dashed counterfactual.
- **Model (`app/memory.py`, pure):**
  - `peak_gbps(channels, mts) = channels × mts × 8 / 1000`.
  - `per_core(channels, mts, cores)`.
  - A bandwidth-saturation curve for `scale`: delivered
    `B(n) = min(n × b_core, η × peak)`, with `b_core` the bandwidth one
    core can pull alone and `η` the sustained fraction of peak. Both are
    **estimates** (flagged in `constants.py`), and the lesson that
    survives any value is the knee: cores past `η × peak / b_core` add
    nothing to a memory-bound kernel.
  - A ridge point for the roofline panel: `peak_flops / (η × peak)`,
    where `peak_flops` is an estimate (cores × all-core AVX clock × FLOP
    per cycle) marked as such until Intel's all-core AVX frequency is read.
  - `capacity_tb(dimm_gb)`: 24 × size, with the 3 TB ceiling from Dell.
- **Counters:** `channelsPopulated`, `dimmsPerChannel` (exists to be 1),
  `peakGbpsPerSocket`, `gbpsPerCore`, `deliveredGbps`, `coresActive`,
  `processorWatts` (cores-scaled share of TDP, illustrative), and the hero
  counter `gbpsPerCoreVsR770` (4.80 against 4.76).
- **Anatomy:** two sockets with twelve DIMM slots each drawn as twelve
  lanes to the socket (the AP's look), against the R770's eight lanes of
  two slots (from the R770 twin's figures) as a ghost; five x16 slots; 32
  E3.S bays; six fans. Every stat carries its source; the MRDIMM ghost
  carries "Intel lists MRDIMM 8800 for the 6980P; Dell's R770AP spec
  sheet lists RDIMM only".
- **Tour:** "Every slot is a channel", "The AP's bandwidth is per socket,
  not per core", "Where cores stop helping".

## Implementation steps

1. Re-read the dell.com page and spec sheet live, and the R770AP technical
   guide if Dell publishes one, for: processor TDP limits by fan or
   heatsink option, DIMM speed rules (does 6400 hold at full population,
   any MRDIMM support), and the PCIe and drive figures above.
2. Read Intel's 6900P part list for each part's cores, base and all-core
   AVX clocks and TDP; add only parts Dell's R770AP pages list.
3. Scaffold the twin from `DellPowerEdgeR770/` (ports from `ports.json`),
   write `memory.py` with tests pinning 409.6, 614.4 and 844.8 GB/s and
   4.76 / 4.80 / 6.60 GB/s per core.
4. Write the engine phases, counters and invariants: `dimmsPerChannel ==
   1` at full population; `deliveredGbps <= η × peak`; delivered is
   non-decreasing in cores and flat past the knee; per-core figures equal
   the table.
5. Anatomy, catalog, use cases (in-memory analytics, HPC stencil codes,
   CPU inference), tour; `sources.json` with the three pages; add the
   twin to `crossrefs.json` and `components.json`.
6. Run the shared trace, purity, golden and constants-honesty tests and
   the frontend build.

## Acceptance criteria

- The twin reproduces the per-socket and per-core table exactly from
  `memory.py`.
- `dimmsPerChannel` is 1 and `channelsPopulated` is 24 at full population;
  capacity at 128 GB DIMMs is 3 TB, Dell's ceiling.
- The MRDIMM row is never shown as configurable; its label cites Intel and
  says Dell's sheet does not list it.
- Every estimated constant (`b_core`, `η`, `peak_flops`, per-core watts)
  is flagged and listed in the README's "estimated" table.

## Effort estimate

L (about 1.5 days). A new twin scaffolded from a close sibling; the model
is small arithmetic, but the anatomy, catalog, tour and sourcing work is
the usual full-twin load.

## Risks

- Dell may support MRDIMMs in a later sheet; step 1's live re-read
  decides, and the twin moves the row from ghost to option if so.
- Six fans and 1,000 W of processors in air: Dell publishes no thermal
  restriction on the pages read; if the technical guide has one, model it
  (on DCI-110's restriction type) rather than guess.
- "Up to 128 cores" is Dell's ceiling; the per-core lesson changes with
  the part, so the twin must let the reader pick only Dell-listed parts.

## Sources

- Dell, PowerEdge R770AP product page (US): https://www.dell.com/en-us/shop/ipovw/poweredge-r770ap (read 2026-12-09).
- Dell, PowerEdge R770AP spec sheet: https://www.delltechnologies.com/asset/en-uk/products/servers/technical-support/poweredge-r770ap-spec-sheet.pdf (read 2026-12-09).
- Intel, Xeon 6980P product page: https://www.intel.com/content/www/us/en/products/sku/240777.html (stored copy retrieved 2026-12-08; re-read live before build).

## Status history

- 2026-12-08: Proposed (20:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
