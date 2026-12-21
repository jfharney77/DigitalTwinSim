# NvidiaDLSS — most of the pixels you see were never rendered

Same architecture as the other twins in this repo, applied to **NVIDIA DLSS**
as **DLSS 4.5**, the current generation of its pixel-making features: Super Resolution (the game renders
small and a neural network reconstructs each frame at the display's
resolution), Ray Reconstruction (the same, also replacing the denoisers of
ray-traced lighting) and Multi Frame Generation (whole frames the game never
drew, placed between frames it did). It is software for GeForce RTX graphics
cards and it is shipping: the second-generation transformer Super Resolution
model was released with the announcement on 6 January 2026 for all RTX cards,
and Dynamic Multi Frame Generation and the 6X mode on 31 March 2026 for RTX 50
Series cards. NVIDIA released a second-generation Ray Reconstruction model on
25 August 2026 (early access in the NVIDIA app at first).

**DLSS 5 is newer and is not modelled.** NVIDIA announced it on 16 March 2026
and released it in September 2026 (release page dated 1 September; GeForce RTX
50 Series and GeForce NOW, driver 616.64). It adds "3D-Guided Neural
Rendering", which changes lighting and materials one frame in, one frame out.
NVIDIA calls it "an optional and independent feature" beside Super Resolution,
Multi Frame Generation and Ray Reconstruction, and it adds no pixels, so the
ledger here is unchanged and those three features are still the DLSS 4.5 ones.

The one idea: **most of the pixels you see were never rendered.** With
Performance-mode upscaling (half the output on each axis, so a quarter of the
pixels) and 4X Multi Frame Generation (one rendered frame in four), 1
displayed pixel in 16 comes from the renderer. NVIDIA states the complement
for DLSS 4: it "generate[s] 15 out of every 16 pixels". At DLSS 4.5's 6X the
share is 1 in 24, and NVIDIA states that complement too: DLSS 4.5 "can use AI
to draw 23 out of every 24 pixels seen on the screen" (its DLSS 5 pages).

The trace is one second of 3840 x 2160 at 240 Hz, 1,990,656,000 pixels,
assembled a stage at a time, with the costs on screen.

**Trace decision, 5 December 2026 (DCI-020, `trace_decision.json`): rebuilt.**
The two model run times are NVIDIA's published figures, the GeForce RTX 5090
rows at 4K in its programming guides: 1.05 ms per frame for Super Resolution
(Preset M) and 3.32 ms per rendered frame for 4X frame generation. Before
this the trace used 1.6 ms and 2.4 ms, and the second was below anything
NVIDIA lists. Nothing else was tuned. At NVIDIA's costs a rendered frame
takes 12.5 + 1.05 + 3.32 = 16.87 ms, so the second holds **59 rendered frames
and 236 on the panel, four short of its 240**, and 38 and 228 at 6X. The
signature claim is unaffected: 1 pixel in 16 is a ratio and does not depend
on the frame count. What no longer holds is "the ledger meets the panel".

The ledgers:

- **pixels**: `displayedPixels == renderedPixels + upscaledPixels +
  generatedPixels`, exactly, on every step. At 4X: 122,342,400 + 367,027,200 +
  1,468,108,800 = 1,957,478,400, with `pixelsShortOfPanel` 33,177,600 (four
  frames). `pixelsUnaccounted` exists to be 0.
- **the hero counter**: `renderedPixelShare` (with `renderedShareNum` /
  `renderedShareDen` in lowest terms), computed from that ledger: 1/1, 1/1,
  1/4, 1/16, and 1/24 at 6X.
- **frames**: once generation runs, the rendered frames are the most that
  fit in the GPU's second (`engine.max_rendered_fps`), and rendered +
  generated never exceed the panel's 240 slots: 59 + 177 = 236 at 4X.
