# NvidiaGSync — NVIDIA G-SYNC variable-refresh digital twin

Same architecture as the other twins in this repo, applied to **NVIDIA
G-SYNC**, NVIDIA's variable refresh rate (VRR) technology. G-SYNC is a GPU
feature and a display certification, not one device, so the "anatomy" is the
signal chain from the game to the panel and the trace is a stretch of frames.

**Status: shipping, in its third form.** G-SYNC launched in 2013 as a
dedicated module inside the monitor. Since January 2019 most G-SYNC monitors
are *G-SYNC Compatible*: standard Adaptive-Sync displays with no NVIDIA
hardware, validated by NVIDIA. In August 2024 NVIDIA and MediaTek announced
G-SYNC integrated into MediaTek's display scalers; the first such monitors,
with **G-SYNC Pulsar**, went on sale on 7 January 2026 (Acer, AOC, ASUS, MSI;
27-inch 2560 x 1440 IPS, 360 Hz, from $599, all NVIDIA's figures). They are
still the only four as of 27 November 2026, and NVIDIA has updated their
firmware three times (1.1.4, 1.1.6, 1.1.8 on its update page). The twin builds
on that current form and draws the 2013 module as history.

**The 48 Hz floor is the twin's, not these monitors'.** TFTCentral reports
that since firmware 1.1.4 they offer the driver a 1 to 360 Hz range, and
NVIDIA's own monitor list gives all four 1 to 360 Hz (its 18 November
2026 list also carries a fifth Pulsar model, the 5K AOC AGP327KG, listed only
as 144Hz). A 48 Hz
minimum is real on other shipped monitors: the same list gives it for 1,053
of its 1,258 G-SYNC Compatible monitors, 20 of them at 48 to 360 Hz. The
twin's panel pairs Pulsar's ceiling and strobing with that minimum, which no
shipped monitor does. See "Trace decision" and "Where the documents differ
from the model" below.

The one idea: **the display waits for the GPU.** A fixed-refresh display scans
out on its own clock, so a frame that finishes mid-scan either tears (shown at
once) or waits for the next refresh. With variable refresh the display starts
its scan when the frame arrives. The hero counters are `tornFrames` and
`msWaitedForRefresh`: what the variable-refresh path did to frames that arrived
inside the panel's range. They are computed from the run and are zero on every
step. The fixed-refresh columns beside them, computed by the same model from
the same frames, are not.

