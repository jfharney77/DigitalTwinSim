# DellAlienwareOLED39 — OLED gaming-monitor digital twin

Same architecture as the other twins in this repo, applied to the **Alienware
39 5K OLED Gaming Monitor (AW3926QW)**: a 39-inch, 1500R curved, 21:9 monitor
unveiled at Computex 2026. It shows 5120 x 2160 at 165 Hz, with a dual mode of
2560 x 1080 at up to 330 Hz, on an RGB-stripe tandem OLED panel from LG
Display.

**Status: on sale.** TFTCentral and Notebookcheck report it available in the US
from the end of August 2026 at $1,099.99, and in the UK (£999) and much of
Europe (€1,149) from 8 September 2026, after an earlier launch in Asia. Dell's
own product page was not opened for this twin; the prices are Dell's listings
as those outlets report them.

The one idea: **every pixel is its own light.** There is no backlight, so a
black pixel is off and costs nothing, and panel power is an electronics floor
plus a sum over lit pixels. The price is paid in the same currency: an emitter
ages with the light it has made, so the monitor keeps a wear ledger, shifts the
image by a few pixels, and runs a compensation cycle when the screen is dark.
The hero counter is `backlightWatts`, which exists to be zero.

The trace is a **gaming session**, and its arithmetic is genuine even though
its watts and wear rates are illustrative. Every step names what each of twelve
pixel zones is asked to show; `drive()` runs that picture through the
brightness limiter, sums light-making power zone by zone, and the wear ledger
adds each zone's delivered luminance times the hours it was held.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{MonitorView,AnatomyPage,
           CatalogPage,UseCasePage,SessionControls,SessionCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8071 background, frontend :5244
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8071` (override with `API_TARGET`).
  Trace endpoint is `GET /api/session` returning `SessionResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (the session), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep
  links.

Phase order: `off → dark → bright → fast → hud → standby → compensate`.

| Step | Phase | Picture | Avg nits | Brightest pixel | Light W | Panel W |
|---|---|---|---|---|---|---|
| 0 | off | soft-off | 0 | 0 | 0 | 0.3 |
| 1 | dark | black sky, 8-nit rock, a 1.5% torch at 1,300 nits | 24.7 | 1,300 | 12.4 | 36.4 |
| 2 | bright | every pixel asked for 1,300 nits | 300 | 300 (limited) | 150 | 174 |
| 3 | fast | 2560 x 1080 at 330 Hz, 90-nit arena, 200-nit HUD | 99.2 | 200 | 49.6 | 73.6 |
| 4 | hud | 3 h, 60-nit scene, static 250-nit HUD | 75.8 | 250 | 37.9 | 61.9 |
| 5 | standby | panel dark | 0 | 0 | 0 | 0.5 |
| 6 | compensate | panel dark, compensation cycle (max dwell) | 0 | 0 | 0 | 9 |

After step 4 the HUD zone has booked about 863 nit-hours against 235 to 315 for
the others. Compensation resets the uncompensated spread (628 nit-hours) to
zero and leaves the wear ledger untouched.

## Invariants (enforced in `backend/tests/`)

- **No backlight.** `backlightWatts` is 0 on every step (the model field is
  constrained to 0), and `panelWatts == emissionWatts + electronicsWatts` with
  no third term.
- **Black costs nothing.** An all-black frame driven through `drive()` makes
  exactly 0 W of light; every dark-panel step draws its electronics figure and
  nothing else; the dark scene's four black zones are at 0 nits and unlit.
- **Emission is a sum over lit zones**, recomputed in the tests from
  `zoneNits`; a pixel zone is in `activeRegions` exactly when it emits.
- **Power is monotone in picture level**: swept over a uniform field from 0 to
  a 1,300-nit request and over a white window from 0% to 100% of the screen.
- **Peak brightness applies to small highlights only**: `peak_available()` is
  1,300 nits at 1.5% and 3% windows, strictly less at 10% and above, 300 at
  full field, and never rises as the window grows. The dark scene's highlight
  reaches 1,300; the white scene is held to 300.
- **The limiter is a fixed point**: the ceiling equals the curve's value at the
  average the clipped picture delivers.
- **The 330 Hz mode changes the addressing and not the light**: a quarter of
  the pixels addressed, twice as often; addressed pixels x emitters per
  addressed pixel equals 11,059,200 in every lit mode; the same picture driven
  in both modes gives identical luminance, ceiling and emission.