- **latency**: input is read once per rendered frame, so 59 Hz under a 236 Hz
  picture (38 Hz under 228 at 6X), and interpolation holds the newest rendered
  frame back by `multiplier - 1` display intervals: 12.712 ms at 4X, 21.93 ms
  at 6X.
  NVIDIA documents the ordering (the rendered frame "is essentially held
  back" and shown after the generated ones); the milliseconds are the twin's.
- **GPU time**: `renderUs + upscaleUs + generateUs + unspentUs == 1,000,000`.
  The models take about a quarter of the second, which is why the frame-rate
  multiple over native is 11.8 where the pixel multiple is 16.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{PipelineView,AnatomyPage,
           CatalogPage,UseCasePage,PixelControls,PixelCounters,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8106 background, frontend :5279
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8106` (override with `API_TARGET`).
  Trace endpoint is `GET /api/pixels` returning `PixelsResponse` (the trace,
  the panel constants, and the `modes` contrast table); also `/api/anatomy`,
  `/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
  Pages: `/` (one second of pixels), `#anatomy`, `#components`, `#usecases`,
  `#tour`, `#tour/<stepId>`, and `#phase=<name>` / `#step=N` deep links.

Phase order: `native → render → upscale → generate → pace → display → latency
→ cost → shift`.

| Step | Phase | What happens | Rendered frames | Displayed frames | Rendered share | Input | Held back |
|---|---|---|---|---|---|---|---|
| 0 | native | every pixel rendered at 4K (the counterfactual) | 20 | 20 | 1/1 | 20 Hz | 0 |
| 1 | render | 1920 x 1080 with depth and motion vectors | 60 | 60 (1080p) | 1/1 | 60 Hz | 0 |
| 2 | upscale | Super Resolution to 3840 x 2160 | 60 | 60 | 1/4 | 60 Hz | 0 |
| 3 | generate | Multi Frame Generation 4X at NVIDIA's 3.32 ms; four frames short of the panel | 59 | 236 | 1/16 | 59 Hz | 12.712 ms |
| 4 | pace | flip metering spaces 236 frames for 240 slots | 59 | 236 | 1/16 | 59 Hz | 12.712 ms |
| 5 | display | on the panel; 11.8x frames from 16x pixels | 59 | 236 | 1/16 | 59 Hz | 12.712 ms |
| 6 | latency | the cost: input at the rendered rate (max dwell) | 59 | 236 | 1/16 | 59 Hz | 12.712 ms |
| 7 | cost | the cost: 737.5 + 61.95 + 195.88 + 4.67 ms, 1,054 MB | 59 | 236 | 1/16 | 59 Hz | 12.712 ms |
| 8 | shift | heavier scene; Dynamic MFG shifts to 6X | 38 | 228 | 1/24 | 38 Hz | 21.93 ms |

### The multiplier ladder

`GET /api/pixels` also carries `multipliers` (`engine.ladder_table`), shown as a
table under the trace with a picker over the four scene costs: every setting
from off to 6X, Performance mode throughout, with
`rendered = min(max_rendered_fps, 240 // m)`. The trace itself is unchanged.
On the standard scene:

| Setting | Input reads/s | Frames shown/s | Added wait |
|---|---|---|---|
| off | 73 | 73 | 0 |
| 2X | 65 | 130 | 7.69 ms |
| 3X | 62 | 186 | 10.75 ms |
| 4X | 59 | 236 | 12.71 ms |
| 5X | 48 | 240 | 16.67 ms |
| 6X | 40 | 240 | 20.83 ms |

5X shows 4 frames a second more than 4X for 11 fewer input reads; 6X the same
4 for 19 fewer. **The `240 // m` limit is an assumption** (V-Sync or a frame
limiter holding the output to 240). Neither NVIDIA guide read for it (frame
generation 310.7.0, Streamline DLSS-G, 12 December 2026) says a fixed
multiplier does that by itself. With no limit the card would render 56 at 5X
and 54 at 6X, and the table says so on those rows. The added wait is the
hold-back only, not click-to-photon latency. The ladder is not served with the
fixed-share what-if, which changes the render model.

A step authors only the scene, the render mode, the rendered frame rate, the
multiplier and which stages are running. Pixel counts, the share, frame and
slot counts, input rate, hold-back, GPU microseconds, the native
counterfactual and the lit regions are computed.

Key invariants (enforced in `backend/tests/`):

- **The pixel ledger closes on every step, with no tolerance**, and every term
  is recomputed in the test from the resolutions and frame counts.
  `pixelsUnaccounted` is 0 throughout.
- **The pipeline comes within frames of the panel and counts the rest**:
  `displayedPixels + pixelsShortOfPanel` is the panel's total on every step;
  the shortfall is 33,177,600 (4 frames) at 4X and 99,532,800 (12) at 6X.
- **The hero counter is the ledger's ratio in lowest terms**, equals render
  scale squared over the multiplier, and reproduces NVIDIA's 15 of 16 at
  Performance + 4X and NVIDIA's 23 of 24 at Performance + 6X.
- **Both halves**: with the stages switched off in the same ledger function
  the share is 1/1; with upscaling only, or generation only, it is 1/4.
- **The ledger matches the map**: rendered : upscaled : generated is 1 : 3 : 12
  in pixels and in drawn area.
- **The map draws two flows**, as markers that move from each network through
  flip metering to the panel: the pixels Super Resolution fills in and the
  frames frame generation makes. Their rates are the trace's `upscaledPixels`
  and `generatedFrames`, so a path has no markers before its network is
  switched on. Marker speed is illustrative: faster means more.
- **Input is sampled at the rendered rate on every step**, never the displayed
  rate; the counterfactual interval (every frame rendered) is the display
  interval.
- **Hold-back is `multiplier - 1` display intervals** when generating, 0
  otherwise.
- **Latency is the unique longest stage** (`cycleCost` max): the honest cost.
- **The GPU second is fully accounted** on every step; native rendering spends
  all of it on 20 frames; the frame-rate multiple is smaller than the pixel
  multiple, and the renderer's lost pixel rate equals the share of the second
  the models took.
- **The shift to 6X nearly holds the displayed rate and moves every cost**:
  the picture loses 8 frames in 236 while the input loses 21 reads in 59, and
  share and hold-back get worse.
- **The model costs are NVIDIA's and nothing is tuned around them**: the
  constants equal the published RTX 5090 rows, the unpublished multipliers lie
  on the line through NVIDIA's two points, the scene costs are unchanged, and
  once generation runs the rendered rate is the most that fits.
- **Every row of the mode table is what filling the panel asks** (60 rendered
  at 4X, 40 at 6X); the trace reaches 59 and 38.
- **Every row of the mode table sums to the panel**: 1/1, 4/9, 1/4, 1/8, 1/16,
  1/24, 1/54.
- **Geometry** (`tests/test_anatomy.py`): the rendered quarter is exactly one
  sixteenth of the ledger strip's area; every frame and quarter is drawn in
  exactly 3840 : 2160; the rendered frame is four equal quarters tiling one
  frame; the generated frames are the largest thing drawn; the one input
  sample sits under the rendered frame and under no generated frame; input is
  wired to the game and nothing else, and no wire reaches the frame generation
  model from the game, the input or the renderer; every frame reaches the
  panel through flip metering; the pipeline reads left to right above the
  ledger.

Tour: 8 beats, 250 s, signature step **`one-pixel-in-sixteen`**, pinned to the
`generate` step (the step whose label and ledger make the same claim).

## 236 for 240 is the edge of the cliff

The `pace` step spaces 236 frames over 240 slots and treats every rendered
frame as taking the same 16.87 ms. `GET /api/pacing` and the **Frame pacing**
page (`#pacing`) ask what happens when the render interval wobbles
(DCI-353). The pacer plans each batch of four from an average of earlier
intervals, before it knows when the next rendered frame will arrive, and the
error turns into a queue, uneven spacing or dropped frames. Nothing in the
trace or in a scenario changes: this is a separate route.

**Every figure is an estimate from the twin's own model.** NVIDIA publishes
the 1.05 ms and 3.32 ms model times inside the 16.87 ms, the order of a batch
(three generated frames, then the rendered one), and that frames should be
presented with roughly equal spacing. It publishes no render-time spread, no
predictor and no latency. The 10% wobble, the predictor and its weight of
0.25, the 5% plan margin and the 225 a second cap are assumptions.

Seed 351, 20,000 rendered frames, 10% wobble. Variable refresh, fixed 240 Hz
in brackets. Latency is the mean time from a frame's content instant to its
display; judder is the RMS of that time about its mean.

| Operating point | Pacer | Latency ms | Judder ms | Dropped |
|---|---|---|---|---|
| 4X as in the trace (237 a second) | show every frame | 28.82 (30.87) | 8.34 (8.52) | 0 |
| same | plan 5% short | 19.61 (21.62) | 7.88 (7.90) | 0 |
| same | drop frames that are late | 13.76 (14.74) | 1.00 (1.45) | 1.78% |
| 4X capped at 225 a second | plan 5% short | 14.25 (16.32) | 1.55 (1.95) | 0 |
| 4X, a limiter that waits | plan 5% short | 13.23 (15.31) | 0.42 (1.27) | 0 |
| 3X at the same rendered rate | plan 5% short | 11.85 (13.93) | 1.26 (1.74) | 0 |
| 4X, no wobble | show every frame | 12.65 (14.74) | 0 (1.20) | 0 |

- With no wobble the latency is the trace's hold-back: three output
  intervals, 12.65 ms at 59.28 rendered frames a second (the trace prints
  12.712 ms because it counts 59 whole frames).
- At 236 of 240 the panel is a queue at 98.8% utilisation. A late frame
  starts a backlog that drains at the panel's 4.167 ms minimum interval.
  Planning short does not help much, because the plan already asks for less
  than the panel allows.
- Headroom fixes it: a cap 6% under the panel, or 3X, brings judder from
  about 8 ms to about 1.5 ms and drops nothing.
- **The show-every-frame row grows with run length.** Its planned service
  time equals the arrival mean, so it has no steady state. The growth is
  slow, like the square root of the logarithm of the run: 26.61 ms at 2,000
  frames, 28.82 at 20,000, 29.26 at 100,000. The plan-5%-short row settles.
- The frames the drop-late pacer loses are rendered frames (99% of them): a
  batch ends on its rendered frame.
- Correlated render times make every queueing row worse. The table uses
  independent draws; with a 0.8 correlation between neighbours the
  plan-5%-short row is 64.51 ms and 50.82 ms.

Four closed forms are tested against the simulation, not just stated
(`backend/tests/test_pacing.py`): the predictor's miss (1.803 ms against
1.798), judder with no carry-over (0.844 against 0.842), Kingman's backlog
with the panel as the server (6.83 ms against 7.03), and the fixed-refresh
floor (2.083 ms and 1.203 ms, both exact to three places).
[`spec_pacing.md`](spec_pacing.md) has the model, the derivations, what
would falsify it and a table of where the built figures differ from the
catalog spec, whose own table reproduces only with the first frame of each
batch delayed one interval. `tools/dlss_pacing_tables.py` is a second
implementation that imports nothing from the twin; the two agree on every
row.

## When it goes wrong: `input-starved`

`GET /api/pixels?scenario=input-starved` serves a second trace
(`backend/app/scenarios.py`, pure, run through the same ledgers by
`engine.run_steps`); `GET /api/scenarios` lists it, an unknown id is a 404,
and `#scenario=input-starved` opens it in the UI. The happy path is pinned
byte-identical by digest in `tests/test_scenarios.py` (digests re-taken on
5 December 2026, when the trace was rebuilt).

The scenario was rebuilt on the same NVIDIA costs. It no longer starts from
the happy path's fixed 4X (59 rendered, 236 shown). It starts with Dynamic
mode on, which by this twin's rule takes 5X: 48 rendered frames fill the
panel, and the input rate has already fallen from 59 to 48.

| Phase | Scene (ms per 1080p frame) | Rendered × multiplier | Shown | Input read | Rendered share |
|---|---|---|---|---|---|
| `steady` | 12.5 | 48 × 5X | 240 Hz | 48 Hz | 1 in 20 |
| `heavier` | 16 | 40 × 6X | 240 Hz | 40 Hz | 1 in 24 |
| `ceiling` | 20 | 38 × 6X | 228 Hz | 38 Hz | 1 in 24 |
| `starved` | 28 | 29 × 6X | 174 Hz | 29 Hz | 1 in 24 |

The rule (the twin's reading, tested in
`test_the_multiplier_is_the_smallest_that_fills_the_panel`): the smallest
multiplier whose rendered frames fit in the GPU's second and fill the panel,
rendering only the frames it needs; the highest multiplier and every frame
that fits when none does. No frame rate is authored outside it.

What still holds, as tests: input is read once per rendered frame on every
step; rendered + upscaled + generated pixels equal the displayed pixels; the
panel holds 240 on two steps while the input rate falls; and the pixels the
panel does not get (99,532,800, 12 frames, at `ceiling`; 547,430,400, 66
frames, at `starved`) are counted in `pixelsShortOfPanel`, not hidden.

- **Documented by NVIDIA:** the 5X and 6X modes, that Dynamic Multi Frame
  Generation changes the multiplier as the game runs, and that the newest
  rendered frame is held back; the Super Resolution run time and the 2X and
  4X frame generation run times on a GeForce RTX 5090 at 4K.
- **The twin's reading:** which multiplier Dynamic mode picks (NVIDIA
  publishes no rule); the 5X and 6X run times, 4.12 and 4.92 ms, a straight
  line through NVIDIA's 1.72 and 3.32 ms; and what a panel does with 228 or
  174 frames in 240 slots. Scene render times are illustrative.
