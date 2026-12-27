# PhysicsDisplay — guidance for this directory

Moved here from the repo-root `CLAUDE.md` so it is loaded only when work happens in this directory. The repo-wide rules (purity, reading levels, tours, smoke tests, static hosting) are in the root file.

## PhysicsDisplay — UltraSharp display physics simulator (physics suite, file 10 #7)

The smallest app in the physics suite, on purpose — spec file 10 calls the
display "a small module, not a full sim". Two panel personalities in one
engine: **edge-27** (U2723QE-class edge-lit 27″ 4K) and **miniled-32**
(UP3221Q-class 32″ with 2,000 mini-LED local-dimming zones). The one idea:
**panel power = max backlight × brightness × lit fraction**, and the lit
fraction only exists as a lever when the backlight has zones — dark
content is nearly free on mini-LED and saves nothing on the strip
(`test_dark_content_saves_on_miniled_not_on_edge` pins both halves).

```
PhysicsDisplay/backend/   app/{models,constants,engine,validation,anatomy,presets,leveling,main}.py + tests/
PhysicsDisplay/frontend/  src/{api,types,level,scenes}.ts, App.tsx, components/{MonitorView,Instruments,StripChart,LevelControl}.tsx
PhysicsDisplay/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./PhysicsDisplay/scripts/start_all.sh` (backend :8045 background, frontend :5218 foreground). Stop: `./PhysicsDisplay/scripts/stop_all.sh`.
- Backend tests: `cd PhysicsDisplay/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd PhysicsDisplay/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8045`. `POST /api/simulate` takes a Scenario (panel config + lifecycle assumptions + timed events: brightness/content/dimming changes, dock/undock a 90 W laptop, standby/wake); `GET /api/simulate` runs the default (CustomerSetup-compatible).

Key points beyond the R760Thermal pattern it copies:

