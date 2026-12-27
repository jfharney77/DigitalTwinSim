# DCI-057 PowerEdge HS5610 twin: a cloud-scale 1U server you service from the cold aisle, and the one step that still sends you round the back

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-05

## Summary

A narrative twin of the Dell PowerEdge HS5610, Dell's 1U, two-socket
"cloud scale" server, built around the question its cold-aisle-service
configuration answers: how often does a technician have to walk into the
hot aisle, and for how long? The trace follows one server from racking to a
DIMM replacement in two configurations, the standard rear-I/O build and the
cold-aisle-service build on blind-mate power rails, and counts hot-aisle
entries, cables touched and the exhaust air temperature the technician
stands in. It also shows the honest exception Dell's own article states:
on first install you still go round to the hot aisle once to plug the PSUs
in. The twin's second thread is management: Dell lists both iDRAC9 and Open
Server Manager built on OpenBMC for this server.

## Motivation

- Every server twin in the repo is serviced from wherever the reader
  imagines. None models *where the technician stands*, which for operators
  running warm hot aisles is a safety and time question, not a detail.
- The HS5610 is named nowhere on `main` or `add-ai-factory-twins`
  (searched for `HS5610`, `HS5620`, "cold aisle" in the server twins and
  "blind mate"). No DCI item models it; the other servers in this catalog
  (R6715, T160, R570, R960, XE7740, R6725) teach memory, sockets, cooling or
  GPUs, not serviceability.
- It is the one PowerEdge page in the current catalog that lists OpenBMC
  beside iDRAC9, which lets the twin show what changes when the management
  controller is open firmware, without overstating it.

## Dell sources (checked 2026-12-05)

Read through a fetch agent. Facts marked *(summary)* came from a
model-extracted summary of a page whose text was cut, and must be re-read
on the live page before they go into `catalog.py`.