- The spec asked for output held at 240 Hz throughout. At NVIDIA's costs it
  is held on two steps, and the last two show the loss as a row in the
  ledger.

## What if part of the frame does not shrink: `fixed-share`

The linear-in-pixels render cost is this twin's assumption, and the
`fixed-share` scenario (DCI-190) makes it a dial: a share f of the 1080p
frame cost that does not scale with pixels, `t(p) = f*c1 + (1 - f)*c1*p/p1`.
f is **illustrative**, differs by game and card, and is 0 everywhere else, so
every default number is unchanged. With c1 = 12.5 ms and NVIDIA's 1.05 ms
Super Resolution time, the speedup over native 4K is 3.69x (Performance) at
f = 0 and 2.58x at f = 0.4; Ultra Performance goes from 7.57x to 3.73x.
Performance mode's own frame (13.55 ms, 73 whole frames a second) does not
move; native 4K goes from 20 to 28.6 frames a second. `GET /api/fixedshare`
serves the grouped bars.

## Where research changed the brief

- **The version followed is DLSS 4.5, and its top multiplier is 6X, not 4X.**
  The brief's 1 in 16 is the DLSS 4 arithmetic. The twin keeps 4X as the body
  of the trace, because NVIDIA says 4X works in every Multi Frame Generation
  title while 6X needs newer files, and adds a last step, `shift`, where
  Dynamic Multi Frame Generation moves to 6X and the share becomes 1/24. The
  signature step id is unchanged.
