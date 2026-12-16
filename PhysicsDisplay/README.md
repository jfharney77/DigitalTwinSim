# PhysicsDisplay — Dell UltraSharp display physics simulator

Product #7 of `physics_specs/10-additional-products.md` (Archetype A-lite
+ F), deliberately the smallest app in the physics suite — the spec calls
the display "a small module, not a full sim", and this app takes that at
its word: one page, one panel, one idea.

**The one idea:** panel power = maximum backlight × brightness × lit
fraction — and whether the *lit fraction* matters at all is a hardware
question. An edge-lit strip (U2723QE-class, "edge-27") lights the whole
field no matter what the picture shows; a mini-LED array (UP3221Q-class,
"miniled-32", 2,000 local-dimming zones) lights only what the content
needs. Dark mode saves real watts on one and almost none on the other.
The tests pin both halves.

Around that sit three honest satellites:

- **The hub is most of the nameplate.** The "220 W maximum" monitor is a
  display of a few tens of watts (Dell lists 25.9 W on-mode; the model
  reaches ~38 W at full brightness) plus a 90 W USB-C laptop charger
  with conversion loss.
  Delivered watts leave over the cable: `heat = DC − delivered`, asserted
  per tick alongside the suite's power-balance identity
  (`electronics + backlight + delivered + loss = DC`, `AC = DC ÷ η`).
- **Acoustics = silence.** No fans, no pumps, nothing moving — the M12
  module's degenerate case, shipped as one sentence and a pinned test
  (`test_there_is_no_cooling_region`), not a gauge.
