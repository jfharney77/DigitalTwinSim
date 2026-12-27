# DellPowerEdgeR770 — DC-MHS modular server digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge R770**: a 2U, two-socket Intel Xeon 6 rack server (up to 86 P-cores
or 144 E-cores per processor, 32 DDR5 slots, up to 40 E3.S NVMe drives,
iDRAC10, rear or front I/O) and the successor to the R760 that
`DellPowerEdgeR760/` models. StorageReview's April 2025 review calls it
Dell's first full adoption of the Open Compute Project's **DC-MHS** (Data
Center Modular Hardware System).

The one idea: **the motherboard stops being the server.** The board that
carries the processors and memory is a host processor module (HPM). The
management controller is not on it: iDRAC10 lives on a separate card, the
DC-SCM (Datacenter-ready Secure Control Module), which by Dell's account
also holds the root of trust and the BIOS, and joins the HPM through one
standard edge connector, the DC-SCI. The trace shows what that buys at
power-on. Standby power wakes the DC-SCM alone; iDRAC10 boots there, verifies
the host firmware and identifies every module; only then do the main rails
energize the HPM. The module that decides whether the server may start is
not the module being started.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
           public/r770-modules.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8054 background, frontend :5227
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build` (install with
  `npm install --workspaces=false` so the repo-root lock is left alone).
- Vite proxies `/api` → `http://localhost:8054`. Trace endpoint is
  `GET /api/poweron` returning `PowerOnResponse`. Pages: `/` (trace),
  `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, plus
  `#phase=<name>` / `#step=N` deep links.

Phases: `off → standby → scm → verify → inventory → poweron → post → boot → os`
(ten steps; `post` has two: memory training, then PCIe enumeration).

Counters on `PowerOnState`: a power ledger by module, `scmWatts` +
`hostWatts` + `peripheralWatts` = `powerWatts`; `firmwareVerified`; the hero
counter **`unverifiedHostWatts`**, the host's draw while its firmware is
unchecked, which exists to be 0; `modulesIdentified` (0 → 15); `fanPercent`.

Key invariants (enforced in `backend/tests/`):

- **Trust before power** — `firmwareVerified` turns true in the `verify`
  phase, strictly before the first step with `hostWatts > 0`, and never turns
  false again. `unverifiedHostWatts` is 0 on every step, and it is computed
  from the ledger by `unverified_host_watts()`, which a test shows returns
  the host's draw when verification has not happened.
- **The management module wakes first and alone** — from AC until `poweron`
  the only watts are the DC-SCM's, the fans are still, and before `inventory`
  only the supplies, the DC-SCM and the DC-SCI are lit. No processor or
  memory region lights before the main rails.
- **The ledger closes** — the three module terms sum to the total exactly,
  every step. The DC-SCM stays at or under 25 W (illustrative ceiling) and is
  lit on every step after AC.
- **Every module is identified before power-on** — `modulesIdentified` is 0,
  then 15, and `MODULES` covers every region on the map except the DC-SCI,
  which is a joint and not a module.
- **Memory training is the longest stage** — unique max `cycleCost`. DC-MHS
  does not shorten it; processors and memory are one module.
- **Geometry carries the lesson** (`test_anatomy.py`): the DC-SCM is drawn
  strictly outside the HPM; exactly one connector region lies between the
  HPM's stem and the DC-SCM and nothing else sits in that gap; the DC-SCM is
  smaller than either processor; the HPM is a T whose stem runs between the
  two supplies in the rear corners (ITPro's description); every plug-in card
  sits behind the stem and reaches the rear face; drives, fans, HPM in
  airflow order. The canvas is the R760 twin's 100 × 46.

Tour: seven beats, 200 s, signature step `trust-before-power`, pinned to the
trace step labelled "Host firmware verified before the host gets power".

## What is sourced and what is not

Sourced (URLs in the anatomy `sources`): the processor, memory, drive, PSU,
fan, OCP and PCIe figures (StorageReview, ITPro); DC-MHS adoption, HPM,
M-XIO risers, PICPWR, the BOSS-N1 DC-MHS card (StorageReview); the T-shaped
board, the DC-SCM in a rear OCP position, hot- and cold-aisle builds (ITPro);
iDRAC10 on the DC-SCM, the DC-SCM holding BIOS and control FPGA logic,
Nuvoton Arbel with four cores and 2 GB, OpenBMC base, hardware root of trust,
licence tiers (Dell support article 000348267).

Not published in the sources read, and said so in the copy:

- The step-by-step power sequence. Dell documents the parts (root of trust,
  BIOS on the DC-SCM); the order verify → inventory → main rails is this
  twin's reading of that design.
- Which DC-MHS HPM outline the R770's board follows, and whether its power
  supplies follow M-CRPS.
- How many parts the rear-I/O and front-I/O builds share.
- Every wattage and timing (illustrative), and the module count of 15, which
  is a count of the drawn build.

Cross-references: `DellPowerEdgeR760/` (the predecessor, same canvas, same
longest stage), `DellIDRAC/` (iDRAC9, soldered to the motherboard, and the
bring-up this twin's `scm` phase compresses into one step),
`DellPowerEdgeR760Thermal/` (what the fans do once it is running),
`DellFortZero/` (hardware root of trust as a zero-trust pillar),
`DellIR7000/` and `PhysicsCDU/` (the loop behind the liquid-cooling option).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