- **NVIDIA gives "15 of 16" and "23 of 24" without a derivation.** That each
  is a quarter of the pixels in a quarter (a sixth) of the frames is
  arithmetic. The copy says so.
- **The frame-rate gain is not the pixel ratio.** NVIDIA claims up to 8X over
  brute-force rendering for DLSS 4, not 16X. The twin models why: the models
  take GPU time. Its own 11.8X rests on an illustrative scene.
- **Counting "rendered" and "upscaled" pixels separately inside one frame is
  an accounting convention.** The network writes every output pixel. The copy
  says so at the upscale step and on the map.
- **Ray Reconstruction is not a separate ledger stage.** NVIDIA describes it
  as unified with Super Resolution in one model; it changes no pixel count, so
  it lives in the catalog and the copy, not in the trace.

## What the November 2026 verification pass changed

Every source was re-read as raw page text or PDF text on 2026-11-27; the
record is `VERIFICATION.md`. Nothing attributed to NVIDIA turned out to be
invented. What changed:

- **DLSS 5 exists** and the copy no longer calls DLSS 4.5 "the current
  version" without saying so (see the top of this file).
- **"23 out of every 24 pixels" is NVIDIA's own sentence**, so the 6X share is
  now sourced, pinned by `test_the_ledger_reproduces_nvidias_twenty_three_of_twenty_four`.
