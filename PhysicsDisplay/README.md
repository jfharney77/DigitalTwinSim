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

## The U2724D class and contrast in a lit room (DCI-397)

**ipsblack-27qhd** is the Dell UltraSharp 27 Monitor (U2724D): 27-inch,
2560 × 1440 at 120 Hz, IPS Black, edge-lit ("LED Edgelight System"), not HDR
ready, with an ambient light sensor. It delivers no power to a laptop (the
USB-C upstream port is data only) and has one 15 W USB-C downstream port.
Dell lists 23.90 W operating, 85 W maximum, 500 mW standby. The default
preset (75% brightness) reproduces the 23.90 W at the wall; the 7.0 W /
18.71 W electronics and backlight split is the model's estimate, and so is
the assumption that Dell measured at 75%: the page states no test condition.

With it comes the twin's first output that is about the viewer, not the
wall socket. Dell lists 350 nits and 2,000:1, so the panel's own black is
0.175 nits. A lit room adds the same reflected luminance to white and to
black:

```
L_r    = R × E / π                      reflected luminance, nits
C_seen = (L_w + L_r) / (L_w / C + L_r)
```

`E` is the room's light on the screen in lux and `R` the screen's diffuse
reflectance. At full brightness (`app/contrast.py`, `GET /api/contrast`):

| Room | lux | IPS Black, 2,000:1 | Ordinary IPS, 1,000:1 | Advantage | At R = 0.5% and 2% |
|---|---|---|---|---|---|
| Dark | 0 | 2,000.0 | 1,000.0 | 2.000 | 2,000.0 / 2,000.0 |
| Dim | 10 | 1,692.4 | 916.7 | 1.846 | 1,833.4 / 1,466.8 |
| Half-way | 55.0 | 1,000.5 | 667.0 | 1.500 | 1,333.7 / 667.3 |
| Office | 300 | 310.6 | 268.9 | 1.155 | 537.2 / 168.8 |
| Bright office | 500 | 199.0 | 181.1 | 1.099 | 361.4 / 105.2 |

The advantage over a lower-contrast panel is half gone where the reflected
luminance equals the panel's own black: 55.0 lux at R = 1% (110.0 at 0.5%,
27.5 at 2%). Above that the room sets the black. Scenario
`office-vs-dark-room` shows the same picture at 0 and 300 lux; the wall
power does not move.

What is and is not Dell's:

- Dell's (product page, read 2026-12-17): 350 nits, 2,000:1, every power
  figure, the edge-lit backlight, "HDR Ready: No", the ambient light sensor.
- Estimates, flagged in the constants and the UI: the screen's reflectance
  (1%, with a 0.5% to 2% band shown beside every result; Dell lists
  "Anti-glare" and 3H hardness and no reflectance or haze), the ordinary IPS
  panel's 1,000:1, and white luminance taken as proportional to the
  brightness setting.
- Not modelled: specular glare. The 1/π term is the Lambertian relation for
  scattered light. A lamp or window mirrored in the screen is a separate
  effect and is not in the number.
- Carried and not used: Dell's 54.4 kWh per year. The page does not state
  the duty cycle behind it, so the twin does not derive or compare it.

A class with a listed contrast always carries the room in its trace
(`ambientLux`, 300 lux when the scenario names none, the engine's existing
default) with `whiteNits`, `reflectedNits`, `blackNits`, `contrastSeen`,
`contrastSeenLow` / `contrastSeenHigh` (the band) and
`contrastOrdinaryIps`. Only this class has one: the other classes' traces
are unchanged. Asleep, the screen shows only the room's reflection and the
contrast reads 1. HDR content on this class follows the brightness setting,
with a warning, and the class is left out of `GET /api/hdr-window`.
Embodied carbon uses the S2722QC 27-inch class, as for the other 27-inch
classes; Dell's U2724D datasheet was not read. Dell's support pages for the
User's Guide answered HTTP 403 on 2026-12-17, so no test luminance,
reflectance or haze figure was found there.

## The S3425DW class and where you sit (DCI-312)

**va-34c** is the Dell S 34 USB-C Monitor (S3425DW; the page's package
contents call it the "34 Plus USB-C Monitor"): 34-inch, 3440 × 1440 at
120 Hz, a Vertical Alignment (VA) panel on an 1800R curve, edge-lit, HDR10,
no ambient light sensor. It is the twin's first VA panel and its first
65 W hub. Dell lists 31 W operating, 175 W maximum, 300 mW standby, 300 nits
and 3,000:1. The default preset (75% brightness) reproduces the 31 W at the
wall and HDR content reproduces the 40 W the page gives for HDR on-mode.
That figure is printed as "40 kW" under "ON Mode Energy Consumption per
1000Hour"; the twin reads it as 40 kWh per 1,000 hours and says so in the
constant's source. The 9.0 W / 24.37 W electronics and backlight split, the
1.075 HDR headroom and the two USB-A port wattages (7.5 W and 4.5 W) are
estimates.

The class adds one idea: **a panel's contrast depends on where you sit, and
the curve is there to keep you on axis.** `DisplayConfig.seat_cm` (30 to
200, absent by default) and the `set-seat` event put seven fields in the
trace: `seatCm`, `edgeAngleDeg`, `edgeContrast`, `shareAbove1500` and the
same three for a flat panel of the same width (`flat…`). Without a seat no
class emits any of them. `app/viewing.py` (pure) holds both halves:

- **Geometry, exact.** For an eye on the axis at distance d from a screen of
  radius R, a point s along the arc is seen at
  `atan(k sin θ / (1 − k cos θ))` off its normal, with `θ = s/R` and
  `k = 1 − d/R`. It is zero everywhere at d = R (180 cm here). The width is
  Dell's pixel pitch times its pixel count, 797.22 mm. At 70 cm the edge is
  18.39° off its normal; a flat panel's edge would be 29.66°.
