# DCI-027 PowerEdge R570 twin: one Xeon 6 socket, and the binding constraint moves

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Model the Dell PowerEdge R570, a 2U **one-socket** Intel Xeon 6 rack server,
as a sizing twin. The lesson: with one socket and 16 DIMM slots, the choice of
core type decides which resource runs out first. An E-core build gets up to
144 cores but, by Dell's page, at most 1 TB of memory; a P-core build gets up
to 86 cores and up to 4 TB. The twin takes a fleet of workloads, packs them
onto R570s for each processor choice, and plays the packing as a trace whose
counters show which constraint (cores, memory, accelerator slots, power)
binds first and how many servers it costs.

## Motivation

- The catalog has the two-socket R770 (`DellPowerEdgeR770/`), and DCI-002
  proposes the one-socket AMD R6715 (1U, the second DIMM per channel). No
  one-socket Intel server exists in either branch. The R570 is named only in
  passing in `DellPERC13/backend/app/catalog.py` (as a server that does not
  take the front PERC 13) and nowhere else.
- The R770 twin is a power-on story (DC-SCM before HPM). The R570 shares the
  17th-generation DC-MHS design, so repeating that story would add nothing.
  What is new at one socket is capacity planning: the 4:1 memory-ceiling gap
  between core types on one chassis is a sharp, checkable teaching fact.
- Dell's US configurator ships the R570 by default with a single,
  non-redundant 800 W supply. That is a second lesson the trace can show: a
  power fault on the default build is downtime.

## Confirmed on dell.com (read 2026-12-04)

Sources, all on dell.com, read the same day:

- US store page: `https://www.dell.com/en-us/shop/dell-poweredge-servers/new-poweredge-r570-rack-server/spd/poweredge-r570/na_promo_per570_2`
  ("Starting at $8,599.01", Add to Cart shown, so currently orderable). Part of
  this page was read through a summary; rows marked † below come from that
  summary and must be re-read before building.
- Malaysia overview page with the full spec table: `https://www.dell.com/en-my/shop/ipovw/poweredge-r570`.
- Support overview: `https://www.dell.com/support/product-details/en-us/product/poweredge-r570/overview`
  (its spec tables did not load; only the overview sentence was read).

| Fact | Value as Dell states it | Page |
|---|---|---|
| Form factor | 2U rack server; height 86.80 mm | MY, support |
| Sockets | One | US, MY, support |
| E-core option | "One Intel Xeon 6 E-core processor with up to 144 cores" | MY, support |
| P-core option | "One Intel Xeon 6 P-core processor with up to 86 cores with R1S option" | MY |
| P-core SKUs | 6503P through 6787P, top option 86C/172T | US † |
| Memory | 16 DDR5 RDIMM slots, up to 6400 MT/s | MY, support |
| Max memory | E-core: 1 TB RDIMM; P-core with R1S: 4 TB RDIMM | MY |
| Accelerators | Up to 3 × 400 W double-wide, or up to 4 × 75 W single-wide | MY |
| PCIe | Up to six x16 slots; four Gen5 | MY |
| OCP NIC | Up to two OCP 3.0, front or rear | MY |
| Front bays | Options include 12 × 3.5" SATA, 8/16/24 × 2.5", 8/16/32 × E3.S Gen5 NVMe | MY |
| Rear bay | 4 × E3.S Gen5 NVMe | MY |
| Power supplies | 800 W Platinum, 1100 W Platinum, 1400 W −48 VDC, 1500 W Titanium, 1500 W 277 VAC/HVDC Titanium, 1800 W Titanium; "hot swap redundant" | MY |
| Default PSU (US) | Single, non-redundant (1+0) 800 W | US † |
| Cooling | Air; four hot-plug fans; no liquid option stated | MY |
| Management | iDRAC (iDRAC10 Core 17G in the US configurator †), Redfish, RACADM, iSM | MY, US † |
| Weight | 31 kg | MY |

Not stated on any page read: operating temperature range, an exact memory
speed for 2 DIMMs per channel, the E-core SKU list. The spec forbids inventing
any of them; the twin shows "not published on the pages read" where needed.

Open question to settle from Dell's technical guide before building: what the
"R1S" option is and why the E-core ceiling is 1 TB on a 16-slot board (16 ×
64 GB). Do not guess the reason in the twin's text.

## Current state

- `DellPowerEdgeR770/backend/app/catalog.py` already explains Xeon 6 P-cores
  versus E-cores for two sockets (8 TB on P-cores, 32 slots); the R570 twin
  links to it rather than re-explaining the core types.