The trace is **68 frames with fixed, uneven render times**, presented three
ways by three functions that share every assumption (`present_tearing`,
`present_vsync`, `present_variable` in `backend/app/engine.py`). Time is kept
in integer ticks of 1/72,000 s, which every refresh rate used divides (a
360 Hz scan is 200 ticks), so every ledger is exact.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChainView,AnatomyPage,
           CatalogPage,UseCasePage,FrameControls,FrameCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8105 background, frontend :5278
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8105` (override with `API_TARGET`).
  Trace endpoint is `GET /api/frames` returning `FramesResponse`; also
  `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`,
  `/api/health`. Pages: `/` (the frames), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep
  links.

Phase order: `idle → matched → uneven → low → ceiling → pulsar`.

| Step | Phase | Frames | Fixed 360 Hz, V-SYNC off | Fixed 360 Hz, V-SYNC on | Variable refresh |
|---|---|---|---|---|---|
| 0 | idle | none | — | — | — |
| 1 | matched | 12 at 180 fps (exactly two scans each) | 0 torn | 0 ms | 0 torn, 0 ms |
| 2 | uneven | 16 at 100 to 250 fps | 16 torn | 21.5 ms | 0 torn, 0 ms |
| 3 | low | 8 at 25 to 44 fps (max dwell) | 6 torn | 7.9 ms | 13 repeat scans, 1 collision, 1.39 ms |
| 4 | ceiling | 16 at 379 to 600 fps | 15 torn | 10.4 ms | 10.4 ms (or 16 tears with V-SYNC off) |
| 5 | pulsar | 16 at 100 to 300 fps, backlight strobing | 16 torn | 21.4 ms | 0 torn, 0 ms, 16 strobed scans |

Totals: 53 torn or 61.2 ms waited on the fixed refresh; on variable refresh 0
and 0 for the 44 in-range frames and 11.8 ms at the two edges. The same frames
on a 60 Hz fixed display wait 753 ms in this model.

## Invariants (enforced in `backend/tests/`)

- **Inside the range nothing tears and nothing waits.** `tornFrames` and
  `msWaitedForRefresh` are 0 on every step (the model fields are constrained to
  0) and are recomputed in the tests from the per-frame records; in-range
  frames are scanned the tick they arrive. A sweep over generated frame lists
  shows the same for any in-range list, and for every in-band frame of a mixed
  list.
- **The counterfactuals are not zero.** The same 16 uneven frames tear 16 times
  with V-SYNC off and wait 1,550 ticks with it on; tearing never waits and
  waiting never tears.
- **The zeros are computed.** When frames take exactly two scan periods, all
  three presentations give zero.
- **One model, three presentations**: every path renders the same frames and
  the same render ticks at every step.
- **The time ledger closes exactly**: `elapsed == render + wait` on every path
  at every step and for any frame list, in integer ticks. V-SYNC costs exactly
  the time it waited.
- **Scan ledgers close**: `scans == frames + repeatScans` on the V-SYNC and
  variable paths; the fixed display's elapsed time is a whole number of scans.
- **Every frame is in exactly one band** (in / below / above); 44 + 8 + 16.
- **The panel's limits are honoured**: no two scan starts on the variable path
  are closer than one scan (200 ticks) or further apart than the hold limit
  (1,500 ticks), for the trace and for swept lists; the same holds for NVIDIA's
  example range of 60 to 144 Hz.
- **Below the floor the display repeats frames** (13 repeat scans); a frame
  that meets a repeat waits less than one scan, and that wait is booked outside
  the hero counters.
- **Above the ceiling variable refresh is V-SYNC at the maximum rate**: the
  variable and fixed V-SYNC paths wait the same 747 ticks.
- **The below-floor step is the unique longest stage** (`cycleCost`), and the
  longest in the trace's own time.
- **Pulsar**: strobes only from 90 fps up; backlight on-time is exactly a
  quarter of the strobed time.
- **Geometry**: every kind drawn once; the cable is the boundary between
  computer and monitor; the only `timing` region (the thing that starts a
  scan) is on the GPU's side and nothing on the monitor's side is one; the
  signal path reads left to right; the panel is the largest region; the
  backlight lies under it at the same width; the 2013 module is drawn above
  the scaler, off the signal path, and no trace step lights it.
- Tour: signature step `display-waits-for-the-gpu` pins the trace step labelled
  "Uneven frames — the display waits for the GPU"; its lit path starts at the
  scan trigger and ends at the panel; every number a script quotes is checked
  against the engine.

## Trace decision (DCI-020, 5 December 2026): relabel

The trace keeps every number. What changed is how it is named on screen. The
hero text above the map, the first trace step, the first tour beat, both hero
counter captions and all three lab statements now say that the panel is the
twin's own (48 to 360 Hz), where the 48 Hz minimum comes from (NVIDIA's
G-SYNC monitor list, read 5 December 2026: 1,053 of 1,258 G-SYNC Compatible
monitors), and that the January 2026 Pulsar monitors are listed at 1 to 360 Hz.

The verdict is the one DCI-020 suggested, carried out before the owner
confirmed it. It is recorded in `trace_decision.json` and kept by
`backend/tests/test_trace_decision.py`, which asserts the headline figures, a
numbers-only digest of the trace taken before the edit, and the presence of
the caveat at every reading level. The repo-wide table is
[`docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md).

What the list does not settle: it gives the range a monitor accepts, not what
the monitor does with a frame slower than its minimum. That G-SYNC Compatible
monitors repeat frames below 48 Hz is still the twin's reading of NVIDIA's
2.4 to 1 rule.

