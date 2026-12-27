# DellThunderboltDock — one-cable plug-in digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro
Thunderbolt 5 Smart Dock (SD25TB5)**: a Thunderbolt 5 dock with a 330 W
adapter, two DisplayPort 2.1 outputs, HDMI 2.1 and a multi-function USB-C port
for up to four displays, two downstream Thunderbolt 5 ports, five USB ports,
2.5 Gb Ethernet, and remote fleet management through the Dell Device
Management Console. Dell quotes up to **300 W** of power delivery to Dell
systems and up to **240 W** to non-Dell systems.

The one idea: **one cable, and the handshake decides the wattage.** The trace
is not a power-on but the life of a single plug-in. The socket is cold until
the CC wires detect an attach; the dock then offers 5 V, and USB Power Delivery
climbs a ladder of contracts: 20 V x 5 A = 100 W (Standard Power Range), then
Extended Power Range at 48 V x 5 A = 240 W, the standard's ceiling and the rung
a non-Dell laptop stops on, then Dell's own step to 300 W for a Dell laptop.
After that the Thunderbolt 5 link trains to 80 Gb/s each way, tunnels open for
DisplayPort, USB 3 and PCIe, displays light (a third 4K 120 Hz stream turns on
Bandwidth Boost, 120 / 40 Gb/s), and Ethernet comes up. The hero counter is
`cablesToHost`, which exists to be 1.

Two ledgers are run over every step:

- **power**: `adapterWatts == hostWatts + downstreamWatts + dockWatts`, under
  the 330 W rating, with the laptop's draw never above its contract;