- `DellPowerEdgeR7725/backend/app/usecases.py` has the use-case
  (`UseCaseItem`) pattern to copy for workload fleets.
- `DellPowerEdgeT560/` and DCI-011 (T160) carry the redundant versus
  single-supply contrast for towers; the R570 trace reuses that language.
- Checked against `future_enhancements/01`–`50`, `TWIN_IMPROVEMENTS.md` and
  DCI-001 to DCI-025: no capacity-packing twin exists, and no item models the
  R570.

## Proposed design

### Engine (`DellPowerEdgeR570/backend/app/engine.py`, pure)

Inputs: a processor choice (`e-core-144`, `p-core-86`, plus one mid SKU per
type once settled from Dell's guide), a PSU configuration (`1+0` or `1+1`),
and a fleet: a list of workloads, each with `vcpus`, `memory_gb`,
`accelerators` (0 to 3 double-wide), `watts_estimate`.

Packing: first-fit decreasing by the workload's dominant share (largest of
vcpus/cores, memory/ceiling, accelerators/3), with a configurable vCPU-to-core
overcommit (default 1.0, labelled). Each step places one workload; the state
carries per-server used cores, used memory, used accelerator slots, and the
name of the constraint that forced a new server whenever one is opened.

`SimState`: `step`, `server_count`, `servers[]` (cores, memory, accelerators
used and limits), `opened_by` (`cores` | `memory` | `accelerators` |
`power`), `stranded_cores`, `stranded_memory_gb` (capacity left that no
remaining workload can use).

A fault phase at the end: pull one PSU. With `1+0` every server goes dark and
the counter shows workloads offline; with `1+1` nothing changes.

### Invariants (tests)

- Per server: used ≤ limit on every resource on every step.
- Sum of placed workloads' resources equals the sum over servers.
- Server count is non-decreasing; every new server has an `opened_by`.
- The memory ceiling per server equals Dell's figure for the chosen core type
  (1 TB or 4 TB), pinned to `sources.json`.
- A memory-heavy preset (e.g. 64 GB per 4 vCPU) opens servers by `memory` on
  E-core and by `cores` on P-core; a core-heavy preset does the reverse. This
  is the lesson, so it is a test.

### Pages

Same shell as the other server twins: trace page with a rack of R570 tiles
filling (cores and memory as two bars per tile), anatomy page (2U, 16 DIMMs,
four fans, PSU bays, the three double-wide accelerator positions), catalog
page from the table above, use cases (in-memory database, VDI, edge
inference with 3 × L4-class cards), and a narrated tour.

## Implementation steps

1. Re-read the US page in full and Dell's R570 technical guide; settle every †
   row, the R1S option and the E-core SKU list; write `sources.json`.
2. Scaffold from `DellPowerEdgeR770/` (register ports in `ports.json` and
   `components.json`).
3. Write the engine and the invariant tests above.
4. Anatomy from Dell's chassis diagrams, credited as a stylized mental model.
5. Catalog and use cases as data; link the R770 core-type explanation.
6. Tour, leveling, `tools/check_twins.py`, browser smoke.

## Acceptance criteria

- Every numeric fact on every page traces to a `sources.json` entry.
- The memory-heavy and core-heavy presets show the binding constraint flipping
  between core types, and the server counts differ.
- The PSU fault takes the `1+0` fleet dark and leaves the `1+1` fleet up.
- The root suite and the twin's own tests pass.

## Effort estimate with reasoning

L (1 to 2 days). The scaffold, shell and leveling are copied; the new work is
the packing engine with its invariants (half a day), the anatomy (half a day),
and the source re-reading, which has to be careful because two key facts (the
memory ceilings and the default PSU) carry the lesson.

## Risks

- The 1 TB versus 4 TB ceiling is the core of the lesson and comes from one
  regional page. If the technical guide qualifies it (for example, by SKU or
  DIMM population), the lesson must follow the guide.
- Packing heuristics are not what a buyer's sizing tool does; label the
  engine "illustrative first-fit packing".
- Frontend work sits in the in-flight Visual set's no-touch zone only if it
  edits shared packages; a new twin's own `frontend/` is new code, but check
  the in-flight list in CLAUDE.md before starting.

## Status history

- 2026-12-04: Proposed. Facts confirmed on dell.com the same day.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeR570/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: The spec's reverse flip on a core-heavy fleet is impossible; what flips is which processor needs fewer servers.
