# Source verification — NVIDIA DRIVE Hyperion twin

Pass run on 2026-11-27. No trace number, phase, stage length or tour step id
changed. The corrections are to prose, catalog entries, anatomy stats and
source lists.

How sources were read:

- **PDF text**: the file was downloaded and its text extracted with `mutool draw -F txt`.
- **Verbatim fetch**: a fetch tool that summarises pages was asked for exact sentences in fragments, and only what it returned inside quotation marks is treated as verified. Quotes used in the twin were returned the same way on two separate requests.
- **Search excerpt**: the page itself was not read.

## Sources

| Source | Outcome | Date | URL read | How read | Claims settled or changed |
|---|---|---|---|---|---|
| NVIDIA Hyperion product page | confirmed | 2026-11-27 | https://www.nvidia.com/en-us/solutions/autonomous-vehicles/drive-hyperion/ | verbatim fetch | "production-ready sensor and compute platform for robotaxis and Level 4-capable autonomous vehicles"; "dual NVIDIA DRIVE AGX Thor system-on-a-chip (SoCs)"; "Redundant compute, sensors, and functional safety mechanisms meet all ISO 26262 ASIL-D requirements." all present verbatim. The page gives no sensor counts and no version number, and does not contain "fail", "fallback" or "arbitrat". |
| NVIDIA press release, October 28, 2025 | confirmed | 2026-11-27 | https://nvidianews.nvidia.com/news/nvidia-uber-robotaxi | verbatim fetch | Two DRIVE AGX Thor; "more than 2,000 FP4 teraflops (1,000 TOPS of INT8)"; "14 high-definition cameras; nine radars, one lidar and 12 ultrasonics"; "makes any vehicle L4-ready"; "safety-certified" DriveOS; 100,000 vehicles starting in 2027; Stellantis, Lucid, Mercedes-Benz. Corrected from it: the inspection lab's inaugural members are "AUMOVIO, Bosch, Nuro and Wayve", and the lab was already "accredited by the ANSI Accreditation Board" in October 2025. Aurora and Waabi are trucking partners "powered by the NVIDIA DRIVE platform"; the catalog now lists them as trucking with Volvo Autonomous Solutions. |
| NVIDIA press release, January 6, 2025 | confirmed, one wording corrected | 2026-11-27 | https://nvidianews.nvidia.com/news/nvidia-drive-hyperion-platform-achieves-critical-automotive-safety-and-cybersecurity-milestones-for-av-development | verbatim fetch | "NVIDIA DriveOS 6.0 conforms to ISO 26262 Automotive Safety Integrity Level (ASIL) D standards, pending certification release." present verbatim. TÜV SÜD ISO 21434 and TÜV Rheinland UNECE statements confirmed. "Available in the first half of this year" confirmed (it describes the Hyperion iteration with Thor). The release does not quote TÜV SÜD; the catalog's "quoting TÜV SÜD" was changed. The release says "NVIDIA is now accredited by the ANSI National Accreditation Board (ANAB)", which corrects the catalog's "accredited in June 2026". |
| NVIDIA Halos for autonomous vehicles | confirmed | 2026-11-27 | https://www.nvidia.com/en-us/ai-trust-center/halos/autonomous-vehicles/ | verbatim fetch (two requests) | "Under the ISO 26262 standard, NVIDIA DriveOS 6.0 is certified ASIL D conformant and Thor-X SoC is assessed as ASIL D conformant." present on this page. (The sibling finding that "ASIL D conformant" is absent from Halos pages does not apply to this autonomous-vehicles page.) "NVIDIA Hyperion integrates NVIDIA DRIVE AGX compute and diverse sensors in a redundant safety architecture."; "22,000+" "Platform safety monitors"; TÜV SÜD process statement; Halos Classical Stack; "ANAB accredited the NVIDIA Halos AI Systems Inspection Lab as an ISO/IEC 17020 Inspection Body." all confirmed. |
| NVIDIA press release, March 16, 2026 | confirmed | 2026-11-27 | https://nvidianews.nvidia.com/news/drive-hyperion-level-4 | verbatim fetch | BYD, Geely, Isuzu, Nissan; Nissan "powered by Wayve software"; first half of 2027 in Los Angeles and the San Francisco Bay Area; "28 cities and four continents by 2028" in the body, "28 markets" in the summary; "Built on ASIL D-certified DriveOS foundations, its unified, three-layer safety architecture"; when-and-if-available. New: editor's note "The name of NVIDIA DRIVE Hyperion was changed to NVIDIA Hyperion in September 2026." |
| NVIDIA Autonomous Vehicles Safety Report (marked JUN26) | new source; corrected the twin | 2026-11-27 | https://images.nvidia.com/aem-dam/en-zz/Solutions/auto-self-driving-safety-report.pdf | PDF text | Replaces "NVIDIA publishes no fallback behaviour". NVIDIA states the goal: "for L3/L4 we must continue to operate safely and reach a minimal-risk condition"; "Every NVIDIA autonomous driving system includes a fallback strategy that enables the driver to regain proper control of the vehicle or allows the autonomous vehicle to return to a minimal risk condition independently"; "The minimal risk conditions vary according to the type and extent of a given failure"; "If significant danger is detected, the system is designed to come to a safe stop"; redundant and diverse functionality "ensures that the vehicle will continue to operate safely when a fault is detected or reconfigure itself to compensate for a fault". Confirms DriveOS 6.0 certified by TÜV SÜD, Orin "up to 254 TOPS", Thor "1,000 INT8 TOPS". Gives the ASIL D systematic / ASIL B random-fault split for the Orin SoC and no such statement for Thor. Contains nothing on two computers, arbitration, handover time or wiring. |
| NVIDIA blog, Ali Kani, September 10, 2026 | new source; corrected the twin | 2026-11-27 | https://blogs.nvidia.com/blog/robotaxi-leaders-full-stack-open-platform/ | verbatim fetch (two requests) | "Its redundant compute and sensing design supports fail-operational driving if a sensor or compute component fails." So "fail-operational" is NVIDIA's word; the overview, README and catalog were corrected. The same post gives Hyperion 10 "14 high-definition cameras, nine radars, three lidars and 12 ultrasonics", against the October 2025 release's one lidar; the twin keeps one and reports both. |
| NVIDIA IGX Thor functional safety brief | confirmed (was a search excerpt) | 2026-11-27 | https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf | PDF text | "The process with which IGX SoC has been developed is compliant with ISO 26262 up to ASIL D"; "Thor SoC meets the applicable ISO 26262 requirements for random hardware integrity of ASIL B and compatible up to IEC 61508 SIL 2 (SIL 3 for Safety Island)." The catalog's Thor entry now states the split and no longer says "does not reconcile". This brief is for IGX Thor; no document read gives a random-hardware grade for DRIVE AGX Thor by name. |
| NVIDIA press release, May 31, 2026 | read for status, not cited in the app | 2026-11-27 | https://nvidianews.nvidia.com/news/nvidia-drive-hyperion-becomes-the-global-platform-for-a-robotaxi-ready-world | verbatim fetch | Uber and Autobrains robotaxi programme in Munich "later this year"; Foxconn service planned for 2028; nothing in public service. |
| NVIDIA press release, October 21, 2026 | read for status, not cited in the app | 2026-11-27 | https://nvidianews.nvidia.com/news/european-mobility-leaders-build-safe-vehicles-and-robotaxi-fleets-on-nvidia-hyperion | verbatim fetch | European programmes described as future; nothing in public service. |
| NVIDIA Halos OS blog, June 10, 2026 | read, nothing found | 2026-11-27 | https://blogs.nvidia.com/blog/halos-os-robotaxi-safety/ | verbatim fetch | Contains no "redundan", "fallback", "fail-operational", "arbitration" or mention of two computers. |
| NVIDIA robotaxi glossary; NVIDIA Halos safety-certification page | read, supporting | 2026-11-27 | https://www.nvidia.com/en-us/glossary/robotaxi/ ; https://www.nvidia.com/en-us/ai-trust-center/physical-ai/safety-certification/ | verbatim fetch | "NVIDIA DRIVE AGX Thor and NVIDIA Halos provide redundant compute and full-stack safety"; lab "accredited for ISO/IEC 17020 by ANSI National Accreditation Board (ANAB)". |
| ANSI, June 22, 2026 | still unavailable | 2026-11-27 | https://www.ansi.org/standards-news/all-news/6-22-26-anab-accredits-nvidia-halos-ai-inspection-lab (403); https://anab.ansi.org/?p=52513 (403) | search excerpt | The accreditation is confirmed from NVIDIA's pages. What the June 2026 announcement added to the January 2025 accreditation is not known; the catalog no longer dates the accreditation to June 2026. "onsemi first to pass" (README only) was not confirmed and has been removed. |
| Fierce Sensors, October 2025 | still unavailable | 2026-11-27 | https://www.fiercesensors.com/sensors/sensors-are-key-nvidia-tie-uber-100k-robotaxis (403) | search excerpt | The Ali Kani "redundant system will step in so that any moving vehicle can get to a safe stop" remark is still second-hand and labelled so everywhere. The excerpt ties it to a sensor failure, not a computer failure. The trace no longer leans on it: the safety report is the primary source for the stop. |
| Press reports on Uber, Lucid and Nuro | second-hand | 2026-11-27 | search results only | search excerpt | Driverless testing in the Bay Area in late November 2026, no public riders. Not used in the app; in the README's shipping status with that label. |