1. **Product page,** `dell.com/en-us/shop/ipovw/poweredge-hs5610`, titled
   "PowerEdge HS5610 cloud scale server" (stored copy; page metadata "Last
   Refreshed on: 10/02/2026"). Offered with **Contact Sales**; no online
   price. States: 1U, two socket; "Up to 2 x 5th generation Intel Xeon
   Scalable processors with up to 32 cores" (4th Gen also, up to 32 cores);
   16 DDR5 DIMM slots, RDIMM, up to 5600 MT/s, maximum 2 TB; front bays up
   to 10 × 2.5-inch SAS/SATA/NVMe or up to 4 × 3.5-inch SAS/SATA (or none);
   rear bays up to 2 × 2.5-inch; BOSS-N1 boot (2 × M.2 NVMe); management
   "iDRAC9" and "Open Server Manager built on OpenBMC".
   *(summary)* Height 42.8 mm, depth 712.95 mm without bezel; up to three
   Gen4 or two Gen5 PCIe slots with two CPUs; one optional OCP 3.0 card;
   seven hot-swap PSU options from 700 W to 1800 W including an "1100 W
   LVDC" unit.
2. **InfoHub article,** "Dell PowerEdge HS5610 cold aisle service blind
   mate rail kit" (no date shown). Read verbatim. Customers want
   "cold-aisle-serviceable configurations to reduce the need to enter the
   hot aisle". The blind-mate power rails are "static rails that include
   extra power pass-through bracket assemblies" so power can be connected
   and the server removed or serviced "without needing hot-aisle access".
   They "do not allow for hot-swapping of internal components" and are "not
   compatible with strain relief bars (SRBs) or cable management arms
   (CMAs)". Compatible with 19-inch EIA-310-E four-post racks and Dell Titan
   racks, and with "the HS5610 cold-aisle-service configuration only".
   External power plugs into the outer bracket receptacles; the PSU pigtails
   are plugged in during chassis assembly; yet the procedure's step 3 says
   "Go around to the hot aisle and plug in the PSUs to power on the server."
   "Any cables that do not come out the front need to have blind-mate
   functionality." The article does not say how network cables connect.
3. **Installation and Service Manual, thermal restrictions** page. *(summary
   only: the fetched text was navigation.)* Limits of 35, 30, 40 or 45 °C
   by processor TDP and configuration; STD and HPR (Gold) fans; A3 (40 °C)
   generally not supported above 150 or 185 W; "7 x Fans for all
   Configurations" for the OSM build. Not usable until re-read.

What the twin must not invent: the network cabling of the cold-aisle build,
how the step-3 contradiction is resolved, the PSU redundancy modes, any
feature difference between iDRAC9 and Open Server Manager beyond what Dell's
OSM user guide states, and any thermal limit not re-read on the live page.

## Current state

- No `DellPowerEdgeHS5610/` directory on either branch.
- `scripts/new_twin.py` (John's `dd881af`, spec 50) generates a twin
  skeleton; use it rather than copying a sibling by hand.
- Closest siblings for structure: `DellPowerEdgeR760` (narrative server
  twin with anatomy, tour and use cases) and `DellPowerEdgeR760Thermal`
  (airflow numbers). `DellIDRAC` models the BMC bring-up the management
  thread can cross-link to.

## Proposed design

### Data

- `anatomy.py`: a 1U plan view with front bays, two sockets, sixteen DIMM
  slots, the fan wall, rear bays, PSUs, and in the cold-aisle build the
  front I/O panel and the rail's power pass-through brackets as their own
  regions. Every region cites source 1 or 2.
- `catalog.py`: the facts above, with *(summary)* rows held back until
  re-read, as `sources.json` entries per spec 41.
- `models.py`: `ServiceConfig = Literal["rear-io", "cold-aisle"]`,
  `Manager = Literal["idrac9", "osm"]`; `SimState` with `phase`,
  `tech_location: Literal["cold", "hot", "away"]`, `hot_aisle_entries`,
  `hot_aisle_minutes`, `cables_touched`, `server_powered`,
  `exhaust_c`, `inlet_c`.

### Engine

A pure step trace for each configuration over the same story:
`rack → cable → power-on → run → alert → power-down → slide-out → DIMM swap
→ slide-in → power-on → run`.

- **Where the technician stands.** In `rear-io`, cabling, power and the
  slide-out (CMA or cables disconnected) are hot-aisle steps. In
  `cold-aisle`, cabling and slide-out are cold-aisle steps because power
  passes through the rail brackets; the first power-on is a hot-aisle step,
  because source 2's step 3 says so. The twin shows that one entry and
  labels it as Dell's documented step, not a model choice.
- **What the technician stands in.** Exhaust temperature from the energy
  balance, the twin's one physics line:
  `exhaust_c = inlet_c + P / (rho * c_p * Vdot)`, with
  `rho * c_p = 1.2 kg/m3 * 1005 J/(kg K) = 1206 J/(m3 K)`. Server power `P`
  and airflow `Vdot` are labelled estimates. Worked example: 800 W through
  80 CFM (0.0378 m3/s) gives a rise of 800 / (1206 × 0.0378) = 17.6 K, so a
  24 °C cold aisle means 41.6 °C at the server's back. The hot aisle of a
  full rack is at least this; the twin says "at least", because neighbours
  add heat and recirculation is out of scope.
- **Not hot-swappable.** The DIMM swap powers the server down in both
  builds (source 2: the rails do not allow hot-swapping internal
  components). The lesson is location, not downtime.
- **Constraint checks.** Choosing `cold-aisle` disables the CMA option with
  the source-2 reason; a rear cable without blind-mate is a refused
  configuration with the source-2 sentence.
- **Management thread.** A two-state toggle that changes the BMC label in
  the anatomy and the tour text. Feature claims come only from Dell's OSM
  user guide pages, read and cited when this is built; until then the toggle
  states only that Dell lists both.

Invariants (tests): `hot_aisle_entries` is 1 for `cold-aisle` and at least
4 for `rear-io` over the story; `exhaust_c > inlet_c` whenever powered and
equals `inlet_c` when off; the energy-balance identity holds to 1e-9 on
every state; no state has `server_powered` during `dimm-swap`.

### Scenarios and tour

- Happy path in each build; a "rear cable without blind-mate" refusal; a
  "CMA asked for" refusal; a tour of eight steps with one spec-29 question
  ("Which step still needs the hot aisle in the cold-aisle build?").

## Implementation steps

1. Re-read the product page live (PCIe, PSUs, dimensions), the thermal
   restrictions page, and the OSM user guide's feature pages; record them in
   `sources.json` with dates.
2. Run `scripts/new_twin.py DellPowerEdgeHS5610`.
3. Write `anatomy.py`, `catalog.py` and `models.py` from the sources.
4. Write the engine and its invariants; then scenarios, tour and use cases.
5. Frontend from the generator's template; register in `components.json`.
6. Root pytest, the twin's build, the budgets check and the axe smoke.

## Acceptance criteria

- Every number in `catalog.py` cites a Dell page with a read date; no
  *(summary)* fact ships unread.
- The two builds' traces differ only where the sources say they do; the
  hot-aisle entry counts match the invariants.
- The step-3 hot-aisle power-on is shown and attributed to Dell's article.
- The exhaust temperature in the worked example reproduces 41.6 °C from its
  labelled inputs.
- The twin passes the repo-wide checks (tests, build, budgets, smoke).

## Effort estimate with reasoning

L, one to two days: a new narrative twin is mostly sourcing and copy, and
the generator removes the scaffolding time. The engine is small (one
energy-balance line and a location state machine); reading three Dell pages
closely and the OSM guide is where the time goes.

## Risks

- The cold-aisle build's network cabling is not in the sources read. The
  twin must leave it out or find it in the manual, not assume front NICs.
- The article contradicts itself on first power-on. Keep the contradiction
  visible rather than resolving it by guess.
- Dell may retire the HS5610 for a successor; check the product page is
  still live when building.

## Status history

- 2026-12-05: Proposed. Product page, InfoHub article and manual page read
  the same day through a fetch agent (product page from a stored copy with
  refresh date 10/02/2026; thermal page from a summary only).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
