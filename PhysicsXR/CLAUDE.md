# PhysicsXR — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsXR — PowerEdge XR rugged-edge physics simulator

Physics app for product #2 of `physics_specs/10-additional-products.md`:
the **Dell PowerEdge XR-series** (XR8000 sled-based / XR4000 stackable
rugged edge servers). The one idea: **the R760Thermal engine with the
environment sliders unlocked to hostile ranges** — this app is a direct
adaptation of `DellPowerEdgeR760Thermal/` and keeps its wire pattern
(`POST /api/simulate` Scenario → Validation[] + SimState[] + LogEntry[] +
Summary; GET runs the default; pure AST-checked engine; frontend owns the
playback clock; Dell clean-design skin with dark instruments).

```
PhysicsXR/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsXR/frontend/  src/{api,types,level}.ts, App.tsx, components/{ThermalChassisView,BuildPanel,Instruments,StripCharts,LevelControl}.tsx
PhysicsXR/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsXR/scripts/start_all.sh` (backend :8040 background,
  frontend :5213 foreground). Stop: `./PhysicsXR/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsXR/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsXR/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8040`.

Key points beyond the R760Thermal pattern:

- **The environment model is the product** (`models.py`): `Environment`
  carries `inlet_c` (−25…65), `altitude_m`, `dust` (clean/moderate/heavy),
  `filter_months` (0–24), and `vibration` (none/roadside/vehicle);
  `ServerConfig` swaps the R760's heatsink/fan menus for `platform`
  (xr8000/xr4000, each with its own CPU tiers; XR8000 is 125/150/185/205 W, and the extended envelope is sourced at 195 W max TDP with dual PSUs), `thermal_config`
  (standard −5…55 °C / extended −20…65 °C — the extended envelope is a
  *select-config* rating, enforced as an error rule), and `drive_type`
  (ssd/hdd). Events add `set-filter-months`, `clean-filter`, and
  `voltage-sag` (value = % of nominal, seconds = duration).
- **Three rugged mechanisms in the engine** (`engine.py`, pure): filter
  fouling folds into the airflow-resistance penalty (same rpm → less
  CFM → the controller buys it back at the cubic price; `fouling_pct`
  in every state); vibration applies a flat throughput derate to HDD
  builds only (`storage_perf_lost_pct` — a tax, not a fault); the feed
  sags per event and `input_current_a = AC/V` is checked against a
  capacity-derived PSU input limit — the same sag rides through at idle
  and trips at load, and deep sags (<60% nominal) drop out immediately.
  The CPU inhales at its lane's *exit* (short-depth preheat), not the
  lane midpoint as in the R760Thermal engine.
- **Acceptance tests are the spec's scenarios** (`tests/test_engine.py`):
  Phoenix-vs-Fargo (one config: 52 °C pins fans/throttles, −15 °C leaves
  fans at floor), the-filter-nobody-changed (6 months heavy dust
  throttles in a heat wave a clean filter survives), brownout
  ride-through (idle rides, full load trips, deep sag kills), and the
  HDD-vibration tax — plus the two house identities (per-tick power
  balance, steady-state ΔT = DC/(ṁ·cp)).
- **The rated envelopes are documented facts, pinned as such**:
  `test_the_rated_envelopes_are_documented_not_estimated` requires the
  −5…55/−20…65 constants to carry Dell sources with `estimated=False`;
  everything else (fouling rates, vibration derates, fan curves, PSU
  margins) is a labeled estimate.
- **The chassis map draws the filter** (`anatomy.py`, 100×46, front at
  x=0): the dust filter is a first-class full-height region ahead of the
  drives — `test_the_filter_is_first_and_full_height` and the airflow-
  axis test pin filter → drives → 4 fans → PSUs. In the UI the filter
  darkens with fouling and click-to-change resets it; fans stay
  click-to-kill.
- Reading levels 1/3/5 authored on the anatomy overview, all six guided
  scenarios (Phoenix rooftop, February in Fargo, the filter nobody
  changed, brownout at the cell site, the HDD mistake, the mountain
  site), and all six Explain entries; `leveling.py` is the shared
  mechanism byte-for-byte.
- Copy spells out edge vocabulary (NEBS Level 3, MIL-STD tested — Dell's wording, RAN/vRAN,
  fronthaul, ride-through, derating) on first use. Cross-references:
  DellPowerEdgeR760Thermal (the template, in its native data hall),
  DellPowerEdgeR760, DellNativeEdge (managing the estate), and
  DellTelecomBlocks' spec (the narrative twin this gives physics to).

