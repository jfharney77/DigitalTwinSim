# NvidiaGSync — source verification, 27 November 2026

Every source the twin cites was fetched again. NVIDIA's pages were read as raw
text through the `.md` rendering NVIDIA serves for each page; TFTCentral, the
NVIDIA blog and PC Perspective were downloaded as HTML and stripped to text.
Where only a summarising fetch was possible it was asked for verbatim
quotations, and nothing else from it is used.

No trace number changed. The engine's arithmetic, the phase order, the unique
longest stage (`low`) and the signature tour step (`display-waits-for-the-gpu`)
are as they were. What changed is prose, stats, catalog entries, the source
list and the README.

## Sources

| Source | Outcome | URL read | How read | Claims settled or changed |
|---|---|---|---|---|
| NVIDIA, G-SYNC Pulsar monitors available January 7 (5 Jan 2026) | confirmed | https://www.nvidia.com/en-us/geforce/news/g-sync-pulsar-gaming-monitors-available-january-7-2026.md | raw text | 7 January 2026; Acer, AOC, ASUS, MSI; "27 inch 2560x1440 IPS", 360Hz, 500 nits peak HDR; "Prices start at $599 in the United States"; "pulses at 25% of a frame time"; "works from 90 FPS to the maximum refresh rate"; "perceived effective motion clarity of over 1,000 Hz"; MediaTek scaler; Ambient Adaptive; 63 G-SYNC Compatible displays with 2026 TVs from LG and Samsung. The page gives no minimum refresh rate. |
| NVIDIA Blog, NVIDIA and MediaTek (20 Aug 2024) | confirmed | https://blogs.nvidia.com/blog/mediatek-g-sync-displays/ | raw text | "the full suite of NVIDIA G-SYNC technologies"; "eliminates the need for a separate G-SYNC module". The post expected monitors "later this year"; noted in the README. |
| NVIDIA, G-SYNC monitors product page | confirmed | https://www.nvidia.com/en-us/geforce/products/g-sync-monitors.md | raw text | The three tier descriptions as quoted in the catalog; ULTIMATE still listed with no brightness figure; Pulsar "variable frequency backlight strobing to deliver over 1000Hz effective motion clarity". |
| NVIDIA, G-SYNC Compatible Monitors and BFGD (20 Mar 2019) | confirmed, one reading replaced | https://www.nvidia.com/en-us/geforce/news/g-sync-ces-2019-announcements.md | raw text | 2.4:1 "(e.g. 60Hz-144Hz)"; "from 1Hz to the display panel's max refresh rate"; over 300 tests; first 2019 driver; GTX 10-Series; the artifacts list; "1000 nits, full matrix backlight and DCI-P3 color". **Changed:** the catalog said NVIDIA gives no reason for 2.4:1. It does: so the monitor "can operate in VRR at any game frame rate". It does not name frame repetition; that link stays the twin's reading. |
| NVIDIA, G-SYNC Compatible testing phase 1 (27 May 2019) | confirmed | https://www.nvidia.com/en-us/geforce/news/g-sync-compatible-validation.md | raw text | 503 tested, 28 passed, 273 failed on range, 202 on image quality; "from 1Hz"; "invented G-SYNC in 2013". |
| NVIDIA, G-SYNC gets even better (31 May 2015) | new source; replaces a second-hand one | https://www.nvidia.com/en-us/geforce/news/g-sync-gets-even-better.md | raw text | **Changed:** the 2015 driver option was attributed to Blur Busters, read second-hand. It is now NVIDIA's own: driver 353.06, V-SYNC off disables G-SYNC above the maximum refresh rate, "reintroduce tearing", latency improves "ever so slightly". Also "there's no minimum refresh rate". |
| NVIDIA, How to reduce lag (1 Oct 2020) | new source | https://www.nvidia.com/en-us/geforce/guides/system-latency-optimization-guide.md | raw text | **Changed:** the frame-cap advice rested on Blur Busters alone. NVIDIA's own statement is now quoted: V-SYNC on with Reflex or Ultra Low Latency Mode "will automatically cap the framerate below the refresh rate". |
| NVIDIA, G-SYNC Pulsar monitor firmware update | new source | https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/update.md | raw text | Firmware 1.1.4 (fixed 60 Hz strobing mode, no sharp double images under 90 FPS), 1.1.6, 1.1.8; the four supported monitors. Added as a stat and to the Pulsar catalog entry. |
| TFTCentral, G-SYNC Pulsar explored (16 Mar 2026) | confirmed | https://tftcentral.co.uk/articles/nvidia-g-sync-pulsar-explored-a-new-standard-for-monitor-motion-blur-reduction | raw text | 10 segments; compensation pulse; default 90, adjustable to 75; vertical-dependent overdrive; ULMB 2014, ULMB 2 2023; GeForce only; "the old module was expensive"; 2x HDMI 2.1. Also: a 48 fps Pulsar limit was considered and dropped. |
| TFTCentral, ASUS ROG Strix Pulsar XG27AQNGV review (13 Mar 2026) | new source; **corrected the twin** | https://tftcentral.co.uk/reviews/asus-rog-strix-pulsar-xg27aqngv | raw text | **Changed:** the twin said no minimum refresh was found for these monitors. One is reported: "VRR range 1 – 360Hz (after firmware update)"; on the launch firmware "75 – 360Hz, with LFC used below that"; after 1.1.4 "LFC is not used at any frame rate any more". The 48 Hz floor is now described everywhere as the twin's illustrative panel hold limit, explicitly not these monitors' range. Also: Pulsar active from 91 at the default setting; HDMI limited to 120 Hz; VRR works from AMD GPUs; $650 / £629. |
| PC Perspective, Dissecting G-Sync and FreeSync (27 Mar 2015) | new source; **partly contradicts a reading** | https://pcper.com/2015/03/dissecting-g-sync-and-freesync-how-the-technologies-differ/ | raw text | The module "is responsible for auto-refreshing the screen" below the panel minimum, with "a local frame buffer"; 29 FPS shown at 58 Hz, 14 FPS drawn four times on a 30-144 Hz monitor; doubling from about 37 FPS; repeats "centered within the incoming frames" (author's reply in the comments). **Changed:** the repeat-placement rule was labelled only as the twin's reading. The copy now says what the measurement supports (even spacing, the possibility of a frame arriving during a redraw) and what it contradicts (the module repeated more often than the smallest whole number that fits; and on module monitors the repeat was started on the monitor's side of the cable). |
| VESA, Adaptive-Sync added to DisplayPort 1.2a (12 May 2014) | confirmed in part | https://vesa.org/featured-articles/vesa-adds-adaptive-sync-to-popular-displayport-video-standard/ | verbatim quotes from a summarising fetch | "enables the display to dynamically match a GPU's rendering rate, on a frame-by-frame basis". Says nothing about vertical blanking. |
| HDMI Licensing Administrator, Variable Refresh Rate | confirmed in part | https://www.hdmi.org/spec21sub/variablerefreshrate | verbatim quotes from a summarising fetch | "By waiting until the next frame is ready to transport it". Says nothing about the signalling. |
| Blur Busters, G-SYNC 101 | still unavailable | https://blurbusters.com/gsync/gsync101-input-lag-tests-and-settings/ and https://www.blurbusters.com/gsync/gsync101-input-lag-tests-and-settings/2/ | HTTP 403 both times | Nothing is attributed to it now except that it is the usual reference for a manual cap. No figure is quoted from it. |
| AnandTech, NVIDIA and MediaTek G-SYNC scaler | still unavailable | https://www.anandtech.com/show/21528/nvidia-mediatek-gsync-scaler | 301 to forums.anandtech.com; the site has closed; the archive copy could not be fetched | Nothing is attributed to it. |
| RTINGS, ASUS XG27AQNGV review | still unavailable | https://www.rtings.com/monitor/reviews/asus/rog-strix-pulsar-xg27aqngv | page body not returned | Not cited. Would have given a measured VRR minimum. |
| Guru3D, Club386, TweakTown on firmware 1.1.10 | still unavailable | search excerpts only; the pages returned HTTP 403 | search excerpt | A 1.1.10 firmware dated 11 September 2026 is reported. NVIDIA's update page text lists 1.1.8 as the newest. The copy says both and labels the 1.1.10 report as search excerpts. Not cited by URL. |

