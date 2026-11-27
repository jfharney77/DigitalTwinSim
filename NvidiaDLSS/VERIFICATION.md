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
