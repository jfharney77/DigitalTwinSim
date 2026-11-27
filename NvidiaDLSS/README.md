# NvidiaDLSS — most of the pixels you see were never rendered

Same architecture as the other twins in this repo, applied to **NVIDIA DLSS**
in its current generation, **DLSS 4.5**: Super Resolution (the game renders
small and a neural network reconstructs each frame at the display's
resolution), Ray Reconstruction (the same, also replacing the denoisers of
ray-traced lighting) and Multi Frame Generation (whole frames the game never
drew, placed between frames it did). It is software for GeForce RTX graphics
cards and it is shipping: the second-generation transformer Super Resolution
model was released with the announcement on 6 January 2026 for all RTX cards,
and Dynamic Multi Frame Generation and the 6X mode on 31 March 2026 for RTX 50
Series cards. A second-generation Ray Reconstruction model was reported for
August 2026 (read second-hand only).

The one idea: **most of the pixels you see were never rendered.** With
Performance-mode upscaling (half the output on each axis, so a quarter of the
pixels) and 4X Multi Frame Generation (one rendered frame in four), 1
displayed pixel in 16 comes from the renderer. NVIDIA states the complement
for DLSS 4: it "generate[s] 15 out of every 16 pixels". At DLSS 4.5's 6X the
share is 1 in 24.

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
| 7 | cost | the cost: 750 + 96 + 144 + 10 ms, about 800 MB | 60 | 240 | 1/16 | 60 Hz | 12.5 ms |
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
  Performance + 4X.
- **Both halves**: with the stages switched off in the same ledger function
  the share is 1/1; with upscaling only, or generation only, it is 1/4.
- **The ledger matches the map**: rendered : upscaled : generated is 1 : 3 : 12
  in pixels and in drawn area.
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

## Where research changed the brief

- **The current version is DLSS 4.5, and its top multiplier is 6X, not 4X.**
  The brief's 1 in 16 is the DLSS 4 arithmetic (and NVIDIA's own statement is
  about DLSS 4). The twin keeps 4X as the body of the trace, because that is
  the sourced figure and NVIDIA says 4X works in every Multi Frame Generation
  title while 6X needs newer files, and adds a last step, `shift`, where
  Dynamic Multi Frame Generation moves to 6X and the share becomes 1/24. The
  signature step id is unchanged.
- **NVIDIA gives "15 of 16" without a derivation.** The DLSS 4 page states the
  figure; that it is a quarter of the pixels in a quarter of the frames is
  arithmetic (and, per a search excerpt, TechPowerUp's reading). The copy says
  so.
- **The frame-rate gain is not the pixel ratio.** NVIDIA claims up to 8X over
  brute-force rendering for DLSS 4, not 16X. The twin models why: the models
  take GPU time. Its own 12X is illustrative.
- **Counting "rendered" and "upscaled" pixels separately inside one frame is
  an accounting convention.** The network writes every output pixel. The copy
  says so at the upscale step and on the map.
- **Ray Reconstruction is not a separate ledger stage.** It is a variant of
  the upscaling network and changes no pixel count, so it lives in the catalog
  and the copy, not in the trace.

## What is sourced, and what is not

- **NVIDIA's statements** (pages opened): "15 out of every 16 pixels" (DLSS
  4); up to three generated frames per rendered frame, up to 8X over
  brute-force rendering, the frame generation model 40% faster with 30% less
  VRAM and run once per rendered frame, optical flow hardware replaced by an
  AI model, flip metering in the display engine with twice the pixel
  processing capability, transformer with double the parameters of the CNN,
  up to 2.5X more AI processing performance (DLSS 4 page). Second-generation
  transformer with five times the compute, Models M / L / K and what each is
  for, FP8 on RTX 40 and 50 doubling inference throughput, heavier cost on RTX
  20 and 30, 6X as five generated frames per rendered frame, "up to 35%" over
  4X in 4K path-traced titles, Dynamic mode as an "automatic transmission",
  "minimal impact to responsiveness" with Reflex, 400+ and 250+ title counts
  (DLSS 4.5 pages). Release on 31 March 2026, driver 595.97, RTX 50 Series
  only, Dynamic mode's incompatibility with frame limiters and V-Sync, 4X in
  all MFG titles and 6X in select ones (release page). All are labelled as
  NVIDIA's in the copy; tests check the attribution.
- **Exact arithmetic**: every pixel, frame and slot count; every share.
- **Illustrative**: the scene and its frame rates (20 native, 60 and 40
  rendered); every GPU microsecond (12.5 ms and 20 ms per 1080p frame, 1.6 ms
  upscale, 1.2 ms + 0.4 ms per generated frame); render cost linear in pixel
  count; 300 MB and 500 MB of video memory; the narration clock and dwell
  costs; the 4K 240 Hz panel as the example display.
- **The twin's own reading, labelled in the copy**: the hold-back of
  `multiplier - 1` display intervals (a model of interpolation; it leaves out
  the model's run time and anything Reflex does); that the rendered frame of
  each interval is shown last; "responsiveness follows the rendered rate";
  that Dynamic Multi Frame Generation would choose 6X at 40 rendered frames a
  second on a 240 Hz panel.
- **Not published on the pages opened, and not invented**: any latency figure
  per multiplier; per-model GPU time or video memory at 4K; the frame
  generation model's inputs in DLSS 4 (NVIDIA restates only that optical flow
  became an AI model); Dynamic mode's lowest multiplier and its switching
  rule; the derivation of 15 of 16. Image quality is not modelled at all.
- **Read second-hand only** (search excerpts, not the page): the per-axis
  render scales of the quality modes (Wikipedia's table; NVIDIA's programming
  guide was not opened); the Balanced figure of about 2227 x 1253; DLSS 4.5
  Ray Reconstruction and its August 2026 timing (several secondary outlets;
  no figure from them is quoted); TechPowerUp's account of flip metering as
  the reason Multi Frame Generation is limited to RTX 50 cards.
- **Sources that could not be opened**: TechPowerUp's RTX 50 technical deep
  dive (HTTP 403); HotHardware's DLSS 4.5 Ray Reconstruction article (HTTP
  403). **Not opened**: Wikipedia's DLSS article; NVIDIA's developer DLSS page
  and programming guide (the integration inputs, jittered colour, depth and
  motion vectors, are stated from general knowledge of that guide); any
  NVIDIA Reflex or Reflex 2 page (Reflex 2 Frame Warp's current availability
  was not checked and the copy says so). Each is marked in its label in the
  anatomy's source list.

Cross-references: `GPU/` (tensor cores, where the models run),
`DellAlienwareOLED39/` and `DellUltraSharp52/` (what a panel does with the
pixels it is sent; the template for the exact pixel ledger),
`DellAlienwareArea51/` (a tower built around an RTX 50 Series card).

Reading levels: the anatomy overview, the intro and all 9 trace steps are
authored at all five levels; the tour intro and its 8 scripts at 1 / 3 / 5.
No product photos, logos or schematic files ship; the only drawing is the
data-driven map.
