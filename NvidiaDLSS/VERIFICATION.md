# NvidiaDLSS — source verification, 2026-11-27

Every source the twin cites was fetched again and read as raw text: HTML
downloaded with `curl` and stripped of tags locally, PDFs downloaded from
NVIDIA's GitHub repository and extracted with `mutool draw -F txt`. No
summarising tool stands between any quotation below and its page. Search
results were used only to find URLs.

**Result in one line:** nothing attributed to NVIDIA was invented. One trace
number changed (video memory, 800 MB to 1,054 MB), one illustrative timing is
now known to be below NVIDIA's published figure and says so in the copy, the
hold-back ordering turned out to be documented by NVIDIA, and a newer DLSS
version (DLSS 5) exists and is now named.

## Sources

| Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|
| NVIDIA, DLSS 4 introduces Multi Frame Generation (January 2025) | confirmed | https://www.nvidia.com/en-us/geforce/news/dlss4-multi-frame-generation-ai-innovations/ | raw page text | Verbatim: "enable DLSS 4 to generate 15 out of every 16 pixels"; "generates up to three additional frames per traditionally rendered frame"; "multiply frame rates by up to 8X over traditional brute-force rendering"; "40% faster, uses 30% less VRAM, and only needs to run once per rendered frame to generate multiple frames"; "replacing hardware optical flow with a very efficient AI model"; hardware Flip Metering "shifts the frame pacing logic to the display engine"; "twice the pixel processing capability"; "double the parameters of the CNN model"; "up to 2.5X more AI processing performance"; DLSS 3 frame generation "uses game data such as motion vectors and depth, and an optical flow field". The twin's "runs once per rendered frame however many frames it produces" was tightened to NVIDIA's wording. |
| NVIDIA, DLSS 4.5 announcement (6 January 2026) | confirmed | https://www.nvidia.com/en-us/geforce/news/dlss-4-5-dynamic-multi-frame-gen-6x-2nd-gen-transformer-super-res/ | raw page text | Date "January 06, 2026"; second-generation transformer "utilizing five times the compute power of the original transformer model"; "By leveraging FP8 precision capabilities, the hardware doubles inference throughput" (RTX 40 and 50); RTX 20 and 30 "lack native FP8 support, so Models M and L carry a heavier performance impact"; Model M for Performance, Model L for 4K Ultra Performance, Preset K for the rest; "five additional frames for every single natively rendered one"; "by up to 35%"; "functions like an automatic transmission"; "minimal impact to responsiveness"; "over 400 games and apps"; "Over 250 games and apps". Super Resolution available that day for all RTX GPUs; Dynamic and 6X "This Spring" for RTX 50. |
| NVIDIA, DLSS 4.5 Dynamic Multi Frame Generation and 6X released (31 March 2026) | confirmed | https://www.nvidia.com/en-us/geforce/news/dlss-4-5-dynamic-multi-frame-generation-6x-mode-released/ | raw page text | Date "March 31, 2026"; "GeForce Game Ready Driver 595.97 WHQL, or newer, is required"; RTX 50 Series only; "Dynamic mode is currently not compatible with frame rate limiters and V-Sync"; "In all titles compatible with DLSS Multi Frame Generation, users can activate 4X ... in select titles using more recent Frame Generation .dlls, users can select up to 6X". |
| NVIDIA, DLSS Super Resolution Programming Guide, revision 310.6.0 (March 2026) | confirmed; replaces a second-hand source; corrected one number | https://raw.githubusercontent.com/NVIDIA/DLSS/main/doc/DLSS_Programming_Guide_Release.pdf | PDF text | Section 3.7.1 table: scaling ratio 3.0 Ultra Performance, 2.0 Performance, 1.724 Balanced, 1.5 Quality, 1.0 DLAA. The twin's render scales (previously from a search summary of Wikipedia) are confirmed and re-attributed. Inputs: "raw color buffer", "Screen space motion vectors", "The depth buffer", "sub-pixel viewport jitter" (previously "from general knowledge"). Motion vectors "map a pixel from the current frame to its position in the previous frame". Video memory table: Preset M at 3840x2160 on RTX 50 / 40 series, 456.02 MB: **`UPSCALE_MODEL_VRAM_MB` 300 to 456**. Execution-time table (Performance mode, 4K, no renderer): Preset M 1.05 ms RTX 5090, 1.74 ms RTX 5080, 2.98 ms RTX 5070, 11.10 ms RTX 3060; Preset K 5.05 ms RTX 3060. The twin's illustrative 1.6 ms is inside that range; the old statement that NVIDIA publishes no such figures was removed. |
| NVIDIA, DLSS Frame Generation SDK Programming Guide, version 310.7.0 (June 2026) | confirmed a twin reading; corrected one number; contradicts one illustrative figure | https://raw.githubusercontent.com/NVIDIA/DLSS/main/doc/DLSS-FG%20Programming%20Guide.pdf | PDF text | "Because DLSS-FG is an interpolation process, the algorithm requires both frame 1 and 2 as input"; "frame 2 is essentially held back to allow for the insertion and display of the interpolated frame"; with Multi Frame Generation "The pacer then paces all four frames (three generated frames followed by one rendered frame)" and "the resulting additional latency is minimal". The hold-back and "rendered frame shown last", previously the twin's own reading, are now attributed; the millisecond values stay the twin's arithmetic. Inputs: colour buffers of the current and previous frames, depth, per-pixel motion vectors, camera matrices, optional UI hint data, with "predicted optical flow". VRAM estimate at 4K: 598 MB, which "does not change significantly ... between single-frame and multi-frame generation": **`GENERATE_MODEL_VRAM_MB` 500 to 598**. Execution time at 4K: RTX 5090 1.72 ms (2x), 3.32 ms (4x); RTX 5080 2.84 / 5.25 ms. The trace's illustrative 2.4 ms per rendered frame at 4X is below both; the trace was left as it is and the copy now says the figure is optimistic. That the "4x cost" is per rendered frame is this pass's reading of the table header, consistent with NVIDIA Research's "around 1ms" per generated frame. No 5X or 6X timings are listed. |
| NVIDIA, RTX UI Developer Guidelines (2026) | confirmed | https://raw.githubusercontent.com/NVIDIA/DLSS/main/doc/RTX%20UI%20Developer%20Guidelines.pdf | PDF text | "DLSS Frame Generation requires NVIDIA Reflex Low Latency integration and enablement"; "DLSS Frame Generation 2x is available for RTX 40 Series RTX graphics cards or higher"; "DLSS Frame Generation Dynamic, 3x - 6x are available for RTX 50 Series". Copy changed from "pairs with Reflex" to "requires". |
| NVIDIA Research, DLSS 4 | confirmed (new source) | https://research.nvidia.com/labs/adlr/DLSS4 | raw page text | Frame generation is interpolation using "motion vectors, depth, masks"; split network, "One half of the network runs once for every input frame pair ... The other (much smaller) half runs once for every generated output frame"; "each of the three new frames ... can be generated in around 1ms on average on a GeForce RTX 5090"; Reflex Frame Warp described. |
| NVIDIA, DLSS 4.5 Ray Reconstruction announced (31 May 2026) | confirmed (new source) | https://www.nvidia.com/en-us/geforce/news/dlss-4-5-ray-reconstruction-1000-rtx-games-apps-out-now/ | raw page text | "DLSS 4.5 Ray Reconstruction is coming this August"; "35% more compute capability, and processes 20% more parameters, while maintaining similar performance". |
| NVIDIA, GeForce at Gamescom 2026 (25 August 2026) | confirmed; replaces a second-hand source | https://www.nvidia.com/en-us/geforce/news/gamescom-2026-nvidia-geforce-rtx-dlss-4-5-announcements/ | raw page text | "DLSS 4.5 Ray Reconstruction is available now, adding a new 2nd generation transformer model"; early access in the NVIDIA app, "an official release will follow in September"; "Preset F"; "The model is unified with DLSS Super Resolution". Copy changed from "reported for August 2026 (second-hand)" to the dated fact. |
| NVIDIA, DLSS 5 available now (1 September 2026) | corrected the twin's "current version" (new source) | https://www.nvidia.com/en-us/geforce/news/dlss-5-3d-guided-neural-rendering/ | raw page text | DLSS 5 "is available starting now in NBA 2K27 ... for all GeForce RTX 50 Series GPUs and laptops, and GeForce NOW"; driver "616.64 WHQL"; "a strict one-frame-in, one-frame-out model"; "DLSS 5 operates as an optional and independent feature, giving studios flexibility to enable it alongside Super Resolution, Multi Frame Generation and Ray Reconstruction". And: "today's suite of DLSS 4.5 technologies can use AI to draw 23 out of every 24 pixels seen on the screen", which sources the 1/24 share (new constant `NVIDIA_GENERATED_OF_6X`, new test). |
| NVIDIA, DLSS 5 announcement (16 March 2026) | confirmed (new source, not cited in the twin) | https://www.nvidia.com/en-us/geforce/news/dlss5-breakthrough-in-visual-fidelity-for-games/ | raw page text | "DLSS 4.5 uses AI to draw 23 out of every 24 pixels seen on the screen." |
| NVIDIA Developer, DLSS overview | confirmed | https://developer.nvidia.com/rtx/dlss | raw page text | "Last Updated: October 2026 (DLSS 4.5 Plugin Package contains SL 2.14.16 / NGX 310.9.16)"; "generate up to five frames per rendered frame". Confirms DLSS 4.5 is still the current generation of Super Resolution and frame generation. |
| NVIDIA, DLSS technology page | confirmed (not cited in the twin) | https://www.nvidia.com/en-us/geforce/technologies/dlss/ | raw page text | "DLSS 4.5 introduced Dynamic Multi Frame Generation and a second-gen transformer model for Super Resolution and Ray Reconstruction. DLSS 5 adds lifelike lighting and materials with 3D-Guided Neural Rendering". |
| NVIDIA/DLSS GitHub releases | confirmed (not cited in the twin) | https://api.github.com/repos/NVIDIA/DLSS/releases | raw JSON | SDK 310.5.0 (6 January 2026) "Added Preset L and M"; 310.6.0 (21 April 2026) "Added DLSS Frame Generation 5x and 6x Modes"; 310.9.1 (8 September 2026) "Added DLSS Ray Reconstruction Transformer Mode (Preset F)"; latest 310.9.16 (16 October 2026). |
| Wikipedia, Deep Learning Super Sampling | confirmed | https://en.wikipedia.org/w/index.php?title=Deep_Learning_Super_Sampling&action=raw | raw wikitext | Quality-preset table: 1.50x / 66.7%, 1.72x / 58.0%, 2.00x / 50.0%, 3.00x / 33.3%. Agrees with NVIDIA's guide, which is now the cited source. It was also where this pass first saw DLSS 5 and the Ray Reconstruction dates; each was then read on NVIDIA's own page. |
| TechPowerUp, RTX 50 technical deep dive, page 4 | confirmed, with one addition | https://web.archive.org/web/2025/https://www.techpowerup.com/review/nvidia-geforce-rtx-50-technical-deep-dive/4.html (live URL serves a bot check) | raw page text of the Internet Archive copy | "Multi-frame generation is exclusive to the RTX 50 series due to its reliance on Blackwell's flip-metering hardware unit and the improved tensor cores". The twin had given flip metering alone; the catalog now names both. |
| HotHardware, NVIDIA debuts DLSS 4.5 Ray Reconstruction | confirmed | https://web.archive.org/web/2026/https://hothardware.com/news/nvidia-debuts-dlss-45-ray-reconstruction (live URL returns 403) | raw page text of the Internet Archive copy | Dated 25 August 2026; "second-generation transformer architecture". No figure is quoted from it; NVIDIA's own page now carries the claim. |
| Tom's Hardware, hands-on with DLSS 4.5 Dynamic Multi Frame Generation | read for context, not cited in the twin | https://www.tomshardware.com/pc-components/gpus/we-go-hands-on-with-nvidias-dlss-4-5-dynamic-multi-frame-generation-and-its-5x-and-6x-multipliers-more-generated-frames-now-tailor-made-for-your-monitors-refresh-rate | raw page text | Measured PC latency on an RTX 5070 in Cyberpunk 2077: 35.0 ms off, 46.6 ms 2X, 53.2 ms 4X, 52.6 ms 6X. Consistent with the twin's model, where at a fixed rendered rate the hold-back is (m - 1)/m of the rendered interval and barely moves from 4X to 6X. Not quoted in the copy. |
| heise online, DLSS 4.5 new Ray Reconstruction model | read for context, not cited | https://www.heise.de/en/news/DLSS-4-5-Nvidia-releases-new-ray-reconstruction-model-11425666.html | raw page text | Agrees with NVIDIA's Gamescom page on the date and Preset F. |

