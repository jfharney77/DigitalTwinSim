# DCI-132 Dell UltraSharp 27 4K Thunderbolt Hub Monitor (U2725QE) in PhysicsDisplay: the room's light sets the backlight, so the same panel draws about 17 W at night and 39 W by a window

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

Add the Dell UltraSharp 27 4K Thunderbolt Hub Monitor (U2725QE) to
`PhysicsDisplay` as a panel class, `ipsblack-27als`, beside `edge-27`
(U2723QE class) and `miniled-32` (UP3221Q class). It is the U2723QE's
successor on dell.com and the first panel in the twin with an ambient
light sensor: with Auto Brightness on, the monitor sets its own backlight
from the room's light, so brightness stops being a dial the user turns and
becomes a function of lux. The twin's lesson "panel power = maximum
backlight × brightness × lit fraction" gains a fourth factor the user does
not control: the room.

The new class brings:

1. **An ambient-lux input** on the scenario (`ambient_lux`, with
   `set-ambient` events for a day: dark room, office, window), and an
   `auto_brightness` switch with Dell's three range levels (Low, Mid, High).
2. **A sensor law** mapping lux to brightness per range level. Dell
   publishes no curve; the law is an estimate, flagged as such, and the
   twin says so wherever the number appears.
3. **The published power figures** as constants: On Mode 25.4 W, Pon 27.5 W
   (ENERGY STAR 8.0), TEC 92 kWh, standby 0.5 W, networked standby 1.5 W,
   off 0.3 W, maximum 325 W.
4. **The 140 W hub** (28 V × 5 A over USB PD EPR, else 90 W), shared with
   DCI-062. Whichever item lands first lifts `hub_max_w` to a per-class
   constant; the other reuses it.

## Motivation

- PhysicsDisplay's brightness is set by the user and held. Real offices
  turn sensors on, and the energy question becomes "what does the room do
  to my monitor's watts", which the twin cannot ask today.
- The class's numbers are a clean teaching set: with the estimated
  constants below, the same monitor draws about 17 W in a 50 lux room,
  25.5 W in a 300 lux office and 39 W at 1,000 lux by a window, against
  31.5 W at the twin's fixed 75 % default.
- `U2725QE` and `UltraSharp 27 4K Thunderbolt` appear on neither branch
  (searched with `git grep`). DCI-062 adds the 40-inch U4025QW for its
  hub and link budget, and DCI-061 lights zones from a picture on the
  mini-LED class; neither has a sensor or a room.

## Product facts (sources)

- **dell.com UK product page** (stored copy retrieved 2026-12-08 09:28 UTC,
  part 210-BQTL): £599.40 with an Add to Basket button; 27-inch 3840 ×
  2160, IPS Black, 3,000:1 native contrast, 450 cd/m² typical and 600 cd/m²
  peak, VESA DisplayHDR 600, 120 Hz (48 to 120 Hz vertical), ambient light
  sensor that "optimises brightness and colour temperature", ComfortView
  Plus, operating 25.40 W, standby 500 mW, off 300 mW, maximum 325 W,
  ENERGY STAR 8.0, Thunderbolt 4 upstream with power delivery up to 140 W
  EPR, Thunderbolt 4 downstream 15 W, 2.5 GbE. The US page was not read;
  re-read it live before building.
