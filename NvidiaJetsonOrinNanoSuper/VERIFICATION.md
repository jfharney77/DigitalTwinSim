# Source verification — NVIDIA Jetson Orin Nano Super Developer Kit

Pass date: 2026-11-27. Every source below was fetched with `curl` and read as
raw page text (HTML stripped locally) or as PDF text extracted with `mutool`,
unless the row says otherwise. No summarising fetch was used for any claim the
twin makes. Web search was used only to find URLs; anything known only from a
search excerpt is marked.

## Sources

| # | Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|---|
| 1 | NVIDIA Jetson Linux Developer Guide r36.4.3, platform power and performance (Orin Nano / NX / AGX) | confirmed | https://docs.nvidia.com/jetson/archives/r36.4.3/DeveloperGuide/SD/PlatformPowerAndPerformance/JetsonOrinNanoSeriesJetsonOrinNxSeriesAndJetsonAgxOrinSeries.html | raw text, whole page (105,143 characters of text; the earlier build stopped at 100,000) | All five mode rows for the Orin Nano 8GB, digit for digit. Default 25W (ID 1). "The mode persists across power cycles and SC7." Reboot rule: "If the nvpmodel power mode change requires to set the different tpc_pg_mask value then the system reboot is required." Custom modes "subject to the MAXN limit". SW throttling 99.0 °C, HW throttling 103.0 °C (also SW shutdown 104.5, HW shutdown 105.0). Fan: quiet is the default on Orin NX / Nano; steps 0 / 4000 / 6000 rpm. New to the twin: the module TDP table (15 W average / 20 W instantaneous originally; "25W (Super)" average and instantaneous with the super flash configurations, enforced by hardware clock throttling), and MAXN / MAXN_SUPER described as experimental. |
| 2 | The same page in r36.5.2 (JetPack 6.2.3) and r39.2.2 (current, November 2026) | confirmed | https://docs.nvidia.com/jetson/archives/r36.5.2/… and https://docs.nvidia.com/jetson/archives/r39.2.2/… (same path as row 1) | raw text; the Orin Nano 8GB table diffed against r36.4.3 | The twin was built a version behind. The rows it uses are identical in both later guides (the only table change is an added "Orin NanoE 8GB" module). Persistence, reboot rule, fan default, trip points and the 25 W (Super) limit read the same. No number changed. |
| 3 | NVIDIA `nvidia-l4t-nvpmodel` 36.4.3 package (apt repository) | confirmed, and it replaced a reading | https://repo.download.nvidia.com/jetson/t234/pool/main/n/nvidia-l4t-nvpmodel/nvidia-l4t-nvpmodel_36.4.3-20250107174145_arm64.deb (sha256 7e6b9fd7…89b1c93) | package unpacked, `etc/nvpmodel/nvpmodel_p3767_0003_super.conf` and `nvpmodel_p3767_0003.conf` read as text | The file `nvpmodel` actually reads. Caps match the guide (15W: 1497600 kHz / 612000000 Hz / 2133000000 Hz; 25W: 1344000 / 918000000 / 3199000000; MAXN_SUPER: -1 / -1 / -1, uncapped). `TPC_PG_MASK 240` in all three Super rows, so NVIDIA's reboot rule does not fire between them. `PM_CONFIG DEFAULT=1`. A row holds core switches, masks and caps; the watt figure appears only as the row's `NAME`. |
| 4 | NVIDIA Technical Blog, JetPack 6.2 Super Mode post (January 16, 2025) | confirmed | https://developer.nvidia.com/blog/nvidia-jetpack-6-2-brings-super-mode-to-nvidia-jetson-orin-nano-and-jetson-orin-nx-modules | raw text | Date; mode lists; "uncapped" MAXN SUPER and its throttling; Table 2 (40→67 TOPS sparse, 625→1,020 MHz, 1.5→1.7 GHz, 68→102 GB/s; 4GB 34 TOPS; NX 16GB 157 TOPS); Llama 3.2 3B 27.70→43.10, Llama 3.1 8B 14.00→19.10, Gemma 2 9B 7.20→9.20; ViT gains 1.43–1.69 and CLIP ViT-B/16 95→161; thermal-design caution; `sudo nvpmodel -m 2`; JetPack 5.1.5. The post is about production modules, and says the new modes exist only with the new flashing configuration. |
| 5 | NVIDIA Blog, announcement (December 17, 2024) | confirmed (was not opened) | https://blogs.nvidia.com/blog/jetson-generative-ai-supercomputer/ | raw text | December 17, 2024; "$249, down from $499"; up to 1.7x, 67 INT8 TOPS, 102 GB/s; "Existing Jetson Orin Nano Developer Kit owners can upgrade the JetPack SDK to unlock boosted performance today." The $499 is now attributed to NVIDIA, not CNX Software. |
| 6 | NVIDIA JetPack 6.1 page | corrected the twin | https://developer.nvidia.com/embedded/jetpack-sdk-61 | raw text | "JetPack 6.1 now supports the Jetson Orin Nano Super Developer Kit, featuring the new boosted [MAXN mode] … Simply select JetPack 6.1 (rev. 1)". The kit's Super release was JetPack 6.1 revision 1 in December 2024, not JetPack 6.2. |
| 7 | NVIDIA Jetson Linux archive; JetPack 6.2.3 page; JetPack page | confirmed (new) | https://developer.nvidia.com/embedded/jetson-linux-archive, https://developer.nvidia.com/embedded/jetpack-sdk-623, https://developer.nvidia.com/embedded/jetpack | raw text | Release dates: 36.4.3 January 2025, 36.5.2 August 2026 (JetPack 6.2.3, "the latest production release of JetPack 6"), 39.2 June 2026, 39.2.2 November 2026, with Orin Nano supported on 39.x. |
| 8 | NVIDIA Carrier Board Specification SP-11324-001 v1.3 (December 2024) | confirmed (was not opened) | https://developer.nvidia.com/downloads/assets/embedded/secure/jetson/orin_nano/docs/jetson_orin_nano_devkit_carrier_board_specification_sp.pdf | PDF text (`mutool`) | "DC Jack: 9-20 V (19V supply provided)"; barrel 5.5 mm, 2.5 mm pin, centre positive; the carrier gives the module 5 V; M.2, CSI and header details; kit 103.00 × 90.50 × 34.77 mm; "Orin NX 40W (MAXN_SUPER) is NOT supported on the developer kit carrier board." It gives no wattage for the supply. An archived third-party copy of v1.1 (Internet Archive, uelectronics.com) was also extracted and agrees on the range. |
| 9 | NVIDIA Jetson Orin Nano Super Developer Kit datasheet (December 2024) | confirmed (new) | https://dam-cdn.nvd.orangelogic.com/AssetLink/2ug686w80406gxf6q8uv7r3l7265m2n8.pdf (linked from the product page) | PDF text | Dimensions (now attributed to NVIDIA); CPU caches; 8GB 128-bit LPDDR5 102 GB/s; "7W–25W"; box contents ("DC power supply", no rating); still prints "$249". |
| 10 | NVIDIA product page | confirmed | https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/ | raw text | Still listed on 2026-11-27, sold through partners. 67 TOPS up from 40, 102 GB/s up from 68, 1.7 GHz up from 1.5; "Power 7W–25W"; existing kits upgrade by software. No price on the page. |
| 11 | NVIDIA Developer Kit user guide: hardware layout, quick start, how-to, JetPack 6.x update path | confirmed | https://docs.nvidia.com/jetson/orin-nano-devkit/user-guide/latest/hardware_layout.html (and `quick_start.html`, `howto.html`, `update_firmware.html`) | raw text | Every port, slot and connector claim. "Connect the included 19 V power supply." "The default power mode is typically 25W." The current setup flow is the JetPack 7.2.1 ISO. |
| 12 | CNX Software launch report (December 18, 2024) | confirmed | https://www.cnx-software.com/2024/12/18/249-nvidia-jetson-orin-nano-super-developer-kit-targets-generative-ai-applications-at-the-edge/ | raw text | $249; JetPack 6.1 (rev. 1) at launch. Its GPU clock figures (1,050 MHz against 635 MHz) differ from NVIDIA's and were never used. |
| 13 | CNX Software price report (July 22, 2026); Notebookcheck report of the same | corrected the twin (new) | https://www.cnx-software.com/2026/07/22/nvidia-increases-the-price-of-jetson-modules-and-devkits-by-up-to-101/ and https://www.notebookcheck.net/Nvidia-quietly-increases-Jetson-prices-by-up-to-101.1348323.0.html | raw text | "Jetson Orin Nano Super Developer Kit, $249, $399, 60%"; prices already updated on NVIDIA's store. Notebookcheck: no explanation from NVIDIA; observers suspect memory costs. |
| 14 | NVIDIA forum threads | second-hand, labelled | https://forums.developer.nvidia.com/raw/298625, /raw/251158, /raw/361638, /raw/377003 | raw text of the threads | An NVIDIA moderator confirms 9–20 V. A user reports the supply as "19 volts at like 2.3 amps". A moderator said the kit was $249 in February 2026. JetPack 7.2 installed from the ISO lacked the Super rows (GPU held at 624.75 MHz); a moderator called it an ISO bug to be fixed in 7.2.1 and said SDK Manager flashing gives Super mode. |
| 15 | NVIDIA Thermal Design Guide (updated for Super mode) | still unavailable | Jetson Download Center copy needs a sign-in (guessed URLs returned 404); https://www.mouser.lt/pdfDocs/Jetson_Orin_NX_Series_Orin_Nano_Series_Thermal_Design_Guide_TDG-11127-001_v11.pdf returned a bot-check page | not read | Nothing. The twin quotes nothing from it; its thermal figures stay illustrative. |
| 16 | The supply's wattage (45 W) | still unavailable from NVIDIA | search excerpt only (forum owners report a label of 19 V, 2.37 A) | search excerpt | Stays labelled second-hand. NVIDIA's documents give 19 V and no wattage. |
| 17 | NVIDIA's own store listing for the current price | still unavailable | https://marketplace.nvidia.com/en-us/enterprise/robotics-edge/jetson-orin-nano-super-developer-kit did not load | not read | The $399 rests on row 13. |

