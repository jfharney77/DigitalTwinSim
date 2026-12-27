# DellPowerSwitchZ9964F — Tomahawk 6 AI-fabric digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerSwitch Z9964F-ON** (3U, air-cooled) and **Z9964FL-ON** (2U ORv3, 100%
direct liquid cooled): one Broadcom Tomahawk 6 at 102.4 Tb/s, cut as 64 ×
1.6TbE, 128 × 800GbE, 256 × 400GbE or 512 × 200GbE, running Enterprise SONiC
Distribution by Dell Technologies and set up by SmartFabric Manager for
SONiC. Dell announced both at SC25 (November 17, 2025) for global
availability in the second half of 2026; we could not confirm general
availability as of September 2026.

The one idea: **radix removes a tier.** Split into 512 ports of 200 Gb/s, the
switch's radix lets a non-blocking two-tier leaf/spine reach
k² / 2 = 131,072 endpoints. A 51.2 Tb/s chip at the same link speed has
radix 256 and a two-tier ceiling of 32,768; past that it needs a third tier.
At 131,072 endpoints that is 768 switches, three switch hops and 524,288
link ends here, against 2,560 switches, five hops and 786,432 link ends for
the lower-radix design. The trace carries both fabrics on every step, and
every number is computed from the endpoint count.