## What changed in the twin

- **Panel floor.** "No figure was found for these monitors" became: the
  monitors report 1 to 360 Hz since firmware 1.1.4 (75 to 360 Hz at launch),
  per TFTCentral; the panel's hold limit is unpublished; 48 Hz is the twin's.
  Changed in the anatomy overview (novice, plain, standard, technical), the
  `panel` and `scaler` descriptions, two stats, catalog `floor-48`,
  `gsync-processor` and `lfc`, the `low` trace step at all five levels, the
  tour's `below-the-floor` step at all three levels, the engine docstrings and
  the README. `MIN_REFRESH_HZ` stays 48 and no number in the trace moved.
- **Repeat placement.** The copy now carries PC Perspective's measurement
  beside the twin's rule and says where they disagree (the `low` step,
  catalog `lfc` and `dedicated-module`, `module-2013` description).
- **Who starts a repeat scan.** The `module-2013` and `scaler` descriptions now
  say that on module-based monitors the module started repeat scans itself,
  and that it is unpublished whether the MediaTek scaler does. The map's
  claim that the only scan trigger is on the GPU's side is scoped to frames
  inside the range. Geometry and its tests are unchanged.
- **2015 driver option and the frame cap.** Re-sourced from Blur Busters
  (second-hand) to NVIDIA's own pages (`policy` description, catalog
  `vsync-off-above` and `frame-cap`).