## What changed in the twin

| Where | Old | New |
|---|---|---|
| `engine.py` `UPSCALE_MODEL_VRAM_MB` | 300 (illustrative) | 456 (NVIDIA programming guide, Preset M, 4K, approximate) |
| `engine.py` `GENERATE_MODEL_VRAM_MB` | 500 (illustrative) | 598 (NVIDIA frame generation guide, 4K estimate) |
| Trace `modelVramMb` | 0, 0, 300, 800, 800, 800, 800, 800, 800 | 0, 0, 456, 1054, 1054, 1054, 1054, 1054, 1054 |
| "about 800 MB ... illustrative" (engine prose at all five levels, tour, README) | illustrative | 1,054 MB, NVIDIA's approximate figures |
| "NVIDIA does not publish [GPU time, memory] on the pages read" | stated | removed; NVIDIA's published ranges are quoted, and the 2.4 ms frame generation figure is called optimistic against NVIDIA's 3.32 ms |
| Hold-back | "the twin's model of interpolation" | ordering attributed to NVIDIA's frame generation guide, quoted; milliseconds still the twin's arithmetic |
| 1/24 at 6X | the twin's arithmetic only | also NVIDIA's "23 out of every 24 pixels"; `NVIDIA_GENERATED_OF_6X = (23, 24)` and a test |
| "DLSS 4.5, the current version" | stated | "the 2026 version" / "the version followed"; DLSS 5 named as newer, optional and not modelled |
| Second-generation Ray Reconstruction | "reported for August 2026", second-hand | released 25 August 2026 (NVIDIA), early access first |
| Render scales | "read from a secondary summary" | NVIDIA's programming guide scaling ratios; catalog option names carry the ratios |
| Frame generation's inputs (map, motion-vector buffer) | "does not restate the inputs" for DLSS 4 | inputs listed from the frame generation guide |
| Flip metering region | "It is the reason the rendered frame ... is shown last" | the order is the interpolation order NVIDIA documents; flip metering keeps it |
| Reflex | "pairs with frame generation" | "requires" (UI guidelines) |
| TechPowerUp claim | flip metering as the reason for the RTX 50 limit; "could not be opened" | flip metering and improved tensor cores; read from an archived copy |
| Use case stat "Model cost" | "no figure published on the pages opened" | NVIDIA's RTX 3060 figures, 5.05 ms (Model K) and 11.10 ms (Model M) |
| `anatomy.py` sources | 7, four of them unopened | 11, all read (two as Internet Archive copies) |
| Tests | 95 | 98 (three added; the VRAM pin and the unopened-sources check updated) |