- **PowerEdge XR7620 (DCI-107)** is a third `platform`. Its restriction
  tables are data in `backend/app/xr7620_rules.py` on
  `twinkit.restrictions` (`ceiling_c(cfg, altitude_m)`); `lesson.py` adds the
  ceiling to the summary and the log after the engine has run, called from
  `main.py`. The engine never reads the tables. The cells come from the
  **Installation and Service Manual's web topics** (read 2026-12-10 as
  flattened text; table numbers are the manual's), not the technical guide,
  which Dell still refuses. Two readings are the twin's and must stay
  labelled: Table 6's 45 °C cell for the A100/A30/A800/Intel cards (could
  be 40 °C; `caveat()` says so on every line) and "no row = unrestricted".
  Matrices: `FRONT`, `FRONT_FULL` (full-length cards), `REAR` (no
  full-length card; rear with a card is not listed). The README lists the
  open points. `GET /api/anatomy?platform=xr7620` serves its own
  map on the same canvas. Adding a row is adding a `Cell` with its table
  number: `assert_matrix_sourced` fails on a cell without one.
- **What the dust costs (DCI-071)**: `fan_power_clean_w` and `fan_ceiling`
  on every `SimState`, from `clean_filter_fan_power` in the engine; drawn
  by `ThermalChassisView` with the pure helpers in
  `frontend/src/filterGrain.ts` (`npm test`). They are a what-if beside the
  power balance, never a term in it.
- The default trace was at 96% of its `budgets.json` ceiling after these two
  items; the ceiling was raised with DCI-074 and it now sits near 83%.

- **Spares kit (DCI-074)**: `backend/app/spares.py` (pure) behind
  `POST`/`GET /api/spares`, drawn by `SparesPanel.tsx`. It is a separate
  route so `/api/simulate` stays byte-identical; do not move it into
  `Summary`. Its constants are `SPARES_CONSTANTS` in that module, not in
  `constants.py`, for the same reason (`/api/constants` is pinned). Only the
  two Backblaze drive rates are published figures; the fan and supply rates,
  the wear rules and every price are estimates and must keep that label.
  The bodies the page posts are prebaked in `frontend/static.json`;
  `REGEN_FIXTURES=1 pytest tests/test_spares.py -k prebaked` rewrites them
  after a guided scenario or lab start changes. `MODEL.md` has the model.

- **Network airflow (DCI-298)**: `airflow_model: "network"` swaps the linear
  dead-fan rule for `twinkit/fannetwork.py` through `backend/app/fanwall.py`
  (normalised, plain numbers: the units check runs the engine on quantities,
  so percent and CFM conversions stay in the engine). Healthy network equals
  linear exactly, and fouling is mapped so dust costs the same in both; keep
  both true. All constants are estimates. `spec_fan_network.md`.
- **Site air (DCI-288)**: `rh_pct` on the environment turns on
  `backend/app/siteair.py`, which annotates the trace and summary **after**
  the engine (called from `main.py`); the engine must not compute humidity.
  Copper and silver carry different humidity exponents on purpose (ASHRAE's
  2011 paper). Lifetimes are illustrative and must keep that label.
  `spec_corrosion.md`.
- **Zone-first fan control (DCI-298 §5)**: `fan_zoning: "zone-first"` on the
  network model, one integral loop and one speed per duct; the XR7620 then
  carries a thermal lag per socket. `zoneRpmPct`/`zoneTempC` only in this
  mode. Labs 4 (`one-fan-down`) and 5 (`cold-or-running-spare`) were
  appended after the first three and measure their extras through
  `EXTRA_MEASURES`, so the first three labs' metrics are unchanged
  (`tests/test_zone_first.py`). Every duct's loop must keep answering its own
  part: holding the healthy duct after a failure shuts an XR7620 down.
- The network and the site air are opt-in and omitted from the wire at their
  defaults; an existing trace must not change. After changing either, run
  `twinkit/tests/test_fannetwork.py` and `test_corrosion.py`: each compares
  the library with an independent implementation under `tools/`.
- **Air density (DCI-320)**: `Environment.air_model: "ideal-gas"` is opt-in
  and goes through `_air_density`, the only place the engine takes a density.
  `PSU_SUPPLY` (DCI-275) keeps an unsourced 94% at full load, marked OPEN.

### ports.json entry (merge by hand)

```json
"PhysicsXR": { "frontend": 5213, "proxyDefault": 8040, "backend": 8040 }
```