## What changed in the twin

No trace number changed: every cap, budget, rate, watt, temperature and
counter in `simulate()` is as it was. The phase order, the longest stage
(`steady`) and the signature tour step (`same-silicon-new-budget`) are
unchanged. What changed is prose, data labels, stats, sources and three test
assertions.

| Claim | Before | After |
|---|---|---|
| Which release made the kit Super | "The Super update (JetPack 6.2, January 16, 2025)"; "Before JetPack 6.2 the table … held a 15 W and a 7 W row" | JetPack 6.1 (revision 1) on the kit, December 17, 2024, top mode named MAXN; JetPack 6.2 for production modules, and the release the table is read from |
| Price | $249 | $249 at launch; $399 since July 2026 (CNX Software) |
| Current software | JetPack 6.2 / r36.4.3 only | adds JetPack 6.2.3 (36.5.2) and Jetson Linux 39.2.2 (JetPack 7.2 line); table unchanged; new catalog option `jetpack-7-2` |
| Why the 15 W ↔ 25 W switch needs no reboot | "both rows list four" power-gated cores; "this twin's reading" | NVIDIA's rule applied to `TPC_PG_MASK 240` in both rows of NVIDIA's shipped file; "not timed on a kit" |
| What a row is | "a watt budget … and maximum clocks" that nvpmodel applies | nvpmodel writes cores and caps; the budget is the row's name and the figure NVIDIA qualified the caps to keep; a 25 W hardware limit sits behind them in the Super configuration |
| MAXN SUPER | uncapped, may throttle | adds: caps are -1 in the file; NVIDIA calls the mode experimental and advises against prolonged heavy workloads |
| DC input | "accepted voltage range was not verified"; supply "19 V and 45 W" from retailers | 9 to 20 V and a 19 V supply (NVIDIA carrier specification); only the 45 W is second-hand |
| Dimensions | attributed to CNX Software | attributed to NVIDIA's datasheet |
| 34 and 157 TOPS (4GB, NX 16GB) | "as reported by CNX Software" | NVIDIA (JetPack 6.2 post, Table 2) |
| Predecessor's $499 | CNX Software | NVIDIA's announcement |
| 25 W rate in the intro (technical, expert) | 39.3 tok/s | 39.2 tok/s (what the engine returns) |
| Heatsink | "An aluminium heatsink" | "A heatsink" (no source gives the material) |
| GPU region | TOPS claim "follows this clock" | "comes with this higher clock" |
| Tests | `"not opened" in dc-jack`; `"twin's reading" in switch` | assert the 9 to 20 V range, the second-hand label, the mask 240, the $399 stat and its source, and "NVIDIA's file" / "not timed it on a kit" in the switch step |