It is distinct from its two network siblings: `DellPowerSwitchSN6000/`
proves losslessness under congestion, and `DellPowerSwitchE3200/` boots a
campus switch through ONIE. This twin is about how many switches a packet
has to cross, and how many you have to buy.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{FabricView,AnatomyPage,
           CatalogPage,UseCasePage,FabricControls,FabricCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8052 background, frontend :5225
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8052` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/fabric` returning `FabricResponse` (the trace
  plus the `arithmetic` constants it was computed from). Pages: `/`
  (trace), `#anatomy`, `#components`, `#usecases`, `#tour`,
  `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

## Phases

`off → power → nos → breakout → linktrain → fabric → scale → steady`. The
first half is one switch: power and cooling, SONiC takes the ASIC, the
breakout sets radix 512, 512 lanes train. The second half is the fabric
SmartFabric Manager builds from it, grown through 16,384 → 32,768 →
65,536 → 131,072 endpoints.

## The arithmetic (`app/engine.py`, pinned in `tests/test_engine.py`)

- Radix k = chip capacity ÷ link speed: 102.4 Tb/s ÷ 200 Gb/s = 512;
  51.2 Tb/s ÷ 200 Gb/s = 256.
- Non-blocking folded Clos ceiling in t tiers: k · (k/2)^(t−1). Two tiers:
  k²/2 = 131,072 (k = 512) or 32,768 (k = 256).
- Switches for N endpoints: 2N/k per lower tier plus N/k on top,
  (2t − 1)·N/k. Links: t·N. Worst-case switch hops: 2t − 1.
- Link ends ("optics"): one transceiver per 200 Gb/s link end, 2·t·N. Real
  builds put eight 200 Gb/s links on one 1.6T module and use copper for
  short endpoint runs; that changes the absolute count, not the comparison.
- Switch power: switch count × Dell's listed maximum per switch (Z9964F-ON
  4,987 W; Z9864F-ON 2,848 W, Dell quick reference guide). A nameplate
  ceiling, not a measured draw; optics excluded.

Dell's own comparison claims 66.7% fewer switches and 40% fewer optics for
two tiers against three (Dell blog; NAND Research reports 67% / 40%). The
twin's per-link arithmetic gives 70% and a third at 131,072 endpoints. Dell
has not published its assumptions, so the copy labels both.

## Key invariants (enforced in `backend/tests/`)

- **Tiers is two at the target scale** — the final build is 131,072
  endpoints, exactly 512²/2, on two tiers, three hops, 768 switches; the
  real fabric never needs a third tier on any step.
- **The ceiling is exact** — `tiers_needed(512, 131_072) == 2` and
  `tiers_needed(512, 131_073) == 3`; the same boundary at 32,768 for k = 256.
- **The counterfactual grows a tier exactly past its ceiling** — `cfTiers`
  is 2 up to 32,768 endpoints and 3 beyond, and the ghost tier on the map is
  lit on exactly those steps.
- **Every counter is the arithmetic** — switches, link ends, hops and power
  are recomputed in the test from the endpoint count, for both fabrics.
- **The radix is set by breakout before any fabric exists** — `breakoutPorts`
  is 0, then 512 from the `breakout` step on.
- **Link training is the longest stage** (unique max `cycleCost`) — the
  honest cost of radix: 512 link ends per switch to train, cable and watch.
- **The manager builds the fabric and leaves the data path** — SmartFabric
  Manager is lit in exactly the `fabric` and `scale` phases.
- **Geometry carries the lesson** — tiers vertically ordered (ghost over
  spines over links over leaves over pods, the opened switch below); the
  ghost tier spans every spine; the manager is smaller than any switch and
  beside the spine tier. `FabricView.tsx` derives the leaf/spine mesh, the
  leaf-to-pod drops and the ghost's would-be uplinks from region data.

The tour's signature step is `two-tiers-not-three`, pinned to the trace step
labelled "Two tiers, not three: 131,072 endpoints on 768 switches".

Cross-references: `DellPowerSwitchSN6000/` (the Spectrum-X fabric that proves
losslessness under congestion), `DellQuantumX800/` (InfiniBand, lossless by
credits), `DellPowerSwitchE3200/` (the campus switch and ONIE),
`DellPowerEdgeXE9680/` (the per-GPU NICs this fabric joins), `DellIR7000/`
and `PhysicsCDU/` (the liquid loop the Z9964FL-ON plugs into).

## The optics and the fan wall (DCI-158)

`GET /api/thermal` and a panel on the trace page: how hot the 64 OSFP224
modules run on the air-cooled Z9964F-ON and what its fans pay, by inlet
temperature and airflow direction. With the ports facing the cold aisle the
optics breathe inlet air; facing the hot aisle they breathe air the ASIC,
supplies and fans have already heated, about 11 K warmer. At 27 °C inlet the
fans need about 105 W one way and 325 W the other; the hot-aisle direction
stops at 35.3 °C inlet, the cold-aisle one at 45 °C. Across the twin's
131,072-endpoint fabric (768 switches) the wrong direction costs about
1,480 MWh a year. The liquid-cooled FL has no fan wall: Dell's two maximum
figures differ by 780 W, which is the worst case (the model's 766 W at 35 °C
facing the hot aisle); at 27 °C facing the cold aisle the saving is 105 W of
fans, and the FL's coolant side is not modelled. Every input except Dell's
two power figures and the port count is an estimate, shown with its source
in the panel. Model, proofs, table and deviations:
[`spec_thermal.md`](spec_thermal.md).

## Parts as failures (TI-063)

`GET /api/reliability` (`backend/app/reliability.py`, pure) and a panel under
the counters read the 131,072-endpoint build's switches and link ends as
failure sources, and each leaf as a blast radius. The switch MTBF (200,000 h),
link-end MTBF (5,000,000 h) and 4 h replacement time are **estimates**: Dell's
spec sheets refused our fetch (HTTP 403, 2026-12-12) and nothing read gives a
figure. Sliders move both MTBFs.

| | Two tiers (512 ports) | Three tiers (256 ports) |
|---|---|---|
| A switch fails every (est.) | 260 h | 78 h |
| A link end fails every (est.) | 9.5 h | 6.4 h |
| Job stops a week, every failure counted (est.) | 18.3 | 28.6 |
| Job stops a week, only cut-offs counted (est.) | 9.2 | 9.7 |
| Endpoints behind one leaf | 256 | 128 |
| Endpoint-hours lost to leaf failures a year (est.) | 22,964 | 22,964 |

Two results hold at any MTBF: failures of each kind of part arrive in
proportion to its count (switches 2,560/768, link ends 1.5), and with equal
per-switch rates the leaf-failure endpoint-hours are equal. The two "job
stops" rows are bounds. A failed spine or leaf-to-spine link removes paths,
not endpoints, so the lower row leaves them out, and the two designs then
differ by little because both have the same 262,144 access link ends. Link
ends are counted per 200 Gb/s link; a 1.6T module carries eight.

## Sources

- Dell press release, Nov 17, 2025 — "Dell Technologies Accelerates
  Enterprise AI with Powerful, Automated Solutions" (102.4 Tb/s, >100,000
  accelerator chips, SONiC + SmartFabric Manager, 2H26 availability). The
  release writes "terabytes/second"; the chip's capacity is 102.4 terabits
  per second.
- Dell Networking Quick Reference Guide (last update Aug 2026) — form
  factors, port modes, buffer, latency, power for Z9964FL-ON / Z9964F-ON /
  Z9864F-ON.
- Dell blog — "Power Your AI Future: How Dell PowerSwitch Unlocks Next
  Generation AI Network Performance and Scale" (radix 512 at 200GE, two-tier,
  66.7% / 40% claims). The page returned 404 to our fetcher; its content was
  confirmed through search snippets only.
- Network World, Nov 18, 2025 (article 4092476) — SC25 coverage.
- Broadcom, June 3, 2025 — "Broadcom Ships Tomahawk 6"; Broadcom BCM78910
  product page; ServeTheHome and Network World (article 4001239) on
  Tomahawk 6 SerDes options (512 × 212.5G PAM4 or 1,024 × 106.25G) and
  100,000+ XPUs two-tier at 200 Gb/s per link.
- NAND Research note on Dell's SC25 AI Factory update (multi-plane two-tier
  past 100,000 GPUs; 67% / 40%).

Timings are illustrative. The schematic `frontend/public/z9964f-fabric.svg`
is drawn by this project and is not a Dell product image.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
