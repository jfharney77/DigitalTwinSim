# NvidiaReflex — source verification, November 27, 2026

Every source below was fetched with `curl` and read as text on 2026-11-27.
HTML pages were stripped to text locally; the PDF was extracted with
`mutool draw -F txt`. No summarising fetch was used for any claim. Two web
searches were used only to look for a Frame Warp release after July 2026.

No trace number changed in this pass. Phase order, the unique longest stage
(GPU render), the signature tour step id (`queue-deleted`) and `leveling.py`
are unchanged.

**Superseded in part on December 5, 2026.** The default trace was rebuilt
under DCI-020 so that latency is an interval on one clock and not a sum of
stage times; the headline moved from 25 ms to 23.5 ms. See "Trace decision,
5 December 2026" at the end of this file. Statements below that the twin's
ledger "sums exactly" or "has no overlap" describe the twin as it was on
November 27.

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

## Trace decision, 5 December 2026 (DCI-020)

The table of all eight decisions is in
[`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md); this
twin's row is also in `trace_decision.json`, which
`backend/tests/test_trace_decision.py` reads.

| Twin | Verdict | Source | Date | Decided by |
|---|---|---|---|---|
| NvidiaReflex | Rebuild | NVIDIA, "Introducing NVIDIA Reflex" (September 1, 2020), "Diving Into PC Latency and Overlap"; NVIDIA Reflex SDK Integration Guide, document v1.6 | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

**What was wrong.** The trace added its stage times and reported the sum as
click-to-photon latency ("a ledger that sums exactly"). NVIDIA says the
stages overlap and that adding them is not a correct total. The November pass
labelled this in the copy and left the trace alone.

**Both sources were fetched again today** with `curl` (the launch post as raw
HTML stripped to text; the SDK guide as the 37-page PDF, text by `mutool`).
What they say about overlap, verbatim:

- Launch post: "Note that while there is overlap between these stages, they
  do need to start and finish in left-to-right order."
- Launch post, CPU stage: "The CPU section finishes when the driver is done
  submitting work to the GPU. In reality, there is overlap with the render
  queue, but we will get into that later."
- Launch post: "As you can see, the majority of the overlap happens in the
  core of PC Latency between simulation and the GPU render being complete."
  "Frames are rendered in small pieces of work called drawcalls. These calls
  are eventually grouped together into packets of work. Those packets of work
  are then sent by the graphics driver to the GPU to be rendered. This allows
  each of the stages to start working before the prior stage has finished".
  "Often game latency and render latency overlap, which means simply adding
  them together won't produce a correct latency sum."
- SDK guide: "It is also likely that the work executing for some pipeline
  regions will be overlapped with work for other regions, so it is not safe
  to assume that the sum of all regions' latency marker timings will provide
  an accurate Game->Render latency measurement."
- SDK guide, Simulation End marker: "This may overlap in time with the render
  submission region ... or may be done over a frame in advance (especially if
  Low Latency mode is off)".

Neither source gives an amount of overlap, in milliseconds or as a share.

**What was built.** Every stage has a start and an end on one clock.
Submission starts 0.5 ms before simulation ends; the driver starts 0.5 ms
before submission ends; a GPU that is free starts on the frame's first
packets 0.5 ms before the driver finishes. Latency is the last end less the
first start. The stage durations did not change, so their sum (25 ms) is
still computed and is shown beside the latency as the figure not to use. The
three 0.5 ms amounts are the twin's, labelled illustrative wherever they
appear. No other constant was changed.

**Numbers that moved** (default trace, GPU-bound):

| Item | Before | After |
|---|---|---|
| Click to photons, Reflex on | 25 ms (sum of stage times) | 23.5 ms (interval); stage sum 25 ms shown beside it |
| Click to photons, Reflex off | 40 ms | 40 ms; stage sum 41 ms |
| Saved by Reflex | 15 ms | 16.5 ms |
| Driver Ultra Low Latency only | 30 ms, 5 ms back pressure | 30 ms, 6 ms back pressure |
| CPU side per frame | 5 ms | 4 ms on the clock (stage times still 2 + 2 + 1) |
| Reflex sleep before the sample | 5 ms | 6 ms |
| Back pressure with Reflex off | 5 ms | 6 ms |
| Wait at the hand-off with Reflex off | 15 ms (5 + 10) | 16 ms (6 + 10) |
| Time in the render queue, on / off | 0 / 10 ms | unchanged |
| Frame rate | 100 fps both | unchanged |
| Click age after submit, driver, queue, render, scanout, photons (on) | 10.5, 11.5, 11.5, 21.5, 23.5, 25 | 10, 10.5, 10.5, 20, 22, 23.5 |
| Same, Reflex off | 10.5, 11.5, 26.5, 36.5, 38.5, 40 | 10, 10.5, 26.5, 36.5, 38.5, 40 |
| Step label, step 9 | "Photons — the ledger closes at 25 ms" | "Photons: 23.5 ms after the click" |
| Tour beat titles | "Five milliseconds of CPU work"; "The ledger closes at 25 ms" | "Three CPU stages in four milliseconds"; "23.5 ms on the clock, 25 if you add". Step ids unchanged |

Failure scenario `cpu-bound`: CPU 8 ms became a 7 ms span (stage times still
4 + 3 + 1); frame period 8 to 7 ms; 125 fps to about 143 (1000/7); sample
wait 4 to 3.5 ms; click ages 5.5, 9.5, 12.5, 13.5, 13.5, 17.5, 19.5, 21
became 5, 9, 11.5, 12, 12, 15.5, 17.5, 19; end to end 21 to 19 ms in both
runs (stage sum 20.5); GPU idle between frames 4 to 3 ms. The saving is
still 0 ms.

**Does the signature claim hold?** Yes. `queue-deleted`: 0 ms in the render
queue with Reflex on at every step; the same frame loop with Reflex off
blocks the frame 6 ms and queues it 10 ms; the sleep (6 ms) equals the
back pressure it replaces; the frame rate is 100 per second in both runs;
the saving is 0 ms when CPU-bound. The former invariant "the ledger sums
exactly" is withdrawn and replaced by "latency is an interval on one clock,
at most the sum of the stage times, and strictly less where stages overlap".

**Still the twin's, or not modelled.** The overlap amounts. That the three
CPU stages overlap pairwise by the same amount on both machines. The overlap
NVIDIA mentions between the CPU section and the render queue when a queue
exists (with Reflex off the model starts the wait when the driver finishes).
Simulation of the next frame running alongside rendering of the current one.
Composition. The saving's extra 0.5 ms (16.5 against a 16 ms wait) follows
from the modelled head start and is not an NVIDIA figure.

**Checks run** are in the helper's report to `settle` (pytest for this twin,
`npm run build`, and `scripts/smoke.sh NvidiaReflex` in light, dark, mobile
and keyboard modes).

## Frame-time jitter and the clock strip (DCI-180, DCI-211; December 11, 2026)

**No NVIDIA source read for this twin describes a safety margin.** The
`jitter` scenario is the twin's model of a trade, not a statement of how the
driver sizes its sleep. Its inputs are estimates: CPU jitter 1.0 ms and GPU
jitter 1.5 ms (standard deviation, independent, normal) and a latency weight
of 0.10. No new URL was read.

The margin study runs the trace's own frame loop (`engine.frame_loop`) for
40,000 frames, seed 7. With no jitter it returns the trace's 13.5 ms from
input sample to render end. The closed form is the normal loss function,
E = sigma phi(m/sigma) - m Q(m/sigma), in ms per frame. As a share of GPU
time it is E / (G + E), which agrees with the simulation to within 0.05
points at every margin. Dividing by G alone, as the spec's table did, reads
0.5 points high at no margin; the cause is the denominator, not the floor on
sampled times.

The clock strip draws the spans each mode row now carries (`spansMs`). The
trace and every figure in it are unchanged.

## Display ceiling scenario (TI-030), read 2026-12-12

NVIDIA, "How To Reduce Lag: A Guide To Better System Latency" (Seth Schneider,
October 1, 2020),
https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide/,
fetched with curl and read as text:

> For G-SYNC gamers who don't want to tear, keeping VSYNC ON while using
> NVIDIA Reflex or NVIDIA Ultra Low Latency Mode, will automatically cap the
> framerate below the refresh rate, preventing VSYNC backpressure, eliminating
> tearing, and keeping latency low if you become GPU bound below the refresh
> rate of your display. Do note, however, that this method will result in
> slightly higher latency than just letting your FPS run uncapped with NVIDIA
> Reflex enabled.

The guide gives no cap value. 224 at 240 Hz and the formula behind it are
community figures, seen only in secondary search results, and are labelled an
estimate on the page.