## Sentences no source supports

None of these was a quotation invented by a fetch tool; each was the builder's
own wording that went past the source. All but the last three were corrected.

1. "The Super update (JetPack 6.2, January 16, 2025) installed a table…" and
   "Before JetPack 6.2 the table for this module held a 15 W and a 7 W row."
   Contradicted by NVIDIA's JetPack 6.1 page: revision 1 already carried the
   boosted mode for the developer kit. Corrected.
2. "both list four [power-gated GPU cores]". The guide's "GPU TPC 4" is the
   number of TPCs on, not gated; the deciding value is the mask (240).
   Corrected.
3. "NVIDIA documents that a reboot is needed **only** when…". The guide
   states one case that requires a reboot; it does not say it is the only
   one. Reworded.
4. "An aluminium heatsink". No source read gives the material. Removed.
5. "NVIDIA's 40 to 67 TOPS claim (INT8, sparse) follows this clock." NVIDIA
   says Super mode unlocks higher clocks; it does not state the
   proportionality (40 × 1020 / 625 is 65, not 67). Reworded.
6. README: the JetPack 6.2 post's "Table 2 parsed with garbled GPU cells".
   In raw text the table is clean; the garbling came from the earlier tool.
   Corrected.
7. "the bundled supply as 19 V / 45 W (retail listing and JetsonHacks)". No
   JetsonHacks page was found or read in this pass; the 19 V is NVIDIA's and
   the 45 W rests on forum reports seen in a search excerpt. Relabelled.