No pixel, frame, share, input-rate, hold-back or GPU-microsecond number
changed. Phase order, the unique longest stage (latency) and the signature
tour step `one-pixel-in-sixteen` are unchanged. `engine.py` is still pure and
`leveling.py` is untouched.

## Sentences no source supports

None of the sentences attributed to NVIDIA was fabricated. These sentences
were imprecise or unsupported as written and were corrected:

1. "NVIDIA says ... it runs once per rendered frame however many frames it
   produces" (engine, generate step; map, frame generation region). NVIDIA's
   sentence is that the model "only needs to run once per rendered frame to
   generate multiple frames", and NVIDIA Research says a smaller half of the
   network runs once per generated frame. Reworded.
2. "[Flip metering] is the reason the rendered frame that completes an
   interval is shown last" (map). No source says this; NVIDIA's guide gives
   interpolation order as the reason. Reworded.
3. "NVIDIA ... does not restate the inputs" of DLSS 4 frame generation (map),
   and "NVIDIA publishes no such number / does not publish them" for model
   run time and memory (cost step, use case stat). True of the three pages
   first read, false of NVIDIA's programming guides and research page.
   Replaced with the published figures.
4. "That is NVIDIA's documented integration contract" (render step). True,
   but it was written from general knowledge without the document; it is now
   tied to the programming guide, which was read.