## Motion blur in pixels, and the 90 fps cliff: `blur-cliff`

`backend/app/blur.py` (DCI-224): persistence blur = pan speed x time a frame
stays lit, at an **illustrative** 960 px/s. Whether a frame is strobed is
`engine.strobes()` and nothing else. The Pulsar step's frames smear 3.2 to
9.6 px held (mean 5.55) and 0.8 to 2.4 px with Pulsar (mean 1.39); at the
90 fps floor Pulsar gives 2.67 px, the same as holding at 360 Hz; just under
it the frame is held and the same pan smears 10.7 to 10.9 px. Every state and
frame carries `blurPx` and `heldBlurPx`; `GET /api/blur` serves the strip's
copy; `?scenario=blur-cliff` alternates 92.3 and 87.8 fps. The formula ignores
liquid-crystal response time and strobe crosstalk.

## Where research changed the brief

- **The hero counters are scoped to in-range frames.** The brief asked for
  counters that are zero inside the range; a cumulative variable-refresh
  counter stops being zero at the edges, so the two heroes cover in-range
  frames and the edge waits are reported separately (`msWaitedOutsideRange`).
- **Below the floor is not free even with frame repetition.** A scan cannot be
  interrupted, so a frame that arrives during a repeat waits. The trace
  includes one such collision instead of presenting LFC as costless.
- **A frame that follows a slow frame is classed "below"** while the display is
  still placing repeats, so the zero claim is stated only where it holds.
- **The fixed-refresh comparison is at 360 Hz**, the same panel with VRR off,
  where the V-SYNC wait is at most 2.78 ms. A 60/144/360 Hz table is served
  beside it because the wait, unlike the tearing, shrinks with refresh rate.
- **Pulsar was added as a step**; the brief did not ask for one in the trace.
- **"G-SYNC Compatible" requires a 2.4:1 range**, which the brief did not
  mention; a test runs the model on NVIDIA's 60 to 144 Hz example.

## Sourced, illustrative, unpublished

A source-verification pass on 27 November 2026 re-read every source; the
per-source record is in `VERIFICATION.md` and `sources.json`.

**Sourced (raw page text read on 27 November 2026):**

- Pulsar availability 7 January 2026 (article dated 5 January), four brands,
  27-inch 2560 x 1440 IPS, 360 Hz, 500 nits peak HDR, from $599 in the United
  States; pulse is 25% of the frame time in a rolling scan; default window
  90 FPS to maximum; MediaTek scaler integration; Ambient Adaptive Technology;
  63 more G-SYNC Compatible displays; "over 1,000 Hz" effective motion
  clarity, which is NVIDIA's claim and labelled so (NVIDIA).
- MediaTek integration announced 20 August 2024, "eliminates the need for a
  separate G-SYNC module" (NVIDIA blog). That post expected the monitors
  "later this year"; they arrived in January 2026.
- Tier descriptions on NVIDIA's product page; G-SYNC Compatible from the first
  2019 driver, range at least 2.4:1 so the monitor "can operate in VRR at any
  game frame rate", 1 Hz to maximum for G-SYNC processors, over 300 tests,
  G-SYNC since 2013; 503 tested, 28 passed, 273 failed on range (NVIDIA, 2019
  articles, historical).
