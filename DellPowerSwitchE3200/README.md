# PowerSwitch E3200-ON Inside

Interactive web app that visualizes the **Dell PowerSwitch E3200-ON Series** —
a 1RU open-networking edge switch — as a digital twin. It shows the switch
booting from AC to line-rate forwarding, its internal architecture, its models
and options, and the deployments it's built for. The sixth component in the
DigitalTwinSim family (GPU, PowerEdge R760, PowerStore, Alienware, iDRAC, and
now this switch).

## Architecture

Same as the R760/PowerStore chassis twins: a Python/FastAPI backend owns the
**deterministic boot engine** and all content as data; the React frontend
fetches the `BootState[]` trace and animates it on its own clock (the UI owns
the clock — a core spec invariant).

```
backend/   FastAPI + pure engine
  app/
    models.py    ChassisAnatomy, ChassisRegion, BootState (pydantic; camelCase JSON)
    anatomy.py   the 1RU switch floorplan (regions in a normalized space)
    engine.py    pure simulate() -> BootState[]  (AC → line-rate forwarding)
    catalog.py   models, NOS, PoE, uplinks, power, cooling, management
    usecases.py  deployment scenarios (Wi-Fi edge, PoE access, fiber distribution)
    poe.py       PoE planner requests and the trace's cable mix (physics: twinkit/poe.py)
    labs.py      the graded lab
    main.py      FastAPI: /api/health, /api/anatomy, /api/boot, /api/catalog, /api/usecases
  tests/         trace + geometry + catalog invariant tests

frontend/  React + Vite + TypeScript, Dell clean-design skin
  src/
    api.ts, types.ts
    components/  ChassisView (SVG), AnatomyPage, CatalogPage, UseCasePage,
                 BootControls, BootCounters, PoePage, WifiPage
    App.tsx      composition root; owns the playback clock

scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

## Run it

```bash
./scripts/start_all.sh      # backend :8159 (background) + frontend :5332 (foreground)
./scripts/stop_all.sh       # stop both
```

Open http://localhost:5332. Vite proxies `/api` to the backend on :8159.
Ports are offset from the other twins (GPU 8000/5173 … iDRAC 8004/5177) so all
six run together.

## Develop

```bash
cd backend && . .venv/bin/activate && python -m pytest -q   # backend tests
cd frontend && npm run build                                 # typecheck / build
```

## Pages

- **Boot** — the switch coming up from AC to forwarding: standby → CPU → boot
  loader/ONIE (ONIE itself runs only when no network OS is installed)
  → network OS (OS10 / SONiC) → ASIC programming → ports/PoE → line rate,
  animated over the floorplan.
- **Inside the switch** — the annotated top-down floorplan: access ports, PoE
  subsystem, switching ASIC, control-plane CPU, uplinks, fans, PSUs.
- **Components & options** — the three models and their PoE / uplink / power /
  OS / management choices.
- **PoE planner** (`#poe`) — how much of each port's power reaches the device,
  how warm a bundle of powered cables gets, and which ports the supplies, the
  bundle or the current allocation turn down. Derivation, sources and estimates
  in [`spec_poe.md`](spec_poe.md). The boot page's `#scenario=poe-plan` shows
  where the trace's PoE watts go.
- **Reload** (`#scenario=reload`) — a software reload for an upgrade: each
  phone, camera and access point is dark for the time to PoE restored plus its
  own boot. It assumes PoE drops on reload (nothing read says either way; no
  "PoE held" branch is built), and every time is illustrative.
- **Wi-Fi planner** (`#wifi`) — which Multigig speed one generic dual-radio
  Wi-Fi 7 access point fills, and how many of 48 the uplinks hold. All
  estimates, none Dell's; see "The Wi-Fi planner's verdicts" below and
  [`spec_wifi.md`](spec_wifi.md). The boot page's `#scenario=wifi-edge` puts
  the opening answer on the forwarding steps.
- **Lab** (`#lab=where-90-watts-go`) — full power to 48 access points through a
  hot ceiling.
- **Use cases** — Wi-Fi 6E/7 campus edge, enterprise PoE access floor, fiber
  branch distribution.