- **Wear only accumulates in lit zones**: each zone gains delivered nits x
  hours, a zone at 0 nits gains exactly 0, and wear never falls.
- **The static zone leads** from the HUD step on, by more than 2x; before it,
  the lead sits where the brightest thing had been.
- **The wear ledger closes**: `emissionWh == 0.5 x mean(zoneWear)` on every
  step. Light is paid for once in watts and once in wear. The wall-energy
  ledger closes too.
- **Compensation runs only when the panel is dark**, after a dark standby step;
  it zeroes the uncompensated spread and refunds no wear; it is the unique
  longest stage (`cycleCost`).
- **Geometry**: twelve identical pixel zones tile the panel with no gaps; no
  region or kind is a backlight; everything that is not a pixel sits strictly
  below the panel; the drivers span the panel's full width directly under it;
  the HUD zone is a bottom corner; panel care sits beside the timing
  controller; the pixels are more than half the drawing.
- Tour: signature step `every-pixel-its-own-light` pins the trace step
  labelled "A dark scene — black costs nothing" and lights exactly the zones
  the trace says are emitting.


## How fast a static HUD ages (DCI-143, `GET /api/aging`)

The nit-hour ledger stays as the record of light delivered; the judgement of
wear moved to `backend/app/aging.py` (derivation in [`AGING.md`](AGING.md)).
Aging grows with brightness to the power n (1.7, an estimate), the emitter
decays as a stretched exponential, and compensation keeps a zone on target by
driving it harder until a 15% drive headroom (an estimate) runs out. The
session's states carry `zoneDamage`, `zoneHeadroomLeft`, `zoneDeficit`,
`visibleBurnIn` (false on every step) and `yearsToLimit`; the map draws a
headroom gauge per zone, and a "Years of a static HUD" panel walks the
`years-of-hud` scenario. On this model, with every constant an estimate:

- the 250-nit HUD ages **11.3 times** faster than the 60-nit scene, where the
  ledger says 4.2;
- at four hours a day its compensation runs out in about 9.3 years and the
  outline becomes visible about 11.5 years in; the scene takes about 106;
- a 1,300-nit highlight held in place lasts 827 hours, where the ledger says
  2,308.

If the power is cut after every session, so that compensation never runs, the
same model shows the outline in about 5 months instead of 11.5 years (about
10 months instead of 12.7 years with pixel shift). That is the `power-strip`
scenario behind the panel's "Power cut after each session" toggle. It is an
upper bound; see [`AGING.md`](AGING.md).

The dates scale with the twin's own 10,000-hour calibration at 300 nits; the
ratios do not. No Dell or LG Display figure is used.

## An office day, light theme or dark (DCI-259, `GET /api/office?nits=&page=`)

`backend/app/office.py` puts two office pictures through the session's own
`drive()` and books eight hours, 250 days a year. The light theme is 85% white
page and 15% text at a tenth of its luminance; the dark theme is its mirror,
85% background at a fortieth of its text's luminance. At 200 nits:

| | Light | Dark |
|---|---|---|
| Panel power | 110.5 W | 41.1 W |
| Wear per day | 1,384 nit-h | 274 nit-h |
| Wear budget lasts | 8.7 years | 43.8 years |
| Limiter ceiling | 465 nits | 1,300 nits |