- The V-SYNC choice above the range: driver 353.06, 31 May 2015, V-SYNC off
  disables G-SYNC above the maximum refresh rate (NVIDIA). The automatic cap
  below the refresh rate with V-SYNC on and Reflex or Ultra Low Latency Mode
  (NVIDIA's latency guide, 2020).
- Firmware 1.1.4, 1.1.6 and 1.1.8 for the four Pulsar monitors (NVIDIA's
  update page).
- Ten backlight segments, compensation pulse, 75 fps setting, variable and
  position-dependent overdrive, ULMB 2014 / ULMB 2 2023, GeForce-only, the
  module described as expensive (TFTCentral's Pulsar article).
- **The launch monitors' variable refresh range**: 75 to 360 Hz with LFC below
  on the launch firmware, and "the full intended 1 – 360Hz VRR range from the
  driver" with LFC "not used at any frame rate any more" since firmware 1.1.4;
  two HDMI 2.1 ports limited to 120 Hz; $650 in March 2026 (TFTCentral's
  review of the ASUS ROG Strix Pulsar XG27AQNGV).
- **What the 2013-era module did below the panel's minimum**: the module, with
  a local frame buffer, re-scanned the panel itself; doubling from about 37
  frames a second, 14 frames a second drawn four times on a 30 to 144 Hz
  monitor; repeats "centered within the incoming frames" (PC Perspective,
  March 2015; the last point is the author's reply in the comments).

**Illustrative (the twin's numbers):** every render time; the 48 Hz panel
floor; the tick of 1/72,000 s; a scan taking exactly one ceiling period with
no separate blanking; the cycle costs.

**Where the documents differ from the model, stated in the copy as well:**

- The 48 Hz floor is not a figure for the Pulsar monitors. They report 1 to
  360 Hz to the driver (TFTCentral), so on them the driver never sees a floor.
  The twin's floor stands for the panel's own hold limit, which is not
  published. The below-floor step is therefore a model of frame repetition in
  general, not a description of what those monitors do at 25 to 44 frames a
  second.
- The repeat-placement rule (previous interval as the guess, divided by the
  smallest whole number that fits) matches PC Perspective's measurement in
  spacing repeats evenly and in allowing a collision, and differs in the
  count: the measured module repeated more often than the minimum required.
- On module-based monitors the repeat scans were started by the module, on
  the monitor's side of the cable. The map's single `timing` region on the
  GPU's side describes frames inside the range.
- Pulsar's default: NVIDIA says it "works from 90 FPS"; TFTCentral describes
  the setting as the rate it turns off at (active from 91). The engine
  strobes at exactly 90, following NVIDIA.

**The twin's reading, not documented vendor behaviour:** that frame repetition
is how a "1 Hz" range is met on current monitors; that 2.4:1 exists to leave
room for frame doubling (NVIDIA gives the purpose, not the means); each Pulsar
pulse as a quarter of the interval just measured; the GPU blocking on the flip
with V-SYNC on; that above the ceiling every waiting frame would tear with
V-SYNC off (a count for this run, not a re-simulation).

**Unpublished or not found:** the hold limit of the Pulsar monitors' panel;
whether their scaler re-scans the panel by itself at low frame rates; NVIDIA's
repeat-placement algorithm; which G-SYNC features beyond Pulsar are in the
scaler (NVIDIA says "the full suite"); how G-SYNC ULTIMATE is defined today;
any new Pulsar monitor after the first four (none found in November 2026).

## Sources

Opened and read as raw text on 27 November 2026:

- https://www.nvidia.com/en-us/geforce/news/g-sync-pulsar-gaming-monitors-available-january-7-2026/
- https://blogs.nvidia.com/blog/mediatek-g-sync-displays/
- https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/
- https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/update/
- https://www.nvidia.com/en-us/geforce/news/g-sync-ces-2019-announcements/
- https://www.nvidia.com/en-us/geforce/news/g-sync-compatible-validation/
- https://www.nvidia.com/en-us/geforce/news/g-sync-gets-even-better/
- https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide/
- https://tftcentral.co.uk/articles/nvidia-g-sync-pulsar-explored-a-new-standard-for-monitor-motion-blur-reduction
- https://tftcentral.co.uk/reviews/asus-rog-strix-pulsar-xg27aqngv
- https://pcper.com/2015/03/dissecting-g-sync-and-freesync-how-the-technologies-differ/

Opened and read as raw data on 5 December 2026 (the list's JSON data file, counted locally):

- https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/specs/

Read through a summarising fetch, quotations only (27 November 2026):

- https://vesa.org/featured-articles/vesa-adds-adaptive-sync-to-popular-displayport-video-standard/ (summarised)
- https://www.hdmi.org/spec21sub/variablerefreshrate (summarised)

Neither page describes the blanking mechanism, so how DisplayPort Adaptive-Sync
and HDMI VRR are signalled is still stated from general knowledge, and the
copy says so.

Still unavailable:

- https://blurbusters.com/gsync/gsync101-input-lag-tests-and-settings/ could not be opened (HTTP 403, again). Nothing is attributed to it any more except that it is the usual reference for a manual frame-rate cap; no figure is quoted from it.
- https://www.anandtech.com/show/21528/nvidia-mediatek-gsync-scaler could not be opened (the site has closed and the address redirects to its forums). The module's internals are described only as far as PC Perspective measured them.
- Firmware 1.1.10 (reported for 11 September 2026 by Guru3D, Club386 and TweakTown) was seen in search excerpts only; those pages returned HTTP 403 and NVIDIA's update page text lists 1.1.8 as the newest.

What "no separate blanking" leaves out (DCI-339): with a 1920 x 1080
reduced-blanking timing at 360 Hz (an estimate, `twinkit/displaytiming.py`) a
frame is 1,295 lines of which 1,080 are picture, so the picture is drawn in
2.317 ms of the 2.778 ms period the engine calls one scan, 0.461 ms less.
`tests/test_scan_blanking.py` pins the difference; the trace is unchanged.
`NvidiaReflex`'s `GET /api/ledger?monitor=` uses the same module to derive its
scanout from a monitor's timing.

Not modelled in the trace: scan-out blanking, overdrive (see the strip
below), Pulsar's rolling sections and
brightness compensation, frame pacing in the game, NVIDIA Reflex, HDR.

Cross-references: `DellAlienwareOLED39/` (a display twin whose panel has no
backlight to strobe; this twin's template), `DellUltraSharp52/` (one panel
shared by four computers), `PhysicsDisplay/` (what a backlight costs in
watts), `DellAlienwareArea51/` (the desktop on the GPU side of this cable).

## Photos

No photograph ships. Wikimedia Commons was searched on 2026-11-27 and 2026-11-30 for "G-Sync", "G-Sync monitor", "G-Sync module board", "ROG Swift monitor", "PG278Q", "Acer Predator XB monitor" and "gaming monitor 360Hz". No photograph of a G-SYNC module, a G-SYNC monitor or a Pulsar display was found. One screenshot of the NVIDIA app was looked at and declined ([`images.json`](images.json), `declined`).

## Overdrive against the hold time (TI-028)

`GET /api/overdrive` (`backend/app/overdrive.py`, pure) takes a trace's own
frames, reads each scan-to-scan gap from `present_variable`, and reports where
one liquid-crystal pixel is when the next scan starts. The trace, its counters
and the frame responses are unchanged. Parameters: `scenario`, `policy`
(`off`, `fixed`, `variable`; all three when omitted), `tau_ms` (0.5 to 10),
`transition` (`mid`, `full`). The page draws it under the map (not in labs).

Tested: a fixed boost has no error at its tuned 2.78 ms; on the mid-grey step
its overshoot grows with the hold and is 65.7% at 48 Hz; variable overdrive
errs only where the gap changes; black to white clips and falls short at short
holds. Over the default run the worst errors are -39.6% (off), +65.5% (fixed)
and +40.1% (variable).

- **Sourced:** variable overdrive is part of the G-SYNC tier (NVIDIA). The
  module predicts the next frame time largely from the previous one
  (Tom's Hardware, 31 May 2015, reporting NVIDIA) and is tuned to the panel
  (PC Perspective, same day). No NVIDIA document describing the module's
  method was found.
- **Estimate:** the 3 ms time constant.
- **Assumed:** a first-order LCD pixel; one time constant for every
  transition; each frame one step taken from rest; the two transitions; the
  predictor being exactly the previous gap. No percentage is a measurement,
  and nothing is claimed about any monitor model.

## Where the time constant comes from (DCI-313)

`GET /api/lcresponse` (`backend/app/lcresponse.py`, pure) serves a vertically
aligned (VA) liquid-crystal cell worked out from its director equation in
`twinkit/lcresponse.py`. It is the physics behind the single time constant the
strip above assumes. The cell is **not** the twin's panel and not any monitor;
the trace, its counters and every other answer are unchanged. The solve takes
about twelve seconds, so the answers are stored in `backend/app/lc_tables.py`,
written by `python3 NvidiaGSync/scripts/gen_lc_tables.py` (`--check` fails if
the file is stale). Derivation, deviations from the catalog spec and what was
not built: [`spec_lc_response.md`](spec_lc_response.md).

What the page shows under the overdrive strip, all **estimates**:

- Grey 0 to 63 takes 118 ms with no overdrive and 0 to 255 takes 2.1 ms:
  grey 63 sits 2.7% above the 1.975 V threshold, where the field's torque is
  almost cancelled by elasticity.
- One 120 Hz frame of overdrive lands every rise. A fall into black cannot be
  driven below 0 V: 255 to 0 has 26% of its step left.
- The 120 Hz voltage for 0 to 63 (4.07 V), held for one 48 Hz frame, takes a
  4.6% target to 94.7% of white. The right voltage at 48 Hz is 2.89 V.
- Over 48 to 120 Hz, with the frame length known, the best single table misses
  by up to 43% of white, two tables by 37%, a straight line between the two
  ends by 7.0%, and a line through three tuned rates by 2.1%.
- At the twin's 360 Hz ceiling no rise from black lands inside one 2.78 ms
  scan at the 6 V limit.
- Two elastic constants, a redistributed field and a held charge move 0 to 63
  between 80 and 126 ms and the 48 Hz level between 69% and 95%; the finding
  survives each.

**Per frame (second pass).** `GET /api/lcsettle?scenario=&step=&policy=`
(`backend/app/lcsettle.py`, pure) takes every frame of a trace as one grey
step on the same cell (`0-63`, `63-127`, `0-255` or `255-0`), driven for its
own hold at the voltage each overdrive policy picks (off; fixed, for one 360
Hz scan; variable, for the previous hold) and then at the target's own. Each
frame gets `pixelSettleMs`, whether it settled inside the hold, its overshoot
and `blurWithSettlePx` = 960 px/s x (persistence + settle), an upper estimate.
The answers are stored in `backend/app/lc_settle_tables.py`, written by
`python3 NvidiaGSync/scripts/gen_lc_settle.py` (`--check`). The trace and
every earlier answer are unchanged. On the default trace grey 0 to 63 settles
in 184 ms unaided (smear up to 215 px); 63 to 127 settles inside its hold on
0, 16 and 28 of 67 frames off, fixed and variable; 255 to 0 takes 11.5 ms
under every policy. The strip under the director-model strip draws it.

**Checked against a measured cell.** `GET /api/lcfit` (`backend/app/lcfit.py`,
pure; data in `backend/app/lc_fit.py`, written by
`python3 NvidiaGSync/scripts/gen_lc_fit.py` in about 45 s, `--check`) runs the
same `twinkit.lcresponse` solver on the constants Chen and others published
for a VA laboratory cell (Optica 3, 1033, 2016;
https://api.creol.ucf.edu/Publications/11161.pdf), then fits three
combinations (gamma1/K, the threshold through the anisotropy, d dn through the
birefringence) to their measured 8 x 8 matrix (56 transitions, 10 to 90%, with
overdrive and undershoot). Fitted: **51 of 56 within 25%** (rms 14.3% in the
log); with the published constants unchanged, 40 of 56 (21.2%). The fitted
threshold is 2.19 V against the 2.1 V the paper measured, which the fit was
not given. Misses: 1 to 2 (-28%), 1 to 3 (-31%), 1 to 5 (-31%), 2 to 3 (+33%),
7 to 8 (+45%). It is a laboratory cell, not a monitor, and the strip's own
constants are unchanged. The paper does not give its overdrive voltages: the
model drives at its limit (assumed to be the paper's 6.7 V peak voltage) or at
0 V until 90% of the step, reads the eight levels as equal steps of
transmittance, and estimates K11 = K33, pretilt 1.5 degrees and n_o 1.485.

A second, independent working is `tools/lc_response_tables.py` (shooting for
steady states, a sine series for dynamics; it imports nothing from `twinkit`).
`twinkit/tests/test_lcresponse.py` and `backend/tests/test_lcresponse.py`
compare the two.

- **Sourced:** only the ranges the estimated constants sit in. Rotational
  viscosity 93 to 123 mPa s, dielectric anisotropy -3.1 to -4.4 and
  birefringence 0.098 to 0.119 for four negative mixtures
  (https://www.mdpi.com/2073-4352/3/3/483); K11 13.3 to 13.6 pN and K33 14.6
  to 15.3 pN (https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf).
  The 48 to 120 Hz range is the vertical frequency Dell lists for the VA
  S3425DW (https://www.dell.com/en-us/shop/p/APD/210-BRMV/), used as an
  example; Dell does not call it a FreeSync range on that page.
- **Estimate:** every constant of the cell (120 mPa s, 14 pN, anisotropy -4,
  birefringence 0.10, gap 3.5 micrometres, pretilt 1.5 degrees, 6 V limit,
  permittivity 7.6 across the director, storage capacitor equal to the cell's),
  and so every figure above.
- **Not done:** the strip's cell is not fitted to a measured monitor. No reviewer's
  grey-to-grey matrix could be read as numbers on 19 December 2026 (RTINGS,
  TFTCentral, DisplayNinja and others publish them as images or behind
  scripts), nor on one retry on 26 December 2026
  (https://www.rtings.com/monitor/reviews/dell/s3425dw served no response-time
  figures in its text). Backflow, ions and in-plane
  pixel structure are left out. The trace itself gained no settle field (it
  stays byte-identical); the per-frame settle time is on `/api/lcsettle`.

## Failure scenario: `below-the-floor`

`GET /api/frames?scenario=below-the-floor` serves a second trace beside the
happy path (`GET /api/scenarios` lists both; an unknown id is a 404;
`#scenario=below-the-floor` opens it in the UI, and `&phase=held` pauses it
where every frame is shown twice). Thirty frames slide from 90 frames a second
through the 48 Hz floor and are held at 30 and then 15 frames a second.

| Step | Phase | Frames | Variable refresh |
|---|---|---|---|
| 0 | idle | none | nothing |
| 1 | falling | 8 at 90 to 50 fps, in range | 0 repeats, 0 torn, 0 ms |
| 2 | crossing | 4 at 46 to 34 fps | 6 repeat scans, 2 collisions, 2.639 ms waited |
| 3 | held | 12 at 30 fps (max dwell) | 13 repeat scans, 0 collisions |
| 4 | deep | 6 at 15 fps | 18 repeat scans, 0 collisions |

What must still hold, enforced in `backend/tests/test_scenarios.py`: no frame
is torn on the variable-refresh path; the repeat count is exact (37 repeat
scans, recounted from the list of scan starts, and `scans == frames + repeats`
on every step); no two scans are closer than 200 ticks or further apart than
1,500; the time ledger closes on all three paths; the happy path's trace is
byte-identical to a digest pinned before the engine was touched.

**Documented:** a variable-refresh display re-scans the previous frame below
its minimum, and PC Perspective measured the 2013-era module doing so.
**This twin's reading:** the 48 Hz floor, every frame time, and the placement
rule. The January 2026 Pulsar monitors do not behave this way (1 to 360 Hz
since firmware 1.1.4, per TFTCentral), and the UI copy says so.

The engine change is a refactor only: `simulate()` now calls
`build_trace(phase_frames, describe, active, cycle_cost, pulsar_phases)`, and
`app/scenarios.py` runs the same function over its own frames and prose.
