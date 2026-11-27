# NvidiaReflex — source verification, November 27, 2026

Every source below was fetched with `curl` and read as text on 2026-11-27.
HTML pages were stripped to text locally; the PDF was extracted with
`mutool draw -F txt`. No summarising fetch was used for any claim. Two web
searches were used only to look for a Frame Warp release after July 2026.

No trace number changed. Phase order, the unique longest stage (GPU render),
the signature tour step id (`queue-deleted`) and `leveling.py` are unchanged.

## Sources

| Source | Outcome | URL read | How read | What it settled or changed |
|---|---|---|---|---|
| NVIDIA, "Introducing NVIDIA Reflex" (Seth Schneider, September 1, 2020) | confirmed, and corrected the copy in six places | https://www.nvidia.com/en-us/geforce/news/reflex-low-latency-platform/ | raw HTML to text, whole page including "Expert Mode" | Confirmed: the six latency definitions; "eliminating the GPU render queue and reducing CPU back pressure"; Ultra Low Latency "can often reduce the render queue, it can not remove the increased back-pressure"; Reflex "will take higher priority"; Low Latency Boost (more power, slight gain); GTX 900 Series; "up to a 33% improvement in PC responsiveness" (GTX 1660 Super). New from "Expert Mode": "The Reflex SDK doesn't disable it though, it just empties it" (added to the overview, the render-queue region and the queue step); the frame-rate-limiter comparison (replaces "the twin's reasoning" in the catalog); "the CPU is allowed to run two frames ahead" (added beside the twin's one-frame queue); scanout is counted in display latency (added to the scanout region); a composition stage exists (noted as omitted); "simply adding them together won't produce a correct latency sum" (added as a caution against the twin's additive ledger). |
| NVIDIA Developer, "Optimizing System Latency for eSports with NVIDIA Reflex SDK" (Phillip Singh, September 1, 2020) | confirmed | https://developer.nvidia.com/blog/optimizing-system-latency-for-esports-with-nvidia-reflex-sdk | raw HTML to text | The marker stage list (Input, Simulation, Render Submission, Graphics Driver, Render Queue, GPU Render) and "Up to 33% reduction in system latency". The page now opens with an "AI-Generated Summary" block; nothing was taken from it. |
| NVIDIA, "Reflex 2 With New Frame Warp Technology" (January 6, 2025) | confirmed | https://www.nvidia.com/en-us/geforce/news/reflex-2-even-lower-latency-gameplay-with-frame-warp | raw HTML to text | "an average of 50%"; "over 100 games"; "effectively eliminating the render queue"; "most effective when a PC is GPU bottlenecked"; the Frame Warp mechanism; 56 / 27 / 14 ms in THE FINALS at 4K on an RTX 5070; under 3 ms in VALORANT on an RTX 5090; "up to 75%"; RTX 50 first, other RTX GPUs "in a future update". New: Frame Warp reduces "latency for any actions that shift the in-game camera", which supports the twin's reading that a click is not helped (added, still labelled as the twin's reading). |
| NVIDIA, Reflex technology page | confirmed; status re-dated | https://www.nvidia.com/en-us/geforce/technologies/reflex/ | raw HTML to text | Today's page reads "Reflex 2 introduces Frame Warp (coming soon!)" and "Reflex Frame Warp (coming soon)". The twin's status line moved from "July 2026 reporting" to "still coming soon on NVIDIA's pages, November 27, 2026". Reflex Analyzer wording confirmed. |
| NVIDIA Developer, Reflex page (new source) | confirmed | https://developer.nvidia.com/performance-rendering-tools/reflex | raw HTML to text | "Sign up to be notified when Frame Warp is available for general integration", so no general SDK release as of today. Frame Warp is for "mouse and camera movements". |
| NVIDIA, Reflex SDK Integration Guide, document v1.6 (new source; previously not opened) | confirmed the model; added four cautions | https://github.com/NVIDIA-RTX/REFLEX/blob/main/NVIDIA%20Reflex%20SDK%20Integration%20Guide.pdf | PDF (37 pages, file updated 2026-09-01), text by `mutool` | Where the sleep goes ("at the start of the main / simulation thread's per-frame loop... before any mouse or keyboard input is gathered", once per frame); the delay is moved, not removed ("effectively moving that delay to this NvAPI_D3D_Sleep call at the start of the pipeline"); the sleep is adapted dynamically; Ultra Low Latency is "Present-block based", "still works to minimize the OS command buffer queueing, but also still exerts backpressure on the application threads"; the marker list (input-sample marker deprecated; driver, OS render queue and GPU render timestamps come from the driver); "it is not safe to assume that the sum of all regions' latency marker timings will provide an accurate Game->Render latency measurement"; QA checklist "Reflex does not significantly impact FPS (more than 4%)"; GeForce 900 Series+, driver 456.38+. |
| NVIDIA, Streamline Reflex programming guide, version 2.14.16 (new source) | confirmed | https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideReflex.md (read from raw.githubusercontent.com) | raw markdown | "GeForce 900 Series and newer", driver 456.38+; the supported-configurations table (GPU bound: reduces latency, with or without frame generation; CPU bound: no latency reduction), which matches the twin's CPU-bound rows; no Frame Warp feature in the table. Streamline SDK 2.14.16 was released 2026-10-16 (GitHub releases API). |
| NVIDIA, Streamline DLSS Frame Generation programming guide (new source) | confirmed | https://github.com/NVIDIA-RTX/Streamline/blob/main/docs/ProgrammingGuideDLSS_G.md (read from raw.githubusercontent.com) | raw markdown | "It is required for sl.reflex to be integrated in the host application." The catalog's "not researched" sentence on frame generation was replaced with this and the table above. |
| Hardware Busters, "Reflex 2 is 18 months old and still hasn't shipped" (July 28, 2026) | confirmed | https://hwbusters.com/news/nvidia-reflex-2-is-18-months-old-and-still-hasnt-shipped/ | raw HTML to text; `datePublished` 2026-07-28 | "no public release, no driver toggle, and no shipping game"; the October 2025 unofficial demo, "NVIDIA neither released nor endorsed that implementation" (the README had this as second-hand; it is in this article). |
| Tom's Hardware on the unofficial Frame Warp demo | date only | https://www.tomshardware.com/pc-components/gpus/intrepid-modder-builds-frame-warp-demo-from-nvidia-reflex-2-binaries-tech-remains-mysteriously-shelved-despite-greatly-reducing-latency | raw HTML, `datePublished` 2025-10-24 and headline only | Corroborates the October 2025 date. Not cited by the twin. |
| PC Games Hardware, PurePC, ITC.ua, 3DNews, VideoCardz on the Frame Warp delay | still second-hand | search results only | search excerpt | Nothing in the twin rests on them alone. |
| GeForce driver release notes; VALORANT and THE FINALS patch notes | still unavailable (not read) | — | — | A release hidden in one of these is not ruled out, though NVIDIA's own two pages say otherwise today. |

