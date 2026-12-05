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
assembled a stage at a time, with the costs on screen:

- **pixels**: `displayedPixels == renderedPixels + upscaledPixels +
  generatedPixels`, exactly, on every step. At 4X: 124,416,000 + 373,248,000 +
  1,492,992,000 = 1,990,656,000. `pixelsUnaccounted` exists to be 0.
- **the hero counter**: `renderedPixelShare` (with `renderedShareNum` /
  `renderedShareDen` in lowest terms), computed from that ledger: 1/1, 1/1,
  1/4, 1/16, and 1/24 at 6X.
- **frames**: rendered + generated frames fill the panel's 240 refresh slots,
  one frame per slot.
- **latency**: input is read once per rendered frame, so 60 Hz under a 240 Hz
  picture (40 Hz at 6X), and interpolation holds the newest rendered frame
  back by `multiplier - 1` display intervals: 12.5 ms at 4X, 20.833 ms at 6X.
  NVIDIA documents the ordering (the rendered frame "is essentially held
  back" and shown after the generated ones); the milliseconds are the twin's.
- **GPU time**: `renderUs + upscaleUs + generateUs + unspentUs == 1,000,000`.
  The models take about a quarter of the second, which is why the frame-rate
  multiple over native is 12 where the pixel multiple is 16.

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
| 3 | generate | Multi Frame Generation 4X; the ledger meets the panel | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
| 4 | pace | flip metering: one frame per refresh slot | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
| 5 | display | on the panel; 12x frames from 16x pixels | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
| 6 | latency | the cost: input at the rendered rate (max dwell) | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
| 7 | cost | the cost: 750 + 96 + 144 + 10 ms, 1,054 MB | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
| 8 | shift | heavier scene; Dynamic MFG shifts to 6X | 40 | 240 | 1/24 | 40 Hz | 20.833 ms |

A step authors only the scene, the render mode, the rendered frame rate, the
multiplier and which stages are running. Pixel counts, the share, frame and
slot counts, input rate, hold-back, GPU microseconds, the native
counterfactual and the lit regions are computed.

Key invariants (enforced in `backend/tests/`):

- **The pixel ledger closes on every step, with no tolerance**, and every term
  is recomputed in the test from the resolutions and frame counts.
  `pixelsUnaccounted` is 0 throughout.
- **The pipeline meets the panel from the generate step on and not before**:
  `pixelsShortOfPanel` falls to 0 and stays there.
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
- **The shift to 6X holds the displayed rate and moves every cost**: share,
  input rate and hold-back all get worse while 240 Hz does not change.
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

## When it goes wrong: `input-starved`

`GET /api/pixels?scenario=input-starved` serves a second trace
(`backend/app/scenarios.py`, pure, run through the same ledgers by
`engine.run_steps`); `GET /api/scenarios` lists it, an unknown id is a 404,
and `#scenario=input-starved` opens it in the UI. The happy path is pinned
byte-identical by digest in `tests/test_scenarios.py`.

| Phase | Rendered × multiplier | Shown | Input read | Rendered share |
|---|---|---|---|---|
| `steady` | 60 × 4X | 240 Hz | 60 Hz | 1 in 16 |
| `heavier` | 48 × 5X | 240 Hz | 48 Hz | 1 in 20 |
| `ceiling` | 40 × 6X | 240 Hz | 40 Hz | 1 in 24 |
| `starved` | 30 × 6X | 180 Hz | 30 Hz | 1 in 24 |

What still holds, as tests: input is read once per rendered frame on every
step; rendered + upscaled + generated pixels equal the displayed pixels; and
on the last step the 497,664,000 pixels (60 frames) the panel does not get
are counted in `pixelsShortOfPanel`, not hidden.

- **Documented by NVIDIA:** the 5X and 6X modes, that Dynamic Multi Frame
  Generation changes the multiplier as the game runs, and that the newest
  rendered frame is held back.
- **The twin's reading:** which multiplier Dynamic mode picks at each frame
  rate (NVIDIA publishes no rule), and what a panel does with 180 frames in
  240 slots. Scene costs and frame rates are illustrative.
- The spec asked for output held at 240 Hz throughout. The last step goes one
  further on purpose, so that the loss appears as a row in the ledger.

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
  take GPU time. Its own 12X is illustrative.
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
- **NVIDIA does publish model run times, and one contradicts the twin's
  illustrative figure.** The frame generation guide lists 3.32 ms for 4X at 4K
  on a GeForce RTX 5090 and 5.25 ms on an RTX 5080; the trace uses 2.4 ms per
  rendered frame. The trace was not changed (with NVIDIA's figure the
  illustrative second no longer fits 60 rendered frames), and the copy says
  at the generate and cost steps that the figure is optimistic. The 1.6 ms
  for Super Resolution is inside NVIDIA's range (1.05 ms on an RTX 5090 to
  2.98 ms on an RTX 5070, Preset M, 4K).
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
- **Illustrative**: the scene and its frame rates (20 native, 60 and 40
  rendered); every GPU microsecond (12.5 ms and 20 ms per 1080p frame, 1.6 ms
  upscale, 1.2 ms + 0.4 ms per generated frame); render cost linear in pixel
  count; the narration clock and dwell costs; the 4K 240 Hz panel as the
  example display.
- **The twin's own reading, labelled in the copy**: the hold-back in
  milliseconds, `multiplier - 1` display intervals (arithmetic on NVIDIA's
  documented order, assuming even spacing; it leaves out the model's run time
  and anything Reflex does); "responsiveness follows the rendered rate"; that
  Dynamic Multi Frame Generation would choose 6X at 40 rendered frames a
  second on a 240 Hz panel.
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
