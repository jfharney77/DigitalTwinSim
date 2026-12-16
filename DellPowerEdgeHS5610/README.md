# DellPowerEdgeHS5610

A twin of Dell's 1U two-socket "cloud scale" server, about one question: **where does the technician stand?** The trace follows one server from racking to a replaced DIMM and back in service, in two builds side by side: the ordinary rear-I/O build and the cold-aisle-service build on Dell's blind-mate power rails. It counts walks into the hot aisle: three against one. The one is Dell's own installation step 3, "Go around to the hot aisle and plug in the PSUs to power on the server", which the twin shows as Dell wrote it and does not explain away.

Spec: `duet_claw_improvements/DCI-057-poweredge-hs5610-cold-aisle-service-twin.md`.

## Start it

```bash
scripts/dev.sh DellPowerEdgeHS5610        # backend :8124, frontend :5297
```

Trace endpoint: `GET /api/service` (11 steps, both builds on every step). Also `GET /api/check?build=cold-aisle&cma=true&rearCable=false` (Dell's rail rules as a configuration check), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all prose with `?level=1..5`. The tour's signature step is `serviced-from-the-cold-aisle` (`#tour/serviced-from-the-cold-aisle`); the beat before it, `dimm-out-front`, asks which step still needs the hot aisle in the cold-aisle build.

## The trace

| Step | Phase | Rear-I/O build | Cold-aisle build | Entries (rear / cold) |
|---|---|---|---|---|
| 0 | install | slide in from the front | stab in on blind-mate rails (Dell) | 0 / 0 |
| 1 | install | hot aisle: plug two cords into the PSUs | hot aisle: Dell's step 3 | 1 / 1 |
| 2 | running | power on, front | power on, front | 1 / 1 |
| 3 | running | DIMM alert read remotely | same | 1 / 1 |
| 4 | service | power down, front | power down, front | 1 / 1 |
| 5 | service | hot aisle: unplug two cords | nothing to unplug: power parts at the brackets (Dell) | 2 / 1 |
| 6 | service | out to the bench, DIMM replaced | same (Dell: no in-rack service) | 2 / 1 |
| 7 | service | slide in | stab in; power blind-mates (Dell) | 2 / 1 |
| 8 | service | hot aisle: plug two cords back in | nothing to plug | 3 / 1 |
| 9 | restored | power on, front | power on, front | 3 / 1 |
| 10 | restored | leave | leave | 3 / 1 |

Beside the trace the response carries `checks` (four configuration checks) and `balance` (the energy balance with its inputs).

## A power supply fails (`?scenario=psu-fails`, TI-094)

`GET /api/scenarios` lists `baseline` (the DIMM story above, byte-identical to no parameter) and `psu-fails`; an unknown id is a 404. In the UI: `#scenario=psu-fails`, optionally `&step=N`. Seven steps, three options:

| Option | Hot-aisle entries | Downtime | Server |
|---|---|---|---|
| Rear-I/O build | 1 | 0 | powered throughout |
| Cold-aisle build, walk round the back | 1 | 0 | powered throughout |
| Cold-aisle build, stay in front | 0 | 18 min (estimate) | shut down, slid out to reach the rear supply |

A planner under the map takes two rates the reader sets, DIMM faults and PSU faults per 100 servers per year (both start at 1, and are not data). It multiplies them by what one fault of each kind costs each option, summed from the two stories' steps. A DIMM fault costs 2 entries and 28 minutes (rear-I/O), or 0 and 21 (either cold-aisle option); a PSU fault costs 1 and 0, 1 and 0, or 0 and 18.

Sourced: the two supplies are at the rear (manual, "Rear view of the system"); a supply slides out of its bay after its cord is disconnected, and on power-redundant systems one is replaced at a time with the system powered on (manual, "Removing a power supply unit"). **Assumed:** the rail's pass-through bracket leaves room to pull a supply from the hot aisle (neither that page nor the rail article says); each supply can carry the whole load (at 800 W the 700 W option cannot). All minutes are estimates.

## The model

All of it is in `backend/app/engine.py`.

- **Location.** Each step writes, per build, where the technician is (cold aisle, hot aisle, away), the minutes that step keeps them in the hot aisle and the power-cord actions it takes. Running totals are summed from those, so no count is written separately. An *entry* is a move from anywhere else into the hot aisle.
- **Air.** `exhaust = inlet + P / (rho c_p Vdot)`, with rho c_p = 1.2 x 1005 = 1206 J/(m3 K). 800 W through 80 CFM (0.0378 m3/s) gives 800 / (1206 x 0.0378) = 17.6 K, so 24 C inlet leaves at 41.6 C. The hot aisle is drawn as *at least* that: neighbours add heat, recirculation is out of scope, and the neighbours keep running while this server is off.
- **Configuration checks.** On the cold-aisle build a cable management arm is refused with Dell's sentence on SRBs and CMAs, and a rear cable without blind-mate with Dell's sentence "Any cables that do not come out the front need to have blind-mate functionality." Nothing refuses the rear-I/O build.

What the model leaves out: network cabling (in both builds, because no source read says how the cold-aisle build's network cables run), PSU redundancy modes (the psu-fails scenario assumes a redundant pair and models no mode), recirculation, the walk itself, and any thermal limit.

## Invariants (pytest)

`backend/tests/test_engine.py`: the cold-aisle build makes exactly one hot-aisle entry and it is Dell's documented step 3 in the install phase; the service cycle costs it none; the rear-I/O build makes three; counts never fall; minutes accrue only in the hot aisle; cord actions are two per trip; exhaust is above inlet whenever the server is powered and equal to it when not, and the energy balance holds to 1e-9 on every state; the worked example reproduces 41.6 C; no state is powered while the server is slid out; the two builds differ only at steps 5 and 8 (where power is connected); both refusals return Dell's sentences. Plus trace invariants, determinism and engine purity from `twinkit.testing`, and a pinned digest. `test_tour.py` pins the signature step to trace step 8 by label and the question's answer to the trace's one cold-aisle hot-aisle step.

## How it differs from the other server twins

The R760, R770, R570, R6715 and R6725 twins teach what is inside a server: power-on order, memory, cooling. This one teaches the room around it. `DellIDRAC` is the BMC's own bring-up, which this twin's management region points at without modelling.

## Sourced, illustrative, unpublished

**Sourced, from Dell pages opened on 2026-12-10** (`sources.json` has the claims per URL):

- Product page, https://www.dell.com/en-us/shop/ipovw/poweredge-hs5610: up to two 4th or 5th Gen Xeon Scalable processors with up to 32 cores; 16 DDR5 DIMM slots, up to 5,600 MT/s, 2 TB; front bays (up to 10 x 2.5-inch or 4 x 3.5-inch, or none); up to 2 rear 2.5-inch bays; BOSS-N1; PCIe slots by processor count; the OCP line ("2 slots on the front and 1 slot on rear for 6 x 2.5-inch configuration"); PSUs 700 W to 1,800 W including 1,100 W LVDC; 42.8 mm x 482 mm x 712.95 mm without bezel; iDRAC9 and "Open Server Manager built on OpenBMC"; sold through Contact Sales.
- Dell InfoHub, https://www.dell.com/en-us/infohub/articles/dell-poweredge-hs5610-cold-aisle-service-blind-mate-rail-kit: the purpose of the rails (connect power, then remove or service "without needing hot-aisle access"); "static rails that include extra power pass-through bracket assemblies"; no hot-swapping of internal components or in-rack serviceability; not compatible with SRBs or CMAs; cold-aisle-service configuration only; the three installation steps including step 3; the blind-mate sentence on cables.
- Dell Open Server Manager documentation, https://www.dell.com/support/manuals/en-ca/open-server-manager/open_server_manager_2.0/url-support: "a Dell implementation of OpenBMC for PowerEdge servers".

The fetch tool paraphrased long passages; only the quoted sentences above were returned verbatim.

Read on 2026-12-12 for the psu-fails scenario, from the HS5610 Installation and Service Manual on dell.com: "Removing a power supply unit", "Rear view of the system" and "PSU specifications". The delltechnologies.com technical guide PDF returned HTTP 403 again.

- https://www.dell.com/support/manuals/en-us/poweredge-hs5610/hs5610_ism_pub/removing-a-power-supply-unit?guid=guid-900662f7-1952-4a4b-8eb7-7c1e9ed29371&lang=en-us
- https://www.dell.com/support/manuals/en-us/poweredge-hs5610/hs5610_ism_pub/rear-view-of-the-system?guid=guid-53c4c26d-ea2c-4cd4-9f7d-ae66ca4b2c22&lang=en-us
- https://www.dell.com/support/manuals/en-us/poweredge-hs5610/hs5610_ism_pub/psu-specifications?guid=guid-837b8886-b54e-440e-9f3e-4b169f9a7d67&lang=en-us

**Different from the spec, because the engine or the sources say otherwise:**

- The spec expected at least four hot-aisle entries for the rear-I/O build. The engine's procedure gives three (plug in, unplug, plug back in), and the engine wins.
- Step 3 is not a contradiction the twin resolves: it is shown on install day in the cold-aisle build, as Dell's documented step. Where Dell's step 2 (external power into the outer bracket) is done from is not stated, so the twin does not place it.
- The spec's iDRAC9 / OSM toggle is not built: no feature difference was read from Dell, so the BMC region and catalog state only that Dell lists both.

**The twin's, labelled as such in the UI:** the rear-I/O procedure; every minute; the 800 W, 80 CFM and 24 C inlet; the DIMM fault; two PSUs plugged per trip; the repairs-a-year figure in the use cases.

**Unpublished or not opened:**

- Dell's thermal-restrictions page for this server (https://www.dell.com/support/manuals/en-us/poweredge-hs5610/hs5610_ism_pub/thermal-restrictions) returned "Data is not available for the Topic." No thermal limit is in the twin. A third-party OCR copy of the manual (ManualsLib) was seen; nothing is taken from it.
- The spec sheet and technical guide PDFs on delltechnologies.com returned HTTP 403 and were not read.
- How the cold-aisle build's network cables connect.

No photographs: none are licensed.
