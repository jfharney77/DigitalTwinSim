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
backend/   app/{models,anatomy,engine,scenarios,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl,
           ScenarioPicker,CarriedTable,TrustStrip}.tsx, trustStrip.ts + test/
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
- `GET /api/poweron?scenario=hpm-replaced|scm-replaced` serves a board
  replacement, `GET /api/scenarios` lists them, an unknown id is a 404.
  UI: the picker above the map, `#scenario=<id>` (with `&phase=` / `&step=`).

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

## The two repairs

`app/scenarios.py`. Phases `fault → standby-only → pull → fit → scm → verify →
inventory → os`, with two `restore` steps before `os` in `scm-replaced`. Each
step carries `carried`, a list of items with `staysWith` (`server`, `restored`,
`old-board`, `unknown`) and `basis`; every sourced row links its page.

| | Processor board (HPM) replaced | Management card (DC-SCM) replaced |
|---|---|---|
| Comes out | nearly every module, the DC-SCM included | DC-SCM and rear risers |
| BIOS, iDRAC firmware | stay on the DC-SCM | leave with the card; update afterwards |
| TPM | stays (soldered to the DC-SCM); Dell still asks for the recovery key | leaves with the card |
| Service Tag, licence, settings | unknown | restored by Easy Restore (settings need CSIOR) |

Tests (`test_scenarios.py`): unverified host watts is 0 on every step of both;
no host watt until `verify` is done; in the HPM repair the DC-SCM is lit on
every step with AC and never powered while its board is out.

Illustrative or assumed: all watts and times; that an HPM fault leaves the
standby path to the DC-SCM intact; that the server is down when the DC-SCM
fails; that nothing can raise the main rails without a DC-SCM; that a volume
sealed to the old TPM needs its recovery key; that AC is removed for the
DC-SCM swap. iDRAC10 cannot log anything while the HPM is out, because the
DC-SCM is powered through it and Dell's procedure unplugs it.

Two wording conflicts in the pages read. The iDRAC10 guide says replacing the
HPM does not initiate Easy Restore, then a few lines on lists what Easy Restore
restores "after you replace the system board", which the R770 manual uses as
another name for the HPM; the twin follows the explicit HPM sentence. The HPM
removal page asks for a TPM recovery key although the manual says the TPM is
soldered to the DC-SCM; the twin shows both.

Tour: seven beats, 200 s, signature step `trust-before-power`, pinned to the
trace step labelled "Host firmware verified before the host gets power".

## The trust-gate strip

Under the floorplan (and under the tour's `trust-before-power` beat) the
power-on trace is drawn on its own clock, 0 to 300 s (DCI-256). The DC-SCM has
a thin lane scaled to its own maximum (20 W); host plus peripherals are stacked
in a tall lane scaled to theirs (620 W). The green gate line is at 74 s, the 15
module chips fill at 86 s, and the first host watt is at 92 s: the DC-SCM runs
alone for 90 s, and the host stays dark for 18 s after it is verified. The
strip is not drawn for the two repairs.

`src/trustStrip.ts` derives every number from the trace and throws if the host
draws at or before the gate or the clock does not advance. `npm test` checks
it on a fixture that `backend/tests/test_trust_strip.py` keeps equal to the
engine. All times and watts are illustrative, and the strip says so.

## Memory training from the DIMMs fitted

`app/training.py` (DCI-260) sets the length of the training step: channels
train in parallel, the ranks on a channel take turns, so the fullest channel
decides. `T = 20 s + 25 s x ranks per channel`, or 10 s when saved results are
reused.

| DIMMs | Ranks per channel | Full training | Saved results reused |
|---|---|---|---|
| 16 single-rank | 1 | 45 s | 10 s |
| 16 dual-rank | 2 | 70 s | 10 s |
| 32 single-rank | 2 | 70 s | 10 s |
| 32 dual-rank (the default trace) | 4 | 120 s | 10 s |

At 12 reboots a year the default build saves 22 minutes by reusing results.

`GET /api/training` serves the table. `GET /api/poweron?dimms=16|32&ranks=1|2&warm=0|1`
re-times the trace; any other value, or a population with a repair scenario,
is a 404. `test_training.py` pins that the default trace is unchanged, that
time rises with ranks, that empty channels do not shorten it, that saved
results beat every full run, and that only the clock, the training dwell and
the prose of the training and last steps move.

All three constants are estimates fitted to the trace's illustrative 120 s.
No Dell or Intel source was read for them. The R770 BIOS setting that reuses
saved training has not been confirmed, so the page names none. Watts do not
change with the population.

## What is sourced and what is not

Sourced (URLs in the anatomy `sources`): the processor, memory, drive, PSU,
fan, OCP and PCIe figures (StorageReview, ITPro); DC-MHS adoption, HPM,
M-XIO risers, PICPWR, the BOSS-N1 DC-MHS card (StorageReview); the T-shaped
board, the DC-SCM in a rear OCP position, hot- and cold-aisle builds (ITPro);
iDRAC10 on the DC-SCM, the DC-SCM holding BIOS and control FPGA logic,
Nuvoton Arbel with four cores and 2 GB, OpenBMC base, hardware root of trust,
licence tiers (Dell support article 000348267).

Sourced for the two repairs (2026-12-12; URLs in `sources.json`): the R770
manual's HPM removal, DC-SCM installation, Easy Restore and TPM pages (dell.com,
read through a fetch tool that summarises), and the iDRAC10 User's Guide 1.10.xx
of December 2024 (a reseller's copy, text extracted). The manual's "Installing
the HPM board" and "Removing the DC-SCM board" pages were not read.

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