## What changed (old → new)

- "Fail-operational ... is the industry's [word], not NVIDIA's" → NVIDIA's September 2026 post uses it (anatomy overview at levels 3 and 4, README, catalog).
- "NVIDIA publishes ... no fallback behaviour" → NVIDIA's safety report publishes the goal (minimal-risk condition, varying with the failure) and no mechanism (anatomy overview and stats, engine `handover` and `mrm` prose, tour `fault` and `mrm` beats, catalog handover category, README, `models.py` and `engine.py` docstrings).
- Thor safety grade: "the two statements may cover different things and this twin does not reconcile them" → process ASIL D, random hardware integrity ASIL B, from the brief's own text (catalog Thor entry, Thor region description, technical overview).
- DriveOS 6.0: "quoting TÜV SÜD" → "listing it with the work of TÜV SÜD"; the safety report's certification sentence added.
- Halos AI Systems Inspection Lab: "accredited in June 2026" and "Bosch, Nuro and Wayve were among the first participants" → accredited by January 2025, ISO/IEC 17020 per NVIDIA's Halos page, inaugural members AUMOVIO, Bosch, Nuro and Wayve.
- Lidar count: one (unchanged in the map and tests) → one, with NVIDIA's later "three lidars" stated in the lidar region, the stats, the cruise step, the tour's sensor beat and the catalog.
- Name: added that NVIDIA renamed DRIVE Hyperion to NVIDIA Hyperion in September 2026 (stat, catalog, README). Titles and directory unchanged.
- Shipping status: re-checked; still no Hyperion vehicle found in public driverless service. Added as a stat.
- Partner list: Aurora and Waabi moved to trucking, with Volvo Autonomous Solutions.