- **Contrast against angle, an estimate.** `CR(φ) = CR0 / (1 + (φ/φh)²)`
  with Dell's 3,000:1 and φh = 25° for VA (1,000:1 and 50° for the ordinary
  IPS comparison). No published angular measurement was found to set φh, so
  both stay `estimated`. At 70 cm the law gives 1,947:1 at the curved edge
  and 1,246:1 at a flat one.

`GET /api/viewing` serves the table (seats 50 to 180 cm), the constants and
a 41-column contrast profile for every seat from 30 to 200 cm in 5 cm
steps; the strip under the monitor draws the profile nearest the trace's
seat and prints the trace's own numbers. The guided scenario `lean-back`
moves the seat from 50 to 100 cm.

Invariants, pinned in `tests/test_viewing.py`:

- The catalog item's geometry table is reproduced to 0.1° on the nominal
  diagonal and on Dell's pixel pitch; its contrast table to 1:1 on the
  nominal diagonal (Dell's pitch moves three cells by 1).
- The closed form equals the angle rebuilt from coordinates, is zero at the
  centre of curvature and tends to the flat panel as R grows.
- On this panel the curved angle is never above the flat one for any seat
  the schema allows. In general that holds only out to about twice the
  radius: from farther back the edges have turned past the viewer, and a
  test pins the counterexample.
- The share of the width at 1,500:1 or better (a closed form) agrees with a
  count over 4,001 points.
- Every port at its rating (65 + 15 + 7.5 + 4.5 = 92 W), HDR and the
  speakers at their rated 10 W come to 167.52 W at the wall, under Dell's
  175 W; the `nameplate` validation rule fires if the estimates ever break
  that.
- The seat changes no watt and no other field.

Not modelled: the direction dependence of a real multi-domain VA panel,
the shift of mid-greys off axis, room light at the edge (the viewing
figures are dark-room ones), an off-axis seat, the speakers as a load in
the trace. Embodied carbon uses the P3424WE datasheet, a 34-inch curved
ultrawide and the nearest published class.

## The S3425DW class's response matrix (DCI-313)

`GET /api/response` (`backend/app/response.py`, pure) serves the 20
grey-to-grey steps between greys 0, 63, 127, 191 and 255 for the `va-34c`
class in the three response settings Dell lists ("5ms GTG", "3ms GTG (Fast)",
"1ms GTG (Extreme Mode)"). The cell is the director model of
`twinkit/lcresponse.py`, the same VA cell NvidiaGSync's `/api/lcresponse`
serves. A setting is drawn as an overdrive strength: for the first 120 Hz
frame the drive is the target's voltage plus 0, 0.5 or 1 of the boost that
would land the step when the frame ends, then the target's voltage. The
answers are stored in `backend/app/response_tables.py`, written by
`python3 PhysicsDisplay/scripts/gen_response_tables.py` (`--check`). The panel
under the monitor shows the table when the class is selected (`#scenario=lean-back`).
The trace, the default scenario and the labs do not read it.

What it shows (estimates): medians of 22.3, 13.5 and 6.1 ms; the fastest step
is 1.40 ms in every setting against Dell's 5, 3 and 1 ms; half the boost leaves
0 to 63 at 118 ms, because near threshold the slow growth comes after the
frame; full strength lands 14 of 20 steps in the frame and none of the four
falls into black (255 to 0 keeps 26% of its step).

- **Sourced:** Dell's three setting names and figures, quoted from the S3425DW
  page (read on 2026-12-19 and again on 2026-12-26); the ranges the cell's
  constants sit in (Crystals 2013, SID 2025 P-265).
- **Estimate:** every cell constant and the three strengths. Full strength
  lands exactly, so it never overshoots; a real Extreme setting may.
- **Not done:** no fit to a measured monitor; none's grey-to-grey table could be
  read as numbers. NvidiaGSync's `GET /api/lcfit` checks the same solver against
  a laboratory cell's. Tests: `tests/test_response.py` (a sample against
  `twinkit` and against the independent `tools/lc_response_tables.py`).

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
- Dell U2724D product page (US, read 2026-12-17):
  https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-27-monitor-u2724d/u2724d_monitor/-
  2560 × 1440 at 120 Hz, IPS Black, 2,000:1, 350 nits, 23.90 W operating,
  85 W max, 500 mW standby, USB-C upstream data only, one 15 W USB-C
  downstream port, LED Edgelight System, HDR Ready: No, Ambient Light Sensor
- Dell S3425DW product page (US, read 2026-12-19):
  https://www.dell.com/en-us/shop/monitors/apd/dell-s-34-usb-c-monitor-s3425dw/s3425dw_monitor/-
  VA, 1800R, 3440 × 1440 at 120 Hz, pixel pitch 0.23175 mm, 3,000:1,
  300 nits, 178° viewing angles, 31 W operating, 175 W max, 300 mW standby,
  65 W USB-C upstream, 15 W USB-C downstream, two USB-A ports (one Battery
  Charging 1.2), 2 × 5 W speakers, LED Edgelight System, HDR10
- Wikipedia, "Viewing angle" (read 2026-12-19): makers quote the angle at
  which contrast still exceeds 5:1 or 10:1
- Dell Product Carbon Footprint datasheets: S2722QC (638 kgCO2e, use
  33.8%), P3424WE (777 kgCO2e, use 33.6%); Latitude 7490 datasheet
  (241 kgCO2e) and Latitude E7440 whitepaper (use 12%) for the laptop
  contrast

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.