- **The lifetime-carbon ledger.** Embodied carbon from Dell's PCF
  datasheets (27″ and 32″ class proxies), use-phase computed from the
  scenario's duty cycle and grid intensity, with the Circular Design
  closure rule as pytest: embodied + use = lifetime, shares sum to 100.
  The instructive contrast with a laptop (use-phase 12% of lifetime,
  per Dell's Latitude E7440 PCF whitepaper) is also a test: at desk duty the
  monitor's use share must exceed it. The portfolio version of this
  ledger is `DellCircularDesign/initial_spec.md`.

## Two Thunderbolt hub classes (DCI-062, DCI-132)

Two more classes run on the same equation. Both are edge-lit: Dell's
product pages list "LED Edgelight System" for each, so dark content saves
nothing on them, as on the edge-27.

- **ipsblack-40**, the U4025QW class: a 40-inch 5120 × 2160, 120 Hz curved
  panel with a 140 W Thunderbolt 4 hub (USB PD Extended Power Range) and
  three 15 W downstream ports. The ledger gains the downstream ports:
  `electronics + backlight + hub_out + downstream + hub_loss = DC`, with
  `hub_loss = (hub_out + downstream)(1/η_hub − 1)` and
  `heat = DC − hub_out − downstream`. The default scenario reproduces
  Dell's 39.50 W operating figure at the wall (39.55 W); the 12.0 W / 30.4 W
  electronics and backlight split is the model's estimate. `GET /api/link`
  gives each input's raw active-pixel rate against its link's payload:
  5120 × 2160 × 120 Hz is 39.81 Gb/s at 10 bits and 31.85 Gb/s at 8,
  against 25.92 Gb/s for DisplayPort 1.4 and 42.67 Gb/s for HDMI 2.1 FRL,
  before blanking. The UI prints "DSC" only for the DisplayPort input,
  where Dell's page names it; for HDMI and Thunderbolt it says Dell does
  not state. Scenario `hub-140`, lab `hub-140`.
- **ipsblack-27als**, the U2725QE class: 27-inch 4K, 140 W hub, and an
  ambient light sensor. With Auto Brightness on, the room sets the
  backlight: `ambient_lux`, `auto_brightness`, `als_range` (Low, Mid, High)
  and the `set-ambient` / `set-auto-brightness` events. Dell publishes no
  curve, so the lux-to-brightness law (`app/als.py`, `GET /api/als`) and
  the 2 s lag are estimates and badged in the UI. On Mid, electronics plus
  backlight settle at 15.0, 19.5, 25.5 and 39.0 W at 0, 100, 300 and
  1,000 lux, against 31.5 W at the fixed 75%: the sensor saves power in a
  dim room and spends it by a window. Scenario `day-at-a-desk`. The
  U4025QW's page also lists an ambient light sensor, so the same law runs
  on that class too.

The new config and trace fields are left off the wire when unused, so every
earlier scenario and trace serializes as before. Above 100 W the twin warns
that the laptop must negotiate EPR; the 100 W limit without EPR is the USB
PD standard's, not read from a Dell page. Embodied carbon for both new
classes uses the nearest published PCF class (P3424WE for the 40-inch
curved, S2722QC for the 27-inch), because Dell's U4025QW and U2725QE PCF
datasheets returned HTTP 403 when read.

Not used, and why: the U2725QE's Pon (27.5 W), TEC (92 kWh) and networked
standby (1.5 W) come from a user's-guide mirror the spec cited; neither
Dell product page lists them and Dell's own guide was not reached, so they
are not in the twin. The same goes for the 90 W fallback without EPR and
the 28 V/5 A profile.

## Run

```
./PhysicsDisplay/scripts/start_all.sh   # backend :8045 background, frontend :5218 foreground
./PhysicsDisplay/scripts/stop_all.sh
```

- Backend tests: `cd PhysicsDisplay/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd PhysicsDisplay/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8045` (`API_TARGET` overrides).
- `POST /api/simulate` takes a Scenario (panel config + lifecycle
  assumptions + timed events); `GET /api/simulate` runs the default.
  Other endpoints: `/api/anatomy`, `/api/constants`, `/api/presets/models`,
  `/api/scenarios`, `/api/explain`, `/api/hdr-window`, `/api/levels`, `/api/health`.

## Architecture

The R760Thermal template, scaled down: pure engine
(`backend/app/engine.py`, AST-checked — no fastapi/time/random/IO),
constants with units + source and estimates flagged through to the UI
(`constants.py`), validation rules with citations (`validation.py`), a
panel map as backend data (`anatomy.py` — the screen must dominate the
geometry, pinned), guided scenarios + Explain mode (`presets.py`), and
the repo-shared reading-level mechanism (`leveling.py`, byte-for-byte;
levels 1/3/5 authored on the teaching prose). The frontend owns only the
playback clock; mid-run actions (sleep, dock a laptop) become timed
events, keeping every run reproducible.

The mini-LED zone grid in the UI draws 200 cells for the 2,000 real zones
(10× scale, labeled on the drawing). Each content profile has a small
scene behind it (`frontend/src/scenes.ts`: a night sky with subtitles, a
window on a dark desktop, a spreadsheet, a sunset with the sun in frame).
The scene orders the zones brightest first; the number lit is
`round(200 × litFraction)` from the trace, so the drawing cannot disagree
with the watts, and where a scene and a lit constant disagree the constant
wins. Undriven zones sit at a level derived from `zone_floor_fraction`
(read from `GET /api/constants`). A lit zone whose own pixels are mostly
black is drawn with a halo. The scenes and the halo are illustrations:
the engine models neither. Nothing is random on either side of the wire;
`npm test` in `frontend/` checks the counts and that a zone lit at one
count stays lit at the next.

## The HDR peak is a window figure

The backlight has a ceiling: `drive = min(requested, ceiling / (max × lit))`.
On the mini-LED class the ceiling is 82.5 W, so 1000 nits holds up to a 60%
window and a full white field gets 600. **The ceiling is an estimate**: it is
VESA's DisplayHDR 1000 long-duration floor (600 cd/m²) over the 1000 cd/m²
peak. Dell's user's guide states no sustained full-screen figure, and Dell's
product page quotes a PetaPixel review saying 1000 nits sustained; if that is
right, this monitor has no roll-off. With local dimming off the model holds
HDR at the SDR level (400 nits, 55 W), which is its own choice. The edge-lit
ceilings sit at each class's HDR request and never bite. `GET /api/hdr-window`
serves the curve drawn under the zone grid; a trace carries `peakNits` and
`limited` only while the backlight is held below the peak. Luminance is taken
as proportional to LED power.

## What we don't model

Panel aging and LED lumen depreciation, Auto Color Temp (white point, not
watts), the refresh rate's cost in the scaler, per-zone
halo/blooming optics (the UI draws a halo as a labelled illustration; no
watt or lit fraction depends on it), pixel-level content (four content
profiles stand in for real frames, and the UI's four scenes only choose
which drawn zones light), power-factor behavior at the wall, and disposal
logistics beyond the PCF end-of-life figure. Backlight maxima are
estimates sized against Dell's published figures (U2723QE 25.9 W on-mode,
220 W max, 0.3 W standby; UP3221Q 68.3 W on-mode, 380 W max) — the model's
~38 W full-brightness figure for the 27-inch class is its own estimate, as
is the ~400 cd/m² SDR ceiling behind the HDR boost (the user's guide lists
350 typical). Flash versus long-duration luminance is not modelled: the
ceiling applies on every tick, with no thermal time constant. Embodied carbon uses
the nearest published PCF class as a proxy, not a per-SKU figure: the
S2722QC (27-inch 4K) and the P3424WE (a 34-inch curved ultrawide standing
in for the 32-inch mini-LED, which has no published PCF). Both classes are
modeled as fanless; the UP3221Q's internal cooling was not verified
against a Dell document. Every constant carries a source tag; readouts that
derive from estimates are badged in the UI.

## Sources

- Dell U2723QE product page (25.9 W on-mode, 220 W max, 0.3 W standby,
  90 W USB-C PD)
- VESA DisplayHDR performance criteria, CTS 1.2 summary (the 600 cd/m²
  long-duration floor behind the ceiling estimate)
- Dell UP3221Q product page (2,000 mini-LED zones, DisplayHDR 1000) and
  user's guide (68.3 W on-mode, 380 W max)
- Dell U4025QW product page (US, read 2026-12-10): 39.50 W operating,
  380 W max, 400 mW standby, 140 W EPR Thunderbolt 4, 15 W downstream
  ports, LED Edgelight System, DP 1.4 input with DSC
- Dell U2725QE product page (US and UK, read 2026-12-10): 25.40 W
  operating, 325 W max, 500 mW standby, 140 W EPR, 15 W Thunderbolt
  downstream, LED Edgelight System, Ambient Light Sensor
- Dell Product Carbon Footprint datasheets: S2722QC (638 kgCO2e, use
  33.8%), P3424WE (777 kgCO2e, use 33.6%); Latitude 7490 datasheet
  (241 kgCO2e) and Latitude E7440 whitepaper (use 12%) for the laptop
  contrast

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