## Sentences no source supports

- "The word is the industry's, not NVIDIA's" (overview, level 3) and the README's "None of the NVIDIA pages or releases read uses it". Contradicted by NVIDIA's September 10, 2026 post. Removed.
- "An NVIDIA-run inspection body, accredited in June 2026" (catalog). NVIDIA said it was accredited in January 2025. Corrected.
- "Bosch, Nuro and Wayve were among the first participants", attributed to ANSI's announcement. The supported sentence is NVIDIA's, from October 2025, and includes AUMOVIO. Corrected.
- "quoting TÜV SÜD" (catalog, DriveOS). The January 2025 release quotes only Jensen Huang. Corrected.
- "onsemi first to pass" (README, second-hand list). No source read mentions onsemi. Removed.
- "the one description on record, reported by Fierce Sensors" (engine, handover step). It was never the only description; NVIDIA's safety report describes the fallback goal. Rewritten.

## Still unverified

- The Fierce Sensors article and the ANSI and ANAB pages (all HTTP 403).
- Which lidar count is current for Hyperion 10: NVIDIA's release says one, its later post says three, and the product page gives none.
- A random-hardware ASIL for DRIVE AGX Thor by name, and what the Halos page's "Thor-X SoC is assessed as ASIL D conformant" covers.
- Whether the Uber, Lucid and Nuro test vehicle is a Hyperion build, and whether the Munich programme started.
- Counterpoint Research and eeNews Europe (search excerpts, as before).
- Everything about the handover mechanism remains the twin's model. No NVIDIA document read describes arbitration, a primary and a standby, handover timing, sensor fan-out or power topology. DriveOS safety manuals are behind NVIDIA's developer programme and were not read.

## Failure scenario `both-computers-fault` (added 2026-12-04)

No source was fetched for this pass, and none read earlier describes a fault
in both computers. The scenario is illustrative throughout and says so in its
own copy: the 60 ms between the faults, the 200 ms hold, the in-lane stop by
the vehicle maker's brake controller, the 4 m/s2 deceleration and the
distances. It cites only the safety report (the minimal-risk goal) and the
product page (two computers).

## Hold-cost table (added 2026-12-18, DCI-354)

No NVIDIA source was fetched for this pass, and none read earlier describes a
command hold. `GET /api/holdcost` is the twin's own arithmetic on the trace's
illustrative 120 ms and 200 ms. Two papers were read as PDF text
(`mutool draw -F txt`) to place the 4 s lane change, which remains an
estimate:

| Source | Outcome | Date | URL read | How read | What it settled |
|---|---|---|---|---|---|
| Huang, Zhang and Peng, 2018 | read | 2026-12-18 | https://arxiv.org/pdf/1808.00869 | PDF text | "the mean duration of lane change in highway (4.3s) is longer than the duration of lane change in local road (2.0s)" |
| Li, Yang, Pan and Ma, 2022 | read | 2026-12-18 | https://arxiv.org/pdf/2108.06640v3 | PDF text | Table II: passenger cars, left, 1,355 samples, mean 7.568 s, median 7.400 s, minimum 3.560 s |
| A paper giving a clothoid parameter from speed and lateral jerk (search result) | not read | 2026-12-18 | yadda.icm.edu.pl (403) | search excerpt | Nothing used. The 250 m clothoid parameter and the 2 s gap are estimates with no source. |