- **The render scales are now from NVIDIA's DLSS programming guide**
  (scaling ratio 3.0, 2.0, 1.724, 1.5), not from a search summary of
  Wikipedia. The values did not change.
- **The hold-back is documented, not only the twin's reading.** NVIDIA's
  Frame Generation programming guide says the later rendered frame "is
  essentially held back" and that the pacer shows "three generated frames
  followed by one rendered frame". The millisecond figures remain the twin's
  arithmetic; NVIDIA publishes none.
- **Video memory is now NVIDIA's figure, and the trace number changed:**
  300 + 500 = 800 MB (illustrative) became 456 + 598 = 1,054 MB (NVIDIA's
  approximate 4K figures for Super Resolution Preset M and for frame
  generation).
- **NVIDIA does publish model run times, and the trace now uses them**
  (trace decision of 5 December 2026). The frame generation guide lists 3.32
  ms for 4X at 4K on a GeForce RTX 5090 and 5.25 ms on an RTX 5080; the trace
  used 2.4 ms per rendered frame until then, below anything NVIDIA lists, and
  the November pass left it with a caveat. It is now 3.32 ms, and Super
  Resolution moved from an illustrative 1.6 ms to the same card's published
  1.05 ms so that both model times are one card's rows. The second no longer
  fits 60 rendered frames: it fits 59, and the panel is four frames short.