- **U2725QE user's guide** (read through a manuals.plus mirror of Dell's
  guide, not Dell's own PDF; re-read from Dell's support page): Table 22
  Off 0.3 W, Standby 0.5 W, Networked standby 1.5 W, On Mode 25.4 W,
  Maximum 325 W, Pon 27.5 W, TEC 92 kWh, with the footnote that Maximum is
  at maximum brightness and contrast with all USB ports loaded; Thunderbolt
  upstream PD 28 V/5 A, 20 V/4.5 A, 15 V/3 A, 9 V/3 A, 5 V/3 A, 140 W only
  for EPR devices and otherwise 90 W; OSD Auto Brightness, Auto Brightness
  Range Level and Auto Color Temp; brightness and contrast default 75 %.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`; `main` has no display twin.

- `PhysicsDisplay/backend/app/models.py`: `PanelModel = Literal["edge-27",
  "miniled-32"]`; `DisplayConfig.brightness_pct` (default 75) and
  `hub_laptop_w` (0..90); events include `set-brightness` and
  `set-content`. No lux, no sensor.
- `PhysicsDisplay/backend/app/constants.py`: per-class electronics and
  backlight constants, `hub_max_w` 90 W shared, `standby_w` 0.3 W shared.
- `PhysicsDisplay/backend/app/engine.py`: `backlight_w(cfg, content, ...)`
  takes `brightness_pct` straight from the config.
- `PhysicsDisplay/frontend/src/components/MonitorView.tsx` and
  `Instruments.tsx` draw the panel and the readouts.

## Proposed design

- `PanelModel` gains `"ipsblack-27als"`. Constants (estimates unless
  noted): `als_electronics_w` 9.0 W, `als_backlight_max_w` 30.0 W (sized so
  full brightness reaches about 39 W; Dell's 25.4 W On Mode is measured at
  the EU test luminance, not full brightness), and Dell's published
  figures above as `estimated=False`.
- `DisplayConfig` gains `ambient_lux: float = 300`, `auto_brightness:
  bool = False`, `als_range: Literal["low", "mid", "high"] = "mid"`; events
  `set-ambient` and `set-auto-brightness`. Defaults keep every existing
  digest unchanged.
- `als_brightness(lux, range)`: a monotone piecewise-linear table, Mid
  being 0 lux → 20 %, 100 → 35 %, 300 → 55 %, 500 → 70 %, 1,000 and above
  → 100 %, with Low and High shifted 15 points down and up and clamped to
  0..100. Every point is an estimate; the constant's source says Dell
  publishes no curve.
- A sensor time constant (estimate 2 s, first-order) so a cloud passing a
  window does not step the backlight, and the trace shows the lag.
- Worked check, Mid, 8 hours at the desk: fixed 75 % is 31.5 W, 252 Wh;
  auto at 300 lux is 25.5 W, 204 Wh, 48 Wh (19 %) less. At 50 lux the law
  gives 27.5 % and 17.25 W; at 1,000 lux it gives 100 % and 39 W, more
  than the fixed default. The lesson: the sensor saves energy in a dim
  room and spends it in a bright one.
- `MonitorView` draws a small sun or moon glyph at the sensor's place on
  the bezel with the lux value, and the brightness readout shows "auto"
  with the range level.

## Implementation steps

1. Re-read the US dell.com page and Dell's own user's guide PDF; record
   the retrieval dates in `constants.py`.
2. Add the class constants, `ambient_lux`, `auto_brightness`, `als_range`
   and the two events; write `als_brightness()` with monotonicity and
   clamp tests.
3. Add the sensor lag, the `ipsblack-27als` preset and a `day-at-a-desk`
   scenario (night, office, window, cloud) with the worked check pinned.
4. Lift `hub_max_w` per class (or reuse DCI-062's change) and allow
   140 W for the new class with the EPR rule (90 W unless the laptop is
   EPR).
5. Draw the sensor glyph and the auto readout; update the explain text and
   the anatomy's sources.
6. Run the twin's tests, golden digests (unchanged for existing
   scenarios) and build.

## Acceptance criteria

- With `auto_brightness = False` every existing scenario's digest is
  unchanged.
- `als_brightness` is non-decreasing in lux for every range and clamped
  to 0..100; Low ≤ Mid ≤ High at every lux.
- The `day-at-a-desk` scenario reproduces the pinned 15.0, 19.5, 25.5 and
  39.0 W (electronics plus backlight) at 0, 100, 300 and 1,000 lux on Mid.
- Every estimated constant is badged as an estimate in the UI.
- Published figures carry their source and retrieval date.

## Effort estimate

L (one to two days). The engine change is small, but the class needs its
constants sourced, a new input with events, a lag model, a scenario, two
drawn elements and the hub change coordinated with DCI-062.

## Risks

- Dell publishes no Auto Brightness curve. The twin must say the law is
  its own; an honest alternative is to show the three range levels as a
  band rather than a line.
- Auto Color Temp changes the white point, not watts; leave it out of the
  energy ledger and say so.
- 120 Hz may cost the scaler a few watts against 60 Hz; no source was
  found, so the item leaves refresh out of the ledger rather than guess.
- The UK page lists an energy class with an expired validity note; do not
  use it.

## Status history

- 2026-12-08: Proposed (16:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing als.py and frontend scenes.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
