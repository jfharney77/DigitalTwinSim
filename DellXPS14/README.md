# DellXPS14 — thin-laptop battery-day digital twin

Same architecture as the other twins in this repo, applied to the **Dell XPS
14 (2026)**: the XPS revival Dell announced at CES in January 2026, a 14.6 mm,
roughly 1.36 kg laptop on **Intel Core Ultra Series 3 ("Panther Lake")** with
LPDDR5X, an FHD+ LCD or 2.8K tandem OLED panel, and a 70 Wh battery. It is on
sale and has been widely reviewed.

The one idea: **the big cores sleep.** Panther Lake's compute tile carries
three kinds of core. On the Core Ultra X7 358H: four Cougar Cove P-cores and
eight Darkmont E-cores on a ring bus with 18 MB of shared L3, and four Darkmont
LP E-cores in a *low-power island* that is on the same die but not on the ring.
Because the island reaches memory without the ring, the P-cores, the E-cores,
the ring and the L3 can all be power-gated while the island carries light work:
an idle desktop, a video call (with the NPU running the camera effects),
streaming playback. The big cores wake only for a burst. That is where the
battery life comes from. The hero counter is `pCoresAwake`, which exists to be
zero in every light phase.

The trace is not a power-on but a **day on battery**, and its arithmetic is
genuine even though its watts are illustrative: each step is a stretch of time
at a constant package + platform draw, the battery ledger subtracts watts x
time from the 70 Wh pack, and the runtime shown at every step is the charge
left divided by the draw right now.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{BoardView,AnatomyPage,
           CatalogPage,UseCasePage,DayControls,DayCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8053 background, frontend :5226
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8053` (override with `API_TARGET`).
  Trace endpoint is `GET /api/day` returning `DayResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (the day), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

Phase order: `lid → boot → idle → call → burst → settle → standby`.

| Step | Phase | What runs | Package W | System W | Runtime at this draw |
|---|---|---|---|---|---|
| 0 | lid | EC wakes the SoC rails | 0.6 | 1.8 | — |
| 1 | boot | every cluster (a burst) | 30 | 35 | ~2 h |
| 2 | idle | LP island; P/E/ring/L3 gated | 0.7 | 3.2 | ~21 h |
| 3 | call | LP island + NPU + ISP + media | 2.8 | 6.4 | ~10 h |
| 4 | burst | P + E cores at PL2 (max dwell) | 40 | 45.5 | ~1.4 h |
| 5 | burst | P + E cores at PL1 (25 W base power) | 25 | 30 | ~2 h |
| 6 | settle | LP island, streaming playback | 1.0 | 3.4 | ~18 h |
| 7 | standby | Modern Standby, Wi-Fi associated | 0.05 | 0.15 | ~395 h |

All watts are illustrative; 25 W is Intel's processor base power for the X7
358H and 70 Wh is Dell's battery figure.

Key invariants (enforced in `backend/tests/`):

- **The big cores sleep in every light phase** — `pCoresAwake` and
  `eCoresAwake` are 0 in idle, call, settle and standby, and no P-core or
  E-core region is lit; the foreground cluster is the island (or nothing).
- **P-cores wake only for bursts** — awake in exactly the `boot` and `burst`
  phases, always all four together. (The boot counts as a burst: firmware and
  sign-in do run on the big cores, and the tested claim is that they are asleep
  for everything light, not that they never run.)
- **The ring powers down with the big cores** — `ring-l3` is lit exactly when
  a P-core or E-core is awake.
- **Light-phase package power stays under 5 W** (the twin's stated,
  illustrative ceiling).
- **The energy ledger closes** — at every step, Wh drawn equals the running
  integral of package + platform watts over each step's duration; the day fits
  on one charge.
- **Runtime is charge divided by draw** — `hoursRemaining =
  batteryWhRemaining / systemWatts` on every step.
- **The burst is the honest cost** — the PL2 step holds the unique max
  `cycleCost` and the highest draw; one minute of it costs at least ten minutes
  of idle, and the whole burst (just over three minutes) costs more Wh than the
  half hour of idle.
- **Fans spin only with the big cores**; the **NPU lights only in the call**.
- **Geometry carries the lesson** — the ring spans every P-core and E-core
  cluster; the LP island sits on the compute tile but below and apart from the
  ring with a visible gap, beside the memory-side cache; the package is three
  separate tiles (compute, graphics, platform) and the LPDDR5X sits on the
  board, off the package; the battery is the largest thing drawn.

The signature tour step is `big-cores-sleep` (trace step 2, the idle desktop).

Cross-references: `DellAlienware/` (the plugged-in power path: adapter
handshake, budget, charge ramp — this twin is the other half, on battery),
`PhysicsClient/` (client-device physics: PL2 → PL1 burst-then-fade and battery
arithmetic as an interactive simulator), `DellProMaxPlus/` (another client
twin, whose discrete NPU is the opposite choice to this integrated one).

## Sources

- Dell newsroom, *Dell Technologies at CES 2026: XPS returns* — the 27-hour
  Netflix and 40+-hour local-video claims, and their test conditions (Core
  Ultra 7 355, 2K LCD, 16 GB, 250 / 150 nits).
- Dell XPS 14 (DA14260) product and tech-specs page — 70 Wh 3-cell battery,
  displays, 3x Thunderbolt 4, weight.
- Intel ARK, Core Ultra X7 358H and Core Ultra 7 355 — core counts, clocks,
  25 W base / 80 W max turbo / 15 W minimum assured power, NPU 50 TOPS, Arc
  B390 12 Xe cores.
- Chips and Cheese (Panther Lake at ITT 2025), HWCooling, PCWorld, TechPowerUp —
  tile layout, the LP E-cores off the ring with the ring and L3 able to power
  down, Thread Director placing work on the LP E-cores first.
- Windows Central (XPS 14 vs XPS 16) — memory speeds and prices.
- Notebookcheck, Tom's Guide, TweakTown — reviews and measured battery results.

Dell's battery-life figures are Dell's claims; reviewers' results range from
about 16.75 hours (Notebookcheck, Wi-Fi browsing) to 43 hours (1 Hz refresh,
150 nits), depending on conditions.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