- **Second-generation Ray Reconstruction** is confirmed on NVIDIA's own page
  (25 August 2026), no longer second-hand.
- **The map's flip-metering text** no longer gives flip metering as the reason
  the rendered frame is shown last; the reason is interpolation order.

## What is sourced, and what is not

- **NVIDIA's statements, confirmed verbatim in raw page text**: "15 out of
  every 16 pixels" (DLSS 4); up to three generated frames per rendered frame,
  up to 8X over brute-force rendering, the frame generation model 40% faster
  with 30% less VRAM and run once per rendered frame, optical flow hardware
  replaced by an AI model, flip metering in the display engine with twice the
  pixel processing capability, transformer with double the parameters of the
  CNN, up to 2.5X more AI processing performance (DLSS 4 page).
  Second-generation transformer with five times the compute, Models M / L / K
  and what each is for, FP8 on RTX 40 and 50 doubling inference throughput,
  heavier cost on RTX 20 and 30, 6X as five generated frames per rendered
  frame, "up to 35%" over 4X in 4K path-traced titles, Dynamic mode as an
  "automatic transmission", "minimal impact to responsiveness" with Reflex,
  400+ and 250+ title counts (DLSS 4.5 page, 6 January 2026). Release on 31
  March 2026, driver 595.97, RTX 50 Series only, Dynamic mode's
  incompatibility with frame limiters and V-Sync, 4X in all MFG titles and 6X
  in select ones (release page). "23 out of every 24 pixels" (DLSS 5 pages).
  Second-generation Ray Reconstruction, 20% more parameters (Gamescom page).
- **NVIDIA's programming guides, read as PDF text**: the scaling ratio of each
  mode; colour, motion vectors and depth on every frame with sub-pixel jitter;
  frame generation's inputs; the held-back rendered frame and the presentation
  order; execution times and video memory at 4K; Reflex required with frame
  generation; 2X on RTX 40 or higher and Dynamic / 3X to 6X on RTX 50.