## Status and versions as of November 27, 2026

- Reflex 2 Frame Warp: not released. NVIDIA's consumer page says "coming
  soon" and its developer page offers a notification sign-up. No report of a
  release newer than July 2026 was found.
- Reflex SDK repository (NVIDIA-RTX/REFLEX): initial commit "v1.8"
  (2025-02-06); the integration guide inside it is document v1.6 and the file
  was last updated 2026-09-01. Streamline SDK: 2.14.16 (2026-10-16).
- Reflex Low Latency GPU support: unchanged, GeForce 900 Series and newer,
  driver 456.38 or newer.

## What changed in the twin

Prose and data only; old to new:

- Frame Warp status, everywhere it appears (anatomy `generation`, stat,
  overview levels 3 to 5, Frame Warp region, catalog, the `warp` trace step at
  all five levels, the tour beat at levels 1 / 3 / 5, one use case): "not
  released as of July 2026 reporting" to "not released; still coming soon on
  NVIDIA's pages, November 27, 2026" (the July report is kept beside it).
- Catalog, frame-rate cap: "This is the twin's reasoning from its own model,
  not a figure from NVIDIA" to NVIDIA's own limiter comparison, quoted from
  the 2020 post and the SDK guide.
- Catalog, companions: "The details are that twin's, and were not researched
  for this one" to the SDK's documented requirement and configurations table.
- Stat "Supported GPUs (NVIDIA)": "GeForce GTX 900 Series and newer" to
  "GeForce GTX 900 Series and newer, driver 456.38+".
- Added sentences (no replacement): queue emptied not disabled; two-frame
  example; sleep placement and "moved" delay; dynamic sleep; Present-block
  wording for Ultra; marker ownership and the deprecated input marker;
  overlap caution; 4% frame-rate allowance; scanout under display latency and
  the omitted composition stage; camera-only wording for Frame Warp.
- Five sources added to the anatomy (SDK guide, two Streamline guides,
  developer page; technology page label re-dated).
- Tests: one new anatomy test and three added assertions (82 tests, was 81).

## Sentences no source supports

None was found that is attributed to NVIDIA and absent from NVIDIA's text.
The quoted and paraphrased NVIDIA statements all appear in the pages above.
Three places where the twin's wording goes beyond the sources, each now
labelled in the copy:

- **"The render queue is deleted"** (the twin's title, the tour title and the
  step id `queue-deleted`). NVIDIA says "eliminating" and "effectively
  eliminating", and also "The Reflex SDK doesn't disable it though, it just
  empties it." The title and id are kept; the overview, the render-queue
  region, the queue step and the README now carry NVIDIA's sentence.
- **A ledger that "sums exactly".** NVIDIA says stage times overlap and do
  not add to a correct total. The exact sum is a property of the twin's
  model, and the copy says so.
- **The driver's Ultra mode as a queue of exactly depth 0, and the frame rate
  as exactly unchanged.** NVIDIA documents "minimize" and "not more than 4%".
  Both are labelled as the model's.

One claim in the old README was wrong about its own sourcing, not about the
facts: the October 2025 unofficial demo was listed as read second-hand, and
it is in the Hardware Busters article the twin already cited.

## Still unverified

- Whether any GeForce driver release note or game patch note after July 2026
  mentions Frame Warp (not read).
- The cost of a Frame Warp pass (NVIDIA publishes none; the 1 ms stand-in and
  the 6 ms aim age remain the twin's).
- What changed in the integration guide's September 2026 file update (its
  document history still ends at v1.6, June 2023).
- How much latency DLSS Frame Generation adds with Reflex on (left to
  `NvidiaDLSS/`).