Dark saves 69.4 W, about 139 kWh a year. A light page asked for 400 nits gets
321 (DCI-259 said 323; the twin's curve gives 594 / 1.85). Dark text asked for 400 gets it, but its ceiling also falls below 1,300.
The light theme wears 5.1 times as fast by nit-hours and 5.6 on the aging
law, only slightly more, because the lit pixels run at the same 200 nits in
both themes.

Invariants (`tests/test_office.py`): the table comes from `drive()`; panel
watts are light plus the 24 W floor; dark draws less at every tested
brightness and share; years fall as nit-hours rise. The default session trace
is untouched. Nothing here is sourced: the picture shares, ratios and working
hours are assumptions, and the watts and the wear budget are illustrative.
The page's options must match `frontend/static.json`, which the static build
snapshots.

## Sourced, illustrative, unpublished

**Sourced (reported by outlets opened for this twin; URLs in the anatomy
`sources`):**

- 39-inch 21:9, 1500R, glossy; 5120 x 2160 at 165 Hz; dual mode 2560 x 1080 at
  up to 330 Hz; about 143 PPI; 0.03 ms grey-to-grey (Dell's figure).
- Panel: Dell calls it an RGB-stripe tandem OLED; TFTCentral identifies it as
  LG Display's 4th-generation four-stack tandem WOLED with RGB-stripe
  subpixels and no white subpixel.
- 1,300 nits peak at 1.5% APL (TFTCentral) or 3% APL (PC Monitors); 300 nits
  typical SDR.
- DisplayHDR True Black 500, Dolby Vision, HDR10; 99% DCI-P3.
- 1x DisplayPort 2.1 UHBR20, 2x HDMI 2.1, USB-C with 90 W, USB-C 15 W, 2x
  USB-A, KVM; internal power converter.
- Panel-care feature names: pixel refresh, pixel shift, and an AI-based
  personalised algorithm that predicts pixel usage (TFTCentral, Club386).
- Three-year warranty including burn-in (several outlets, not one).
- Prices and on-sale dates as above.
- Pixel refresh: manual, or automatic after more than 4 hours of accumulated
  use when the monitor enters standby or is turned off with the power button,
  about 7 to 9 minutes ([Dell's user's guide, read from a retailer's copy](https://gzhls.at/blob/ldb/2/5/a/5/9115695deef7708dbc9bdfca820e83154d2a.pdf)). The
  session's own compensation step keeps its illustrative seven minutes.

**Illustrative (the twin's numbers):**

- Every wattage: 0.5 W of light per nit of screen average, a 24 W electronics
  floor, 0.3 W off, 0.5 W standby, 9 W during compensation.
- The middle of the limiter curve (800 nits at 10%, 550 at 25%, 400 at 50%).
- The wear model (linear in luminance; real emitters age faster than linearly
  when driven hard) and the 3,000,000 nit-hour wear budget.
- Scene contents, durations, and the seven-minute compensation cycle.

**The twin's reading, not documented vendor behaviour:**

- 300 nits as the full-field white level. It is reported as typical SDR
  brightness; no full-screen white measurement was found.
- The dual mode as each addressed pixel driving a 2 x 2 block of emitters.
  Both dimensions divide by exactly two; Dell has not published the mechanism.
  The assignment's wording, "fewer pixels driven per frame", is therefore
  narrowed to "fewer pixels addressed per frame": every emitter still lights.
- Electronics power held constant between the two modes.
- That Dell's pixel refresh is the aging model's "compensation", and what
  happens to it when power is cut (the guide does not say).
- The twelve-zone sampling of the pixel array.

**Unpublished or not found:**

- Dell's power-consumption figures for this model.
- How the panel sheds heat. The assignment noted that Dell's AW2725Q datasheet
  describes a graphite sheet and AI-based image monitoring; that datasheet was
  not opened, and nothing read for this twin says whether the AW3926QW has a
  fan, a graphite sheet or another spreader. The map draws no cooling part and
  the engine has no thermal term.
- What the AI-based algorithm changes on screen. It is not modelled.
- The warranty's exact burn-in terms.

**Leads not opened (unverified, not listed as sources):** Dell's product page
and newsroom release for the AW3926QW (searches did not surface them); Dell's
user's guide on dell.com (a retailer's copy was read, see above); Guru3D (HTTP 403); Tom's Hardware and TechRadar (pages returned
truncated); DisplaySpecifications (blocked by a human-verification page; a
search snippet quoted 0.5 W off and sleep figures, which the twin does not
cite); GamesBeat; LG Display's own material on RGB-stripe tandem OLED;
TFTCentral's full review (the URL redirects to a video).

Cross-references: `PhysicsDisplay/` (edge-lit and mini-LED LCDs, where the
backlight is the power story and dark content saves nothing on the edge-lit
panel), `DellXPS14/` (its 2.8K tandem OLED option: the same stacking, in a
laptop).

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `oled-subpixels`: A generic example, not this monitor: the subpixels of an LG C1 television, a WOLED panel like the one this twin models, photographed close up. Each dot is its own light source, and the dark patches are pixels that are simply switched off. Credit: TECH EDU · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:OLED_SUBPIXELS.jpg).