- **Exact arithmetic**: every pixel, frame and slot count; every share.
- **Sourced since 5 December 2026**: the two model run times in the trace,
  1.05 ms Super Resolution and 3.32 ms 4X frame generation (1.72 ms at 2X),
  NVIDIA's GeForce RTX 5090 rows at 4K. NVIDIA calls the first "a rough
  estimate" measured "without a 3D renderer" and the second "representative
  data" benchmarked "across multiple games".
- **Derived from those, and the twin's**: the 3X, 5X and 6X generation times
  (2.52, 4.12, 4.92 ms), on the straight line through NVIDIA's two points;
  the rendered frame rates once generation runs (59, 38, and the scenario's),
  which are the most that fit; reading NVIDIA's "4x Cost (ms)" as a cost per
  rendered frame.
- **Illustrative**: the scene and its render time (12.5 ms and 20 ms per
  1080p frame; 16 and 28 ms in the failure scenario), so also the 20 native
  frames and the 60 rendered before generation is on; render cost linear in
  pixel count; the narration clock and dwell costs; the 4K 240 Hz panel as the
  example display.
- **The twin's own reading, labelled in the copy**: the hold-back in
  milliseconds, `multiplier - 1` display intervals (arithmetic on NVIDIA's
  documented order, assuming even spacing; it leaves out the model's run time
  and anything Reflex does); "responsiveness follows the rendered rate"; that
  Dynamic Multi Frame Generation would choose 6X in the heavier scene, and the
  rule the failure scenario gives it; what a panel does with 236 frames in
  240 slots.
- **Estimates, labelled on the page (DCI-353)**: everything `/api/pacing`
  serves except the three per-frame times. The render-time wobble, the
  predictor, the plan margin, the cap and the pan speed are assumptions, and
  the latencies and judder are what the twin's model makes of them.
- **Not published by NVIDIA in anything read, and not invented**: any latency
  figure per multiplier; frame generation run times at 5X or 6X; Dynamic
  mode's lowest multiplier and its switching rule; the derivation of 15 of 16
  or 23 of 24. Image quality is not modelled at all.
- **Read from an Internet Archive copy** (the live sites refuse automated
  fetches): TechPowerUp's RTX 50 technical deep dive (Multi Frame Generation
  limited to RTX 50 because of the flip-metering hardware and the improved
  tensor cores); HotHardware's DLSS 4.5 Ray Reconstruction article (no figure
  quoted).
- **Still not checked**: Reflex 2 Frame Warp's current availability (the copy
  says so); NVIDIA's Ray Reconstruction integration guide was downloaded but
  nothing in the twin rests on it. An independent measurement (Tom's
  Hardware, RTX 5070, Cyberpunk 2077: 53.2 ms at 4X, 52.6 ms at 6X) was read
  and is consistent with the twin's model, in which the hold-back at a fixed
  rendered rate barely moves between 4X and 6X; it is not quoted in the copy.

Cross-references: `GPU/` (tensor cores, where the models run),
`DellAlienwareOLED39/` and `DellUltraSharp52/` (what a panel does with the
pixels it is sent; the template for the exact pixel ledger),
`DellAlienwareArea51/` (a tower built around an RTX 50 Series card).

Reading levels: the anatomy overview, the intro and all 9 trace steps are
authored at all five levels; the tour intro and its 8 scripts at 1 / 3 / 5.
No NVIDIA product image, logo or schematic file ships; the only drawing is the
data-driven map, and the one photograph is listed under Photos.

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `rtx5090-palit-card` | `what-the-models-cost` | `tensor-cores` | A GeForce RTX 5090 (a Palit GameRock card). DLSS is software; this is the kind of hardware it runs on. The tensor cores and the video memory this map draws are under the cooler. (Commons file "Palit GeForce RTX 5090 Gamerock 20250530 HOF4166 RAW-Export.png") | PantheraLeo1359531 · CC BY 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "DLSS" and "RTX 5090". DLSS is software, so the photograph is of hardware it runs on and is captioned as that.