- **2.4:1.** NVIDIA's stated purpose is now quoted (catalog `ratio-2-4`).
- **Pulsar.** TFTCentral's "turns off at 90, active from 91" beside NVIDIA's
  "works from 90 FPS"; the 75 lower setting; the dropped 48 fps plan; the
  firmware versions. The novice trace text no longer puts the flicker reason
  in NVIDIA's mouth; it is TFTCentral's.
- **Link.** The DisplayPort and HDMI entries now cite VESA and the HDMI body
  for what those pages say and keep the blanking mechanism labelled as
  general knowledge. HDMI on the ASUS monitor is limited to 120 Hz.
- Seven sources added to the anatomy's list; `sources.json` rewritten with
  `howRead`, `dateAccessed` and `supports` for all fifteen cited URLs.

## Sentences that no source supports

None of the twin's quotations was fabricated: every phrase in quotation marks
attributed to NVIDIA or TFTCentral was found verbatim in the raw text. These
statements were unsupported or misattributed as written and have been changed:

1. "No minimum refresh rate was found for the scaler-integrated G-SYNC
   monitors" (catalog), "no figure was found for these monitors" (panel
   description), "Not found for these monitors" (stat). A figure exists and
   contradicts the implication that 48 Hz might be near it: 1 to 360 Hz.
2. "NVIDIA states the 2.4 to 1 requirement but not that reasoning" (catalog).
   NVIDIA does give a reason.
3. "That the V-SYNC choice above the range became optional in a 2015 driver is
   reported by Blur Busters" (policy description). The page was never read;
   the fact is NVIDIA's, and is now cited to NVIDIA.
4. "NVIDIA says Pulsar works from 90 frames a second upward by default; below
   that the flashing would be visible as flicker" (pulsar step, novice). The
   flicker reason is TFTCentral's, not NVIDIA's.
5. "Either way the scaler does not decide when a frame starts; it follows the
   signal" (scaler description). True inside the range; for module-based
   monitors below the panel minimum PC Perspective measured the opposite, and
   for the MediaTek scaler nothing is published.
6. "The rule is the twin's own; real implementations are not published"
   (catalog `lfc`). NVIDIA publishes none, but a measurement exists and
   disagrees in part.

Statements still resting on general knowledge, and labelled so in the copy:
that variable refresh is signalled by stretching vertical blanking on
DisplayPort and HDMI; that a liquid-crystal panel left too long drifts and
flickers (PC Perspective says "flicker" for this; no panel vendor source);
that V-SYNC on blocks the GPU on the flip.

## Still unverified

- The hold limit of the Pulsar monitors' panel, and whether the MediaTek
  scaler re-scans the panel by itself at low frame rates.
- NVIDIA's own repeat-placement algorithm, then or now.
- TFTCentral's range figure is for one of the four monitors (ASUS); the other
  three share the panel and firmware but were not checked individually.
- Firmware 1.1.10 (search excerpts only).
- Blur Busters' cap figure and its account of V-SYNC above the range;
  AnandTech's description of the module.
- VESA and HDMI pages were read through a summarising fetch.
- Whether any Pulsar monitor beyond the first four has shipped: none was
  found in searches on 27 November 2026, which is not proof of absence.

## Addendum, 4 December 2026: the `below-the-floor` failure scenario