8. Still in the copy, unsourced: "Production modules use other storage" (the
   microSD region) and "the developer-kit module is not sold for production
   use" (catalog). Widely stated, but no document read in this pass says
   either. Left as they were.
9. Still in the copy, second-hand: "buyers on NVIDIA's forum reported waits
   into April 2025". The thread was not re-read; the label now says
   second-hand.
10. Still in the copy, the twin's reading: that NVIDIA's "Super Mode"
    benchmark column was measured in MAXN SUPER. NVIDIA's post starts Super
    Mode with `nvpmodel -m 2` and its user guide says to choose MAXN SUPER
    for maximum performance, but neither names the benchmark's mode.

## Not verified

- The updated Thermal Design Guide (row 15).
- The supply's wattage from an NVIDIA document (row 16).
- The $399 from NVIDIA's own store (row 17).
- The live mode switch on hardware: it follows from NVIDIA's rule and file,
  and was not observed. That the model stays resident across the switch
  follows from there being no reboot; no source states it.
- The mode file in the 39.2.2 package was not unpacked; the 39.2.2 guide's
  table is identical and a forum post describes the same file name there.
- Outside this directory and not edited: `scenarios/prices.json` carries an
  illustrative 250 for this kit, written when the list price was $249.

## Added 2026-12-12: a token rate at 25 W (TI-041)

Searched by web search and NVIDIA's forum search (the two forum queries
returned no posts). Pages read as raw text with `curl`:

- https://developer.nvidia.com/blog/nvidia-jetson-orin-nano-developer-kit-gets-a-super-boost/ : Llama 3.2 3B 27.7 and
  43.07 tokens/s. No 25 W figure and no mode named for the benchmark beyond
  `nvpmodel -m 2` for MAXN.
- https://yuvrajsingh.io/posts/jetson-nano-super-benchmark-non-reasoning/ : third party, smaller models,
  no Llama 3.2 3B. Llama 3.2 1B (llama.cpp) 47.1 at 25 W and 51.9 at MAXN
  SUPER; Gemma 3 1B 40.8 and 44.3. Lists the 25 W GPU clock as about 820 MHz.

No trace number changed.

## Re-read on 2026-12-19 for DCI-343 and DCI-345

Fetched with `curl` and read as raw page text or JSON.

| Source | URL | What it settled |
|---|---|---|
| NVIDIA JetPack 6.2 post (row 4 above) | same URL | How the LLM rates were measured: "measured with INT4 quantization using MLC API", and "Model performance will be influenced by throttling behavior". It gives no prompt, output length, runtime version, or the power mode of the "original" column. Table 4 for the Orin Nano 8GB, original to Super: Llama 3.1 8B 14.00 to 19.10, Llama 3.2 3B 27.70 to 43.10, Qwen 2.5 7B 14.20 to 21.80, Gemma 2 2B 21.5 to 35.0, Gemma 2 9B 7.20 to 9.20, Phi-3.5 3.8B 24.70 to 38.10, SmolLM2 1.7B 41.00 to 64.50. |
| Llama 3.2 3B config | https://huggingface.co/unsloth/Llama-3.2-3B-Instruct/resolve/main/config.json (a mirror; Meta's repository returned 401) | 28 layers, 8 key-value heads, head dimension 128, hidden size 3,072, 24 attention heads, vocabulary 128,256, tied embeddings. The catalog item's remembered figures were right. |
| MLC's 4-bit weights | https://huggingface.co/mlc-ai/Llama-3.2-3B-Instruct-q4f16_1-MLC/tree/main (file sizes through the listing API) | 58 weight files, 1,807,423,488 bytes; quantization `q4f16_1`. The catalog item assumed 1.6 GB. Whether NVIDIA's benchmark used these files is not stated anywhere read. |
| Jetson Linux Developer Guide r36.4.3 (row 1 above) | same URL | Thermal Specifications table for the Orin NX / Nano series: software throttling 99.0 C, hardware throttling 103.0 C, software shutdown 104.5 C, hardware shutdown 105.0 C. So 99 C is the throttle point and not a shutdown limit. Software throttling is clock throttling through cooling devices at a passive trip point under the `step_wise` governor, not a watt cap. The device-tree example's sentence gives the GPU trip as 99.5 C; the table says 99.0 C. |