- **Identities as pytest, house style**: power balance every tick (electronics + backlight + hub delivered + hub loss = DC; AC = DC ÷ η); **heat vs delivery** (heat = DC − delivered — docking a 90 W laptop jumps the wall meter ~100 W while room heat rises ~10 W, which is why the "220 W maximum" nameplate is mostly hub, not display); and **carbon closure** (embodied + use = lifetime, shares sum to 100 — the Circular Design rule applied to one product; `test_carbon_constants_are_cited_not_invented` requires every kgCO2e constant to cite a Dell PCF document and forbids estimated ones).
- **The embodied-vs-use contrast is a test**: at desk duty the monitor's use-phase share must exceed a business laptop's ~12% (Latitude PCF whitepapers) — a monitor's carbon lever is partly the brightness slider, a laptop's is service life. Cross-references `DellCircularDesign/initial_spec.md` for the portfolio ledger.
- **Fanless is pinned**: `test_there_is_no_cooling_region` — acoustics is one honest sentence (0 dBA by construction), the M12 module's degenerate case, never a gauge. The panel map's screen region must dominate the geometry (`test_the_panel_dominates_the_map`).
- **HDR is a burst regime**: lit zones overdrive at the UP3221Q's 1000-nit-peak/400-nit-SDR luminance ratio (the 400 is an assumption; Dell lists 1000 cd/m² typical); the HDR peak must exceed the SDR bright-field peak on both classes (`test_hdr_burst_exceeds_sdr_peak`).
- **The backlight has a ceiling (TI-032)**: `drive = min(requested, ceiling / (max × lit))` in `engine.held_drive`, per-class `*_backlight_ceiling_w`. The mini-LED's 82.5 W is an estimate (VESA DisplayHDR 1000's 600-nit long-duration floor over 1000), not a Dell figure; Dell's product page quotes a PetaPixel review saying 1000 nits sustained. Edge-lit ceilings sit at the HDR request and never bite. With local dimming off, HDR is held at the SDR level (model's choice). `peakNits`/`limited` are on the wire only when limited; `GET /api/hdr-window` (`app/hdr.py`) is the window-size curve.
- **Determinism reaches the pixels**: the UI's 200-cell zone grid (10× scale for the 2,000 real zones, labeled) is lit from a scene per content profile (`frontend/src/scenes.ts`, pure; DCI-061). The scene only orders zones; the count is `round(200 × litFraction)` from the trace, the undriven level comes from `zone_floor_fraction` via `GET /api/constants`, and the halo is a labelled illustration the engine does not model. A hash breaks ties only — no randomness on either side of the wire. `cd frontend && npm test` (node --test) pins the counts and monotone selection; `backend/tests/test_frontend_scenes.py` pins the lit fractions that test quotes against `constants.py`.
- Reading levels via the shared `leveling.py` byte-for-byte (1/3/5 authored on overview, region descriptions, scenario narration, Explain entries). Alias gotcha honored: carbon fields are `embodied_kg`/`use_kg`/`lifetime_kg` because `_kgco2e` camelizes to the unusable `Kgco2E`.
- **Four classes since DCI-062 / DCI-132**: `ipsblack-40` (U4025QW, 140 W hub, three 15 W downstream ports, `GET /api/link` link budget) and `ipsblack-27als` (U2725QE, ambient light sensor, `app/als.py`, `GET /api/als`). Both edge-lit per Dell's pages. Per-class constants go through `engine.CLASS_KEYS` / `class_value()`. New `DisplayConfig` and `SimState` fields use `exclude_if=None` so earlier scenarios and traces serialize byte for byte; keep it that way when adding fields. Tests: `tests/test_new_classes.py`; the fourth lab is `hub-140`.
- **Fifth class and the first viewer-side output (DCI-397)**: `ipsblack-27qhd` (U2724D: QHD, no laptop power, not HDR, has a sensor). `app/contrast.py` (pure) holds the ambient-contrast law; `GET /api/contrast` serves the table and curve. A class gets contrast fields only if `CLASS_KEYS[model]` has `"contrast"` and `"white"`, both read from its Dell page; adding them to an earlier class changes that class's traces and goldens. Reflectance (1%, band 0.5–2%) and the ordinary-IPS 1,000:1 are estimates and the UI says so beside the number. In the units check the room's light stays a plain number and `engine.NITS_PER_LUX` carries cd/m². Tests: `tests/test_contrast.py`.
- **Sixth class and the seat (DCI-312)**: `va-34c` (S3425DW: VA, 1800R, 65 W hub, two estimated USB-A ports, HDR sized to Dell's 40 W HDR on-mode figure, which the page prints as "40 kW"). `app/viewing.py` (pure) holds the exact edge-angle geometry and the estimated contrast-against-angle law; `DisplayConfig.seat_cm` / the `set-seat` event put `seatCm`, `edgeAngleDeg`, `edgeContrast`, `shareAbove1500` and their `flat…` twins on the wire, only when a seat is named and only on a class whose `CLASS_KEYS` entry has `"radius"`. `GET /api/viewing` serves the table and the per-seat profiles the strip under the monitor draws; the frontend's `viewingSketch.ts` only places things. In the units check the seat is cm, width and radius are mm and `engine.MM_PER_CM` joins them, so only pure ratios reach the trigonometry; `"°"` is a vocabulary row for the half-contrast angles. The `nameplate` rule (`validation.nameplate_check`) keeps every-port-loaded under Dell's 175 W. φh (25° VA, 50° IPS) is unsourced: replace it, do not tune it. Tests: `tests/test_viewing.py`.
- **Response matrix (DCI-313)**: `GET /api/response` (`app/response.py`, pure; data in `app/response_tables.py` from `scripts/gen_response_tables.py`, `--check`) is the `va-34c` grey-to-grey matrix on `twinkit.lcresponse`'s estimated VA cell, Dell's three settings drawn as overdrive strengths 0 / 0.5 / 1 (estimates). It touches no trace, scenario, lab or units SPEC. Dell's 5 / 3 / 1 ms are quoted from its page (read 2026-12-26). Tests: `tests/test_response.py`.
- Copy spells out display vocabulary (backlight, local dimming/FALD, edge-lit, nits, HDR, USB-C PD, embodied carbon, PCF) on first use; wattages/timings illustrative, PCF figures class proxies.
