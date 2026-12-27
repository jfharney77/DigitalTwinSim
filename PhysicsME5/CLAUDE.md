# PhysicsME5 — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsME5 — PowerVault ME5 RAID physics simulator

The physics-suite treatment of Dell's entry SAN (product #3 of
`physics_specs/10-additional-products.md`), built on the R760Thermal
scenario→trace template: `POST /api/simulate` takes a Scenario (array
config + workload dials + timed events) and returns Validation[] +
SimState[] trace + LogEntry[] + Summary; GET runs the default. The one
idea: **the perfect first storage sim** — classic RAID with nothing else
in the way (no dedupe; the real ME5 has auto-tiering, which the model omits), so the write-penalty and
rebuild-window arithmetic is the whole show and the bigger arrays'
machinery becomes legible by contrast.

```
PhysicsME5/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsME5/frontend/  src/{api,types,level}.ts, App.tsx, components/{ArrayView,BuildPanel,Instruments,StripCharts,LevelControl}.tsx
PhysicsME5/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsME5/scripts/start_all.sh` (backend :8041 background,
  frontend :5214 foreground). Stop: `./PhysicsME5/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsME5/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsME5/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8041`.

Key points beyond the R760Thermal pattern:

- **Time is minutes, not seconds** — `Scenario.tick_minutes` (1–120)
  coarsens the timestep because storage time is long: a 20 TB spindle
  rebuild is ~a week, and one run must hold the whole window. Interactive
  clicks (fail a drive, fail a controller) become timed events, engine
  stays pure (AST-checked, `random` banned).
- **Two conservation identities asserted per tick** (`test_engine.py`,
  house style): the IOPS ledger — backend disk I/O = reads×read_cost +
  writes×write_penalty (penalties 2/4/6 by RAID level, the classic
  arithmetic pinned in `test_model_data.py`) — and the capacity ledger —
  raw = usable + protection overhead + spares, exactly.
- **Signature acceptance tests**: R10 vs R6 on identical drives serve
  write IOPS exactly 3× apart under saturation; a 20 TB rebuild takes
  days and scales linearly with drive size; the risk gauge prices RAID 5
  far above RAID 6 inside the window; a second mid-rebuild failure kills
  R5 but not R6; controller failover survives at the price of a halved
  front-end ceiling and write-through cache; all-flash saturates against
  the *controller* ceiling, not the drives (latency rides
  max(disk queue, front-end queue)). RAID 10's second failure is
  deliberately the unlucky mirror, logged as such.
- **Enclosure map** (`anatomy.py`, 100×40): 24 uniform drive slots on
  top (`test_the_enclosure_is_24_slots_and_dual_everything`), dual
  controllers + mirrored cache + dual PSUs below; cache state flips to
  `write-through` when a controller dies. `ArrayView.tsx` paints regions
  by state string and draws a per-slot rebuild progress bar.
- **Constants discipline**: every constant in `constants.py` carries
  units + source; drive IOPS/rebuild rates/controller ceiling are
  estimates and say so; Dell's 640K-IOPS launch claim (via TechTarget,
  not a spec-sheet line) is carried halved per controller.
- Reading levels 1/3/5 authored on the overview, all six guided
  scenarios, and every explain entry (leveling.py byte-identical to
  the shared mechanism; resolution in `main.py` only).
- Copy spells out storage vocabulary (IOPS, RAID levels, hot spare,
  write-through, rebuild window, active-active) on first use;
  IOPS/rates/timings are illustrative. Cross-reference: PowerStore/
  PowerMax twins (the machinery this sim omits on purpose), PowerFlex
  (the no-controller counterargument), PowerProtect (where backups go
  when the window loses).
- **Rebuild fan-in (DCI-046).** `SimState.rebuild_target` /
  `rebuild_replaces` / `rebuild_reads` name the running rebuild's drives;
  `engine.rebuild_read_set` and `mirror_partner` decide them (parity reads
  every survivor, a mirror reads its partner; pairing by position is a
  convention). The engine tracks `members` / `missing` / `replaces`, so one
  failure can never be rebuilt twice: a fresh drive nobody is waiting for
  becomes a spare. `ArrayView` draws the lines and the caption under the map.
- **Write cache (TI-141).** `engine.write_cache_step` is the pure dirty-level
  rule. `SimState.read_latency_ms` / `write_latency_ms` / `write_cache_mode` /
  `cache_dirty_pct`; `latency_ms` is the mix by read share. Write-back needs
  two live controllers. It never changes served or backend I/O. Lab latency
  lines grade peak read latency. Ack time, cache size and rounds are estimates.
- **Durability (DCI-008).** `twinkit/durability.py` (lifted from
  `app/durability.py` on 2026-12-10, shared with DellPowerScale) is a pure Markov-chain
  solver (subtraction-free state elimination); `engine.durability_of(cfg)`
  fills `Summary.durability`. Read `MODEL.md` before touching a rate. The
  exposure index is kept beside it. `tests/test_trace_pins.py` pins every
  pre-existing trace over its old fields; new fields are additions.
- **ADAPT (DCI-089).** `raid_level="adapt"` with `adapt_width` 8 or 16: no
  designated spares (a validation error), two drives of spare space,
  usable (n−2)C·k/(k+2), rebuild rate (survivors × b)/(k+1) with b the
  rebuild constant read per drive. The engine keeps ADAPT's own state
  (`spare_space`, `adapt_queue`, `adapt_active`, `adapt_waiting`); a rebuilt
  drive stays `failed` and leaves the group, so `drives_serving +
  drives_failed <= group` for ADAPT only. `SimState.rebuild_distributed`
  marks the rebuild with no target. `allocated_pct` (quick rebuild) scales
  every level's window. Durability is the RAID 6 chain with ADAPT's repair.
- **SSD read cache (DCI-094).** `app/readcache.py` (pure): bucketed Zipf,
  Che's characteristic time by Newton on log T. `engine.ReadCache` memoises
  hit ratios by page count; the cache is warm at t = 0 and emptied by
  `fail-controller` / `restore-controller`. With `read_cache_tb = 0` every
  cache field is zero and every old trace is unchanged
  (`tests/test_trace_pins.py`). Lab four, `smallest-read-cache`.
- **Drive model (DCI-278).** `app/hddmodel.py` (pure) serves `GET /api/drive-model`
  from `twinkit/hdd.py`: seek curve, zoning, SPTF queueing, fork-join chunk reads
  on RAID 6. The simulated tables are pinned in the module (`recompute_*` rebuild
  them); `tools/hdd_stripe_tables.py` is the independent check. No constant moved.
  Read `spec_hdd_positioning.md` first.
- **Queue depth (DCI-278, 2026-12-26).** `ArrayConfig.queue_depth` (None by default,
  dropped from the wire when None by a model serializer) makes a 7.2k array read
  `app/queuedepth.py`: ceiling `IOPS(q)` from the pinned 4 KiB series and a
  birth-death time at the drive. Unset is the old path, byte for byte; the copy of the
  series is pinned to `hddmodel.PINNED_IOPS` in `tests/test_queue_depth.py`.