- **bandwidth**: `tunnelledGbps = display + usb + pcie + ethernet <=
  linkDownGbps`, and `upstreamGbps <= linkUpGbps`; link capacity sums to
  160 Gb/s in either mode.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{DockView,AnatomyPage,
           CatalogPage,UseCasePage,PlugControls,PlugCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8060 background, frontend :5233
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8060` (override with `API_TARGET`).
  Trace endpoint is `GET /api/dock` returning `DockResponse` (the trace, the
  adapter rating, the downstream port budget, and the `contracts` contrast
  table); also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
  `/api/levels`, `/api/health`. Pages: `/` (the plug-in), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, and
  `#phase=<name>` / `#step=N` deep links.

Phase order: `idle → attach → vsafe → contract → link → tunnels → displays →
network → steady`.

| Step | Phase | What happens | Contract | Adapter W | Link (down/up) | Tunnelled |
|---|---|---|---|---|---|---|
| 0 | idle | dock on mains, management Wi-Fi up, no host | 0 | 4 | — | — |
| 1 | attach | CC wires find attach and orientation | 0 | 4 | — | — |
| 2 | vsafe | 5 V default, up to 3 A | 15 W | 12 | — | — |
| 3 | contract | SPR: 20 V x 5 A | 100 W | 103 | — | — |
| 4 | contract | EPR: 48 V x 5 A (standard's ceiling) | 240 W | 243 | — | — |
| 5 | contract | Dell's step (V and A not published) | 300 W | 295 | — | — |
| 6 | link | Thunderbolt 5 link trains | 300 W | 296 | 80 / 80 | 0 |
| 7 | tunnels | DP, USB 3, PCIe tunnels open | 300 W | 300 | 80 / 80 | 0.5 |
| 8 | displays | two 4K 120 Hz displays (max dwell) | 300 W | 301 | 80 / 80 | 64.5 |
| 9 | displays | third display, Bandwidth Boost | 300 W | 301.5 | 120 / 40 | 96.5 |
| 10 | network | 2.5 GbE, MAC address pass-through | 300 W | 302 | 120 / 40 | 99 |
| 11 | steady | backup to a TB5 drive, laptop at 280 W | 300 W | 314.5 | 120 / 40 | 109.8 |
| 12 | steady | battery full, laptop at 95 W | 300 W | 120.25 | 120 / 40 | 109.8 |

Key invariants (enforced in `backend/tests/`):

- **Exactly one cable to the host**: `cablesToHost` is 0 before the attach, 1
  from it on, never more, whatever is added downstream. No power and no data
  without it.
- **The socket is cold until attach and starts at 5 V**; the contract climbs
  `none → default-5v → spr → epr → dell-extended` one rung at a time and never
  steps down.
- **Every standard contract is volts x amps within the 5 A cable limit**, and
  the standard's ceiling is 240 W.
- **Dell's step is beyond the standard and nothing about it is invented**:
  300 W at 48 V would be 6.25 A, so it is not a plain EPR offer; Dell does not
  publish the mechanism, so `contractVolts` and `contractAmps` are `null`.
- **A non-Dell laptop gets a lower contract from the same dock**: the
  `contracts` table (300 / 240 / 180 / 140 / 100 W) comes from the same pure
  `contract_for()`; each row's ledger closes, and a 280 W demand at 240 W is
  40 W short.
- **The contract is a ceiling, not a draw**: in the last step the draw falls to
  a third and the contract does not move.
- **The power ledger closes on every step**, inside the adapter's rating and
  the published port budgets; **dock heat is only what is not delivered**.
- **The nameplates do not all fit at once**: 300 W + 70.5 W of port budgets is
  370.5 W, more than the 330 W adapter. How the dock arbitrates is not
  published.
- **Tunnelled traffic fits the link in both directions**; no tunnel before the
  link trains; the link is 80/80 or 120/40 and **capacity is conserved at
  160 Gb/s**; Bandwidth Boost is on exactly when the traffic needs it.
- **Lighting the displays is the unique longest stage** (`cycleCost` max): what
  you wait for at a desk is the monitors, not the power handshake.
- **Geometry** (`tests/test_anatomy.py`): exactly one region lies between the
  laptop and the dock, the host cable, and it is the thinnest thing drawn; the
  PD controller and the Thunderbolt router are the only dock blocks facing the
  cable, PD above; every port sits behind the router; the adapter is at the far
  edge, so power crosses the dock.

## What is left for an external drive (TI-025)

The plug-in page draws the link as two bars, to the dock and back to the
laptop: screens, USB, Ethernet and the drive's PCIe backup, with the rest
hatched. `backend/app/drive.py` (pure) computes the drive's ceiling,
`min(link down - display - USB - Ethernet, 64)`, and `GET /api/drive-budget`
serves it, so `GET /api/dock` is unchanged. For one, two and three 4K 120 Hz
screens it is 45, 13 and 21 Gb/s: in this model the third screen raises the
ceiling because it turns on Bandwidth Boost, and the return path halves from
80 to 40 Gb/s.

- **Sourced (Intel's Thunderbolt 5 technology brief):** 80/80 and 120/40 Gb/s,
  64 Gb/s of PCIe.
- **Illustrative:** 32 Gb/s per screen (uncompressed; compression takes far
  less), 0.5 Gb/s USB, 2.5 Gb/s Ethernet, the 10.8 Gb/s backup, and the point
  at which the twin engages Boost.
- **Not modelled:** DisplayPort bandwidth that is reserved but unused, the
  connection manager's 90 percent explicit allocation limit
  ([Microsoft](https://learn.microsoft.com/en-us/windows-hardware/design/component-guidelines/usb4-design-details-and-general-requirements)),
  and the drive's own controller. The hatched part is a ceiling.

## What is sourced, and what is not

- **Dell's figures**: 330 W adapter; up to 300 W to Dell systems and 240 W to
  non-Dell systems; the port list and per-port watts; up to four displays;
  2.5 GbE; 83 cm cable; the management feature list; the Device Management
  Console and its firmware policies.
- **The USB standard's** (PD 3.1): 5 V default, SPR to 20 V, EPR fixed voltages
  of 28 / 36 / 48 V, the 5 A cable limit.
- **Intel's**: 80 Gb/s symmetric, 120 / 40 Gb/s Bandwidth Boost, four lanes.
- **Illustrative**: every watt drawn (laptop, ports, dock), the fan threshold,
  the 32 Gb/s per 4K 120 Hz stream, all other stream rates, and all timings.
- **Not published, and not invented**: how Dell's 300 W step is negotiated and
  its voltage and current; how the dock shares the adapter when demands exceed
  it; whether the Ethernet controller sits on the USB or PCIe side; the dock's
  internal design (the map is a functional block diagram).
- The trace draws the power ladder and the link training in sequence so each
  can be read; on real hardware they overlap in time.

Reading levels: the anatomy overview, the intro and all 13 trace steps are
authored at all five levels; the tour intro and its 8 scripts at 1 / 3 / 5.
Tour signature step: `handshake-decides-the-wattage`.

No product photos ship, and (like the `DellXPS14` template) no schematic file
in `frontend/public/`.

Cross-references: `DellAlienware/` (the adapter handshake and the energy
identity on a barrel jack; this twin is the USB-C version), `DellXPS14/` (a
laptop that would sit on this cable), `PhysicsDisplay/` (the same
delivered-power-is-not-heat lesson for a monitor's USB-C hub), `PhysicsClient/`
(the undersized-charger scenario is this twin's shortfall column as physics).

## The USB-C sibling: Pro Dock WD25 (`?model=wd25`, DCI-202)

The same page draws Dell's USB-C dock when the picker (or `#wd25`) chooses it.
`GET /api/dock`, `/api/anatomy` and `/api/catalog` take `model=sd25tb5` (the
default, answering exactly as before) or `model=wd25`. The tour and the use
cases are the Thunderbolt dock's only. Constants and the lane arithmetic are in
`backend/app/docks.py`, the trace in `app/wd25.py`, the map and catalog in
`app/wd25_extras.py`; `tests/test_wd25.py` pins them.

The one idea there: **two DisplayPort lanes set the pixels.** Two HBR3 lanes
give 2 x 8.1 x 0.8 x 63/64 = 12.758 Gb/s to streams. A mode reserves pixel
clock x 24 bit x 1.006. One 4K, two QHD, three FHD and four SXGA screens at
60 Hz fit; two 4K, three QHD and four FHD do not (four lanes would take them).
Ledgers on every step: `adapterWatts == hostWatts + downstreamWatts +
dockWatts` under 130 W, `streamGbps <= dpLanes x 6.48 x 63/64`, and USB plus
Ethernet inside 10 Gb/s.

Sourced, from the WD25/WD25Z/SD25 User's Guide Rev. A00 (mirrored copy): the
two-lane split ("HBR3 x 2 lanes - 12.9 Gbps"), 130 W, 100 W / 96 W, port
budgets, 2.5 GbE, 0.9 m, up to four displays, the resolution table. Computed:
the stream budget and every mode's need (VESA timings). Assumed: 3:1 for DSC.
Illustrative: every watt drawn, data rates, timings. Not read: US price, dock
weight, how the dock shares the 30 W left beside a 100 W laptop (port budgets
alone total 40.5 W).

Where sources differ: the guide's quad row is 1280 x 1024, the family brochure
(as DCI-202 recorded it, not re-read) 1280 x 720. Dell's 12.8 Gb/s minimum for
4K at 60 Hz is above the 12.758 multi-stream budget and under the 12.96 raw
rate; the guide asks for monitor MST to be off on that row. The DSC rows fit at
3:1, but so do sets Dell does not list, so DSC upper limits are not derived.

## The cable's two budgets on the map (DCI-276)

On the plug-in page the Thunderbolt dock's map draws each step's watts and
gigabits (`frontend/src/budgets.ts`, pure, and `components/CableBudgets.tsx`).
Power lines are as thick as the square root of their watts. A bar under the
adapter stacks laptop, ports and dock, which sum to `adapterWatts`, against the
330 W rating. The cable's four 40 Gb/s lanes run 2 / 2, then 3 / 1 once
Bandwidth Boost is on. `npm test` in `frontend/` checks the helpers.

- **Published**: 330 W, and 300 W + 70.5 W = 370.5 W of maxima (the hatch).
- **Illustrative**: the watts and stream rates, as in the trace.
- **Drawing choice**: tunnels fill lanes in order; upstream is one strand,
  because the trace has only its total.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `dell-wd19-dock`: A Dell WD19 (model K20A), an earlier USB-C dock from the same family, not the Thunderbolt 5 dock this twin models. The idea is the same: the one attached cable on the left carries power, displays and data to the laptop. Credit: © Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Dell_WD19_%28model_K20A%29-5809.jpg).
