# Source verification — NvidiaGeForceRTX5090

Pass run on 2026-11-25 against the sources the build could not open or read
only second-hand. Outcomes: `confirmed` (the source was read and the twin's
claim stands), `corrected` (the source was read and the twin was changed),
`still unavailable` (the source could not be read; the label stays).

| Source | Outcome | Date | URL actually read | Claims settled or changed |
|---|---|---|---|---|
| PCI-SIG CEM 5.1 sense-pin table (was second-hand via HWBusters) | confirmed, from a better secondary; the PCI-SIG document itself is still unavailable (paywalled) | 2026-11-25 | https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf (Intel ATX 3.1 design guide rev. 2.1a, Table 3-6) | All five rows stand: ground/ground 375/600 W, open/ground 225/450, ground/open 150/300, shorted 100/150, open/open 0/0. Slot 75 W and connector 600 W stand. Note 1 of the table (a card must monitor the sense pins to draw any connector power) supports the twin's read-before-draw order, which stays labelled the twin's reading. |
| Per-pin current rating (was "9.5 A as reported", Hackaday) | corrected | 2026-11-25 | Same Intel guide, section 5.2.2.4.3; heise (below) says 9.2 A too | 9.5 A → 9.2 A. Margin at full power 1.21 → 1.18; at 600 W 1.14 → 1.10; six pins 684 W → 662 W; mid-ramp margin 2.15 → 2.08. |
| 8-pin connector margin (was "about 2 or better", unsourced) | corrected | 2026-11-25 | Same Intel guide, section 5.2.2.4.2 (7.0 A per contact) | "about 2 or better" → "about 1.7 on the same guide's 7 A pins" (150 W over three 12 V pins is 4.17 A). |
| Who sets the sense code (was "strapped in the cable", unsourced) | corrected | 2026-11-25 | Same Intel guide, section 3.3.1 | The code is configured by the supply; detachable cables must be strapped inside the supply, fixed cables and adapters may be strapped in the plug. Prose changed at every level that said the cable was wired in the factory. |
| Pin lengths (HWBusters, second-hand) | still unavailable as a primary | 2026-11-25 | Intel guide section 5.2.2.4.3 and Seasonic's ATX 3.0/3.1 comparison (https://knowledge.seasonic.com/article/79-comparison-atx-3-0-vs-atx-3-1-standards) give the direction, no lengths | 4.45 mm and 2.75 mm stay HWBusters' figures, labelled so. |
| ComputerBase 3× 8-pin test (was via search summaries of TechPowerUp and Guru3D) | confirmed | 2026-11-25 | https://www.computerbase.de/news/grafikkarten/rtx-5090-an-zu-wenig-kabeln-nur-3x8-pin-pcie-geht-aber-bei-450-watt-tdp-ist-dann-schluss.91265/ ; also https://www.tweaktown.com/news/102988/nvidia-rtx-5090-gpu-works-fine-with-just-3-8-pin-connectors-runs-at-450w-and-only-5-slower/index.html and https://www.igorslab.de/271228/ | 450 W cap stands. Now named: Asus ROG Astral and Zotac Solid. "A few percent" → "5 percent on average at UHD". Two leads: black screen. No Founders Edition was tested, so that caveat stays. "Read second-hand" labels removed. |
| TechPowerUp news post 332019 and forum copy | still unavailable (403) | 2026-11-25 | none | Superseded by ComputerBase's article. |
| Guru3D "How 3x 8-pin cables affect RTX 5090" | still unavailable (403) | 2026-11-25 | none | Superseded by ComputerBase's article. No longer named in the use case. |
| TechPowerUp Founders Edition review | still unavailable (403) | 2026-11-25 | none | No claim in the twin rests on it. The illustrative 30 W idle is unverified; Gamers Nexus measured 46 W at the desktop (https://gamersnexus.net/gpus/nvidia-geforce-rtx-5090-founders-edition-review-benchmarks-gaming-thermals-power). |
| Igor's Lab excursion figures (was via TechPowerUp and SlashGear summaries) | confirmed | 2026-11-25 | https://www.igorslab.de/nvidia-geforce-rtx-5090-founders-edition-im-test-das-600-watt-kraftpaket-im-gaming-und-labortest/14/ (text: "bis zu 900 Watt" at 10 µs resolution); https://www.slashgear.com/1902896/rtx-5090-how-much-power-can-pull-nvidia-geforce-gpu (738 W up to 10 ms, 901.1 W under 1 ms) | "About 900 W for under a millisecond" stands. The exact bins are in a chart image and remain second-hand; the English page and TechPowerUp's post 331542 returned 403. |
| Tom's Hardware, Founders Edition board (was a search summary) | confirmed | 2026-11-25 | https://www.tomshardware.com/pc-components/gpus/nvidia-shows-off-geforce-rtx-5090-fe-pcb-30-phases-of-stable-575w-power | 30-phase power delivery and the three-piece PCB stand; added "up from 23 on the RTX 4090". |
| Tom's Hardware, back of the board (34 phases per a search summary) | still unavailable (navigation only) | 2026-11-25 | none | The twin keeps 30 phases, from the article that opened. |
| Tom's Hardware, cable at 150 °C | still unavailable (navigation only; the inkl mirror returned 403) | 2026-11-25 | Substitutes read: https://hackaday.com/2025/02/24/the-importance-of-current-balancing-with-multi-wire-power-inputs and https://www.pcgamesn.com/nvidia/cable-temperature | der8auer's figures stand as attributed to Hackaday (over 22 A in two wires, about 2 A in the rest, 150 °C at the supply end). PCGamesN gives over 20 A on one wire and 153 °C / 90 °C after about four minutes. |
| Tom's Hardware, Founders Edition review | still unavailable (navigation only) | 2026-11-25 | none | No claim rests on it. |
| Founders Edition shunt layout (was "not verified") | corrected | 2026-11-25 | https://heise.de/-10279963 (reporting Actually Hardcore Overclocking's board analysis) | "Shunt count not verified" → a single shunt resistor after the six pins join. `pinsMonitoredIndividually` stays 0. The Astral's six shunts confirmed. |
| KitGuru slot measurement (was a search summary) | confirmed | 2026-11-25 | https://www.kitguru.net/components/graphic-cards/dominic-moass/palit-rtx-5090-gamerock-review/all/1/ | 13 W through the slot on a Palit card stands. Added from the same page: its cable carried about 607 W, over the 600 W figure, and the six wires ran 7.5 to 8.6 A. The unsourced "whole-card measurements imply about 11 W" was removed. |
| LanOC review (was a search summary) | confirmed | 2026-11-25 | https://lanoc.org/review/video-cards/nvidia-rtx-5090-founders-edition?start=8 | 613 W average, 648 W peak, slot included. |
| Current price and availability | still unavailable | 2026-11-25 | https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/ (placeholder "$XXX.00"); NVIDIA's marketplace page timed out; Guru3D's 2026 pricing story returned 403 | Nothing in the twin's copy quotes a price. Launch price $2,000 is in Gamers Nexus's review. Search summaries (not opened) say $1,999 is unchanged and Founders Edition stock is sporadic. |
| Internet Archive copies of the 403 pages | still unavailable | 2026-11-25 | none (web.archive.org cannot be fetched from this environment) | — |
| Connector requirements for the contact model (DCI-168) | confirmed | 2026-12-11 | https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf (text extracted; pages 59, 61 and 65) | 9.2 A with at most 30 K rise, all twelve contacts energized; tin-plated copper alloy; 16 AWG on all twelve pins; rise by EIA 364-70; contact resistance under 6 mOhm new and after 30 insertions, no pin more than 50% from its group's average; temperature life at 65 °C after 50 insertions. |
| 16 AWG resistance (DCI-168) | confirmed | 2026-12-11 | https://www.powerstream.com/Wire_Size.htm | 13.17248 ohm per km; 22 A chassis-wiring rating. |
| Terminal maker's datasheet (DCI-168) | still unavailable | 2026-12-11 | Amphenol's specification returned 403; Molex's and Mouser's pages did not answer | No plating or contact figure is taken from a terminal maker. |
| Activation energy of contact creep (DCI-168) | still unavailable | 2026-12-11 | Searched; no source for this terminal found | 0.5 to 0.9 eV stays an estimate. |

## What changed in the twin

- `engine.py`: `PIN_RATING_A` 9.5 → 9.2 and every figure derived from it;
  the sense table's attribution; the prose at all five levels on the
  `cabled`, `sense`, `idle`, `ramp`, `full`, `sustained` and `done` steps.
- `anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`: the same figures and
  attributions; the source list gained Intel, ComputerBase, heise, PCGamesN,
  Igor's Lab and KitGuru.
- `tests/test_engine.py` pins 9.2 A, 1.18 and 1.10; `tests/test_tour.py`
  looks for 9.2 in the signature beat's neighbour.
- `frontend/src/components/PowerCounters.tsx`: the sharing table's column
  header and two footnotes. `frontend/smoke.json` needed no change: none of
  its text assertions quote a changed string.
- `leveling.py` is untouched.

## 2026-12-12 (supply scenarios, TI-029)

| Source | URL read | What it settled |
|---|---|---|
| Intel ATX 3.1 guide, rev. 2.1a, sections 3.1 to 3.2 | https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf | Sustained power is the average in any 1 s window. Card excursions (total, over 75 W cards): 3x to 100 us, 4 - 0.2171 ln(T) to 1 s. Supply excursions (over 450 W with 12V-2x6): 200% 100 us, 180% 1 ms, 160% 10 ms, 120% 100 ms. 55 A RMS over 1 s at 600 W. |
| SlashGear | https://www.slashgear.com/1902896/rtx-5090-how-much-power-can-pull-nvidia-geforce-gpu | 901.1 W under 1 ms and 738 W up to 10 ms, attributed to Igor's Lab. |
| Igor's Lab, power page | not re-read: HTTP 403 | The 900 W figure rests on the 2026-11-25 reading. |
| TechPowerUp's write-up of the same | not read: HTTP 403 | Nothing is taken from it. |

## 2026-12-18 (per-pin current panel, DCI-364)

| Source | URL read | What it settled |
|---|---|---|
| Intel ATX 3.1 guide, rev. 2.1a, section 5.2.2.4.3 | https://cdrdv2-public.intel.com/336521/336521_Rev2p1a.pdf (downloaded, text extracted) | "Power Pin Current Rating: (Excluding sideband contacts) 9.2 A per pin/position with a limit of a 30 °C T-Rise", the figure the panel's tick is drawn at. |
| Hackaday | https://hackaday.com/2025/02/24/the-importance-of-current-balancing-with-multi-wire-power-inputs | der8auer's pattern as the sharing table's basis line states it: over 22 A in two of the six 12 V wires, around 2 A in the others, 150 °C at the supply end. |

Nothing in the engine changed. The panel draws `sharing_table()`'s amps; the
heat ratios (6.44, 0.053, 2.18) are this twin's arithmetic on them and are
labelled so on the page.