Content is grounded in the Dell PowerSwitch E3200-ON spec sheet (Aug 2024), the
N3200-ON/E3200-ON Installation Guide (three fan modules, PoE budget ceilings),
the ONIE project overview, and Dell's OS10/SONiC/ONIE docs (see the Sources panel on the anatomy page).
Timings and wattages are illustrative, not measured.

## The Wi-Fi planner's verdicts

Three statements, each **an estimate** from the model in
[`spec_wifi.md`](spec_wifi.md) (`twinkit/wifi.py`), with the assumptions each
rests on. The access point is generic: 160 MHz at 5 GHz and 320 MHz at 6 GHz,
2 x 2 clients, 15 clients a radio spread evenly over a round cell, every queue
full, downlink only, clients taking turns by airtime.

| Verdict (estimate) | Rests on | Stops holding when |
|---|---|---|
| 2.5 GbE always caps the access point: it carries 2.44 Gb/s and the radios send 2.99 to 4.87 Gb/s | cells of 8 to 15 m, a 256 or 1,024-frame aggregation window, path-loss exponent 3.5 | a 15 m cell on a 64-frame window (2.22 Gb/s) or behind lossier walls, exponent 4.0 (2.21 Gb/s) |
| 5 GbE (4.88 Gb/s) fits cells of 12 m and more | exponent 3.0 to 4.0 and any of the three windows | never inside that sweep; an 8 m cell on a 256-frame window also fits, with 12% to spare |
| 10 GbE is for small cells with 1,024-frame aggregation | cells under 8 m; at 7.5 m the radios send 5.03 Gb/s | at exactly 8 m the radios' 4.873 Gb/s and the port's 4.876 Gb/s are a tie the model cannot separate; with exponent 3.0 the 8 m cell needs 10 GbE (5.51 Gb/s) |

The sweep the verdicts come from (airtime-fair goodput in Gb/s and the slowest
port that carries it; window 64 / 256 / 1,024 frames):

| Cell | Exponent 3.0 | Exponent 3.5 | Exponent 4.0 |
|---|---|---|---|
| 8 m | 3.15 (5) / 4.78 (5) / 5.51 (10) | 2.91 (5) / 4.28 (5) / 4.87 (5, a tie) | 2.70 (5) / 3.87 (5) / 4.35 (5) |
| 12 m | 2.82 (5) / 4.07 (5) / 4.60 (5) | 2.53 (5) / 3.53 (5) / 3.92 (5) | 2.11 (2.5) / 2.82 (5) / 3.08 (5) |
| 15 m | 2.65 (5) / 3.74 (5) / 4.18 (5) | 2.22 (2.5) / 2.99 (5) / 3.26 (5) | 1.71 (2.5) / 2.21 (2.5) / 2.38 (2.5) |

A preamble 20% shorter or longer moves any of these by under 1%. Forty-eight
12 m cells at 3.53 Gb/s on the four 25 GbE uplinks: 27 fit at peak together,
and with each access point at peak 30% of the busy hour the chance of more is
about 1 in 23,000. The busy share is a guess and the page makes it a control;
peaks that move together (correlation 0.3 at a 40% share) raise 0.8% to 29%.

Sourced: the 802.11ax/be rate table, the slot, SIFS, contention window and
AIFSN. Estimates: the minimum SNR for each rate, transmit power, noise figure,
path-loss exponent, preamble and Block Ack times, the 5.484 ms limit and the
window sizes. Not modelled: MU-MIMO, OFDMA, multi-link operation, hidden
nodes. The switch's port mix is this twin's catalog entry, not re-read from
Dell for the planner. Invariants the tests hold: the default boot trace is
unchanged by the `wifi-edge` scenario; the planner agrees with
`tools/wifi_tables.py` on every table; Bianchi's fixed point matches an
event-driven simulation within 3% for 1 to 40 stations.

## Photos

None yet. Wikimedia Commons holds no openly licensed photograph of this switch (searched 2026-11-27 by product name, family and the Dell hardware categories). A generic photograph of SFP modules for the uplink cages, `File:Plusieurs types de SFP.jpg` (CC BY-SA 4.0, the uploader's own picture), was read and found acceptable, but Wikimedia refused the download three times with HTTP 429, so it is not shipped. Adding it to `images.json` and running `python3 scripts/fetch_images.py DellPowerSwitchE3200` is all that remains.