5. "DLSS 4.5, the current version" (shift step, tour, catalog, map stat).
   Out of date since September 2026 as a statement about DLSS; still true of
   Super Resolution and frame generation. Reworded.

## Still unverified

- The millisecond hold-back per multiplier: NVIDIA publishes none. The twin's
  figures remain arithmetic on NVIDIA's documented order.
- Frame generation run time at 5X and 6X: not in the guide read (310.7.0).
- Dynamic Multi Frame Generation's switching rule and lowest multiplier; that
  it would pick 6X in the trace's last step is the twin's reading.
- Reflex 2 Frame Warp's shipping status: not checked.
- DLSS 5's cost and its place relative to Super Resolution in the frame: not
  read beyond NVIDIA's release page, and not modelled.
- The exact DLSS 5 availability date: NVIDIA's page is dated 1 September 2026
  and says "available starting now"; Wikipedia gives 3 September. The copy
  says "September 2026".

## Trace decision, 5 December 2026 (DCI-020): rebuilt

Row in [`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md);
the machine-readable copy is [`trace_decision.json`](trace_decision.json), and
`backend/tests/test_trace_decision.py` holds the default trace to it.

| Twin | Verdict | Source | Date | Decided by |
|---|---|---|---|---|
| `NvidiaDLSS` | Rebuild | NVIDIA, DLSS Frame Generation SDK Programming Guide 310.7.0, "Execution Time" (RTX 5090, 4k: 2x 1.72 ms, 4x 3.32 ms); NVIDIA, DLSS Super Resolution Programming Guide, "DLSS Execution Times & GPU RAM Usage" (RTX 5090, Preset M, 3840x2160: 1.05 ms) | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

Both guides were downloaded again on 5 December 2026 with `curl` from
`raw.githubusercontent.com/NVIDIA/DLSS/main/doc/` and read as text extracted
with `mutool draw -F txt`. The frame generation guide is still version
310.7.0 and its table reads, verbatim: "RTX 5090 / 4k / 1.72 / 3.32" under
"GeForce SKU / Resolution / 2x Cost (ms) / 4x Cost (ms)", introduced by
"NVIDIA has benchmarked DLSS-FG across multiple games ... representative
data for execution times". The Super Resolution guide (dated 31 March 2026)
lists "RTX 5090 ... M 0.35 ms 0.51 ms 1.05 ms" for 1920x1080, 2560x1440 and
3840x2160, measured "using a command line utility (i.e. without a 3D
renderer)" as "a rough estimate".

### What moved

| Item | Before | After |
|---|---|---|
| 4X frame generation, per rendered frame | 2,400 us (illustrative; below NVIDIA's figure) | 3,320 us (NVIDIA, RTX 5090, 4k) |
| Frame generation model | 1,200 us + 400 us per generated frame | 920 us + 800 us per generated frame: the line through NVIDIA's 1,720 (2X) and 3,320 (4X) |
| 6X frame generation | 3,200 us (illustrative) | 4,920 us (the twin's extension of NVIDIA's two points; NVIDIA publishes no 6X time) |
| Super Resolution, per frame | 1,600 us (illustrative, inside NVIDIA's range) | 1,050 us (NVIDIA, RTX 5090, Preset M, 3840x2160) |
| Rendered / generated / displayed frames, steps 3 to 7 | 60 / 180 / 240 | 59 / 177 / 236 |
| Pixels at 4X | 124,416,000 + 373,248,000 + 1,492,992,000 = 1,990,656,000 | 122,342,400 + 367,027,200 + 1,468,108,800 = 1,957,478,400 |
| Short of the panel at 4X | 0 | 33,177,600 (4 frames) |
| Input / display interval at 4X | 16.667 ms / 4.167 ms | 16.949 ms / 4.237 ms |
| Hold-back at 4X | 12.5 ms | 12.712 ms |
| GPU second at 4X | 750,000 + 96,000 + 144,000 + 10,000 us | 737,500 + 61,950 + 195,880 + 4,670 us |
| Frame-rate multiple over native at 4X | 12 | 11.8 |
| Upscale step (step 2) GPU time | 96,000 us Super Resolution, 154,000 unspent | 63,000 us, 187,000 unspent |
| Shift step: rendered / generated / displayed | 40 / 200 / 240 | 38 / 190 / 228 |
| Shift step pixels | 82,944,000 + 248,832,000 + 1,658,880,000 = 1,990,656,000 | 78,796,800 + 236,390,400 + 1,575,936,000 = 1,891,123,200 |
| Shift step: short of the panel | 0 | 99,532,800 (12 frames) |
| Shift step: input interval, hold-back | 25 ms, 20.833 ms | 26.316 ms, 21.93 ms |
| Shift step GPU second | 800,000 + 64,000 + 128,000 + 8,000 us | 760,000 + 39,900 + 186,960 + 13,140 us |
| Shift step frame-rate multiple | 19.2 | 18.24 |
| Step labels | "Flip metering spaces 240 frames evenly"; "The panel shows 1,990,656,000 pixels; 124,416,000 were rendered"; "The cost: input is read 60 times a second, not 240" | "... 236 frames evenly"; "The panel is sent 1,957,478,400 pixels; 122,342,400 were rendered"; "... 59 times a second, not 236" |

Unchanged: phase order, step count, the unique longest stage (latency), the
scene render times (12,500 and 20,000 us per 1080p frame; 16,000 and 28,000
in the failure scenario), the video memory (456 + 598 = 1,054 MB), every
share (1/1, 1/1, 1/4, 1/16, 1/24), the mode table, steps 0 and 1, the
signature tour step id `one-pixel-in-sixteen` and the tour question's
answer. `leveling.py` is untouched and `engine.py` is still pure.

### What holds and what does not

- **The signature claim holds.** One pixel in sixteen is render scale squared
  over the multiplier. It is exactly 1/16 at 59 rendered frames as it was at
  60, and NVIDIA's "15 out of every 16 pixels" is unaffected.
- **"The ledger meets the panel" does not hold any more.** With NVIDIA's
  costs a rendered frame takes 12.5 + 1.05 + 3.32 = 16.87 ms, and 60 of them
  would need 1,012.2 ms. The trace says so at the generate, pace, display and
  cost steps, and counts the four missing frames in `pixelsShortOfPanel`. The
  scene's 12.5 ms was not lowered to make 60 fit.
- **Changing Super Resolution to 1.05 ms moved the result towards fitting,
  and did not make it fit.** It was changed so that both model times are one
  card's published rows. With the old 1.6 ms and NVIDIA's 3.32 ms the second
  would hold 57 rendered frames and 228 displayed; with 1.05 ms it holds 59
  and 236. Neither fills 240.

### The failure scenario was rebuilt with it

`input-starved` was built on 60, 48, 40 and 30 rendered frames, each chosen
to make a round product with its multiplier. On NVIDIA's costs those rates do
not fit. The scenario keeps its four scene costs and takes every frame rate
from one rule, tested: the smallest multiplier whose rendered frames fit in
the second and fill the panel, rendering only the frames needed; otherwise
the highest multiplier and every frame that fits.

| Phase | Before (rendered x multiplier = shown) | After |
|---|---|---|
| `steady` | 60 x 4X = 240, input 60 Hz, share 1/16 | 48 x 5X = 240, input 48 Hz, share 1/20 (Dynamic mode on the happy path's scene) |
| `heavier` | 48 x 5X = 240, input 48 Hz, share 1/20 | 40 x 6X = 240, input 40 Hz, share 1/24 (5X reaches only 235) |
| `ceiling` | 40 x 6X = 240, input 40 Hz | 38 x 6X = 228, input 38 Hz, 99,532,800 pixels short |
| `starved` | 30 x 6X = 180, input 30 Hz, 497,664,000 pixels short | 29 x 6X = 174, input 29 Hz, 547,430,400 pixels short |

The panel now holds 240 on two steps, not three, and the scenario no longer
opens on the happy path's display step: the happy path at a fixed 4X is four
frames short, and Dynamic mode fills the panel only by dropping to 48
rendered frames.

### Still the twin's own

- Reading "4x Cost (ms)" as a cost per rendered frame. The guide does not
  define the column. NVIDIA Research's "around 1ms" per generated frame on an
  RTX 5090 is consistent with it (3 x 0.8 ms + 0.92 ms here).
- The 3X, 5X and 6X times. NVIDIA publishes 2X and 4X only.
- NVIDIA measured Super Resolution without a game and frame generation in
  games; adding the two to an illustrative render time is the twin's model.
- The card. The twin's use case names an RTX 50 Series card and its photo is
  an RTX 5090; the RTX 5080 row (2.84 / 5.25 ms) would leave fewer frames.
- What a panel does with 236 frames in 240 slots.

### Checks run

- `python3 -m pytest -q -p no:cacheprovider NvidiaDLSS`: see the report; one
  test cannot pass from inside this directory, because its fixture
  (`packages/twin-ui/test/fixtures/ledger-NvidiaDLSS.json`) is the old
  trace's numbers and belongs to another owner. Rewrite it with
  `VIZ_WRITE_FIXTURES=1`.

## 2026-12-18: the pacing model (DCI-353)

`GET /api/pacing` and `#pacing` were added. No trace number, scenario or
tour step changed, and `one-pixel-in-sixteen` keeps its id and cursor.

Re-read today, with curl and `mutool draw -F txt` for the two PDFs:

- DLSS Frame Generation programming guide 310.7.0: RTX 5090 at 4k is still
  1.72 ms (2x) and 3.32 ms (4x). New to the twin: "present this frame
  immediately to minimize latency" for the first generated frame, and "Aim
  for roughly equal temporal spacing between all presented frames". The
  pacing model shows a batch's first frame at once for that reason, which
  also matches the trace's three-interval hold-back.
- DLSS programming guide 310.6.0: RTX 5090, Preset M, 3840x2160 is still
  1.05 ms.
- Streamline DLSS-G guide: the "SL pacer", FrameView's
  `MsBetweenDisplayChange`, and "frame queue backup" when frames are
  generated faster than a V-Synced display presents them.
- NVIDIA's DLSS 4 Multi Frame Generation article: hardware Flip Metering
  "shifts the frame pacing logic to the display engine".

None of them gives a render-time spread, a predictor, a plan margin or a
latency in milliseconds. Everything `/api/pacing` serves beyond the three
per-frame times is the twin's estimate and is labelled so on the page.
`spec_pacing.md` has the model and the differences from the catalog spec.