No new source was read. The scenario cites two sources already verified above (PC Perspective 2015; TFTCentral's ASUS review) and adds no claim beyond them: re-scanning below the minimum is documented; the 48 Hz floor, the frame times and the placement rule are the twin's and are labelled so in the scenario's `basis`, shown in the UI.

## Trace decision, 5 December 2026

Row for [`docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md); the machine-readable copy is `trace_decision.json`.

| Twin | Verdict | Source | Date | Who decided |
|---|---|---|---|---|
| `NvidiaGSync` | Relabel | NVIDIA, G-SYNC monitor list, data file dated 18 November 2026 (https://www.nvidia.com/en-us/geforce/products/g-sync-monitors/specs/) | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

DCI-020 made the verdict depend on whether any shipped monitor uses a 48 Hz floor. One new source was read today to settle that. The list page was downloaded with `curl`; it builds its table from `g-sync-monitors-specs-18112026.json`, which was downloaded and counted with a local script, with no summarising tool.

- 1,381 rows: 1,258 G-SYNC Compatible, 92 G-SYNC, 24 G-SYNC ULTIMATE, 7 G-SYNC Compatible TV.
- 1,053 of the 1,258 G-SYNC Compatible monitors list a variable refresh range that starts at 48 Hz. The commonest range is 48-240Hz (254 models); 20 are 48-360Hz (for example ASUS XG279CNS and AOC Q27G4S6, both IPS).
- The four January 2026 Pulsar monitors are listed at 1-360Hz. This is NVIDIA's own figure for what TFTCentral reported for the ASUS model after firmware 1.1.4, and it covers all four. A fifth row with panel type IPS/Pulsar, the 5K AOC AGP327KG, is listed only as 144Hz, with no minimum; it is not the monitor the twin draws, and it is the one G-SYNC model not listed from 1 Hz.
- 91 of 92 G-SYNC and 23 of 24 G-SYNC ULTIMATE monitors are listed from 1 Hz.

So a 48 Hz minimum is the usual figure for a shipped G-SYNC Compatible monitor and is not the figure for the monitors the twin draws. The trace was kept, number for number, and relabelled: the panel is the twin's own, Pulsar's 360 Hz ceiling and strobing with the G-SYNC Compatible 48 Hz minimum, a pairing no shipped monitor has. That is now said in the hero text above the map, the first trace step and the first tour beat at every reading level, in both hero counter captions, in each lab's goal statement, in catalog `floor-48`, in a new stat and in the failure scenario's `basis`.

No trace number moved. The happy-path digests in `tests/test_scenarios.py` hash the prose too, so they were re-pinned; `tests/test_trace_decision.py` asserts a numbers-only digest taken before the edit.

Still unverified: the list states the accepted range only. Nothing read says what a given G-SYNC Compatible monitor does below 48 Hz, so frame repetition there remains the twin's reading. The signature step, `display-waits-for-the-gpu`, concerns frames inside the range and holds as before.

## Addendum, 19 December 2026: the director-model strip (DCI-313)

Three sources were read today, all by `curl` as raw text (the PDF page by page), for `GET /api/lcresponse`. None is an NVIDIA source and none changes a claim about G-SYNC.

| Source | URL read | What it settled |
|---|---|---|
| Chen, Peng, Yamaguchi, Song, Wu, Crystals 2013, 3, 483 | https://www.mdpi.com/2073-4352/3/3/483 | Table 1: four negative mixtures with rotational viscosity 93.34 to 122.8 mPa s, dielectric anisotropy -3.1 to -4.36, birefringence 0.098 to 0.119 at 550 nm, and the ratio of viscosity to K33. No K11 and no separate permittivities. |
| Liu and others (TCL CSOT), SID 2025 Digest P-265 | https://sid.org/Portals/sid/Files/SID-Digest/docs/P-265.pdf | K11 13.3 to 13.6 pN, K33 14.6 to 15.3 pN, viscosity 73.5 to 78.3 mPa s for three negative mixtures; cell gaps near 3 micrometres. No temperature stated. |
| Dell, 34 Plus USB-C Monitor S3425DW | https://www.dell.com/en-us/shop/p/APD/210-BRMV/ | "Vertical Alignment (VA)", "Vertical Frequency 48 Hz to 120 Hz", response times "3ms GTG (Fast) 5ms GTG 1ms GTG (Extreme Mode)". The page does not call 48 to 120 Hz a FreeSync range. Dell's manual and datasheet returned HTTP 403. |

The cell's constants are round estimates inside those ranges, not any one mixture, and every figure the strip shows is labelled an estimate. The strip says in its first sentence that the cell is not the twin's panel or any monitor, and in its limits that the Pulsar monitors are IPS. The 48 Hz long frame is the trace decision's 48 Hz minimum; nothing in `trace_decision.json` changed and no trace number moved.

Still unverified: no measured grey-to-grey matrix for a VA monitor was found as numbers (RTINGS returned a script shell, TFTCentral and DisplayNinja publish images, TechSpot returned 403), so the model is unfitted. The permittivity across the director and the storage capacitor ratio rest on no source.
