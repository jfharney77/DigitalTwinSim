# NvidiaKyber800VDC — source verification

Pass run on **2026-11-25**. Each document was downloaded and read as raw
page text or as text extracted from the PDF, not through a summarising
fetch tool. No engine number changed: every stage efficiency, the current
density and the timings were already labelled illustrative, and the
arithmetic (I = P/V, the ledgers) does not depend on a source. What
changed is attribution and four statements of fact, listed below.

## Previously unopened sources

| Source | Outcome | Date read | URL actually read | Claims settled or changed |
|---|---|---|---|---|
| NVIDIA white paper, "800 VDC Architecture for Next-Generation AI Infrastructure" (Huntington and Tu, October 2025, 18 pp.) | **corrected** | 2026-11-25 | https://dam-cdn.nvd.orangelogic.com/AssetLink/qq0vy0u48xfr0c81i2m1781pwea64n8v.pdf (linked as "Whitepaper" from https://www.nvidia.com/en-us/data-center/technologies/800-vdc-architecture/) | Confirmed: idle about 30% to 100% load swing; 64:1 LLC with matrix transformer, 800 V to 12 V, "additional 1%" efficiency and 26% less area than the 50 V multistage path; rectifier strings about 1.5 MVA at about 99%; MV rectifier and SST up to 7.5 MVA at 98.5% or better; the rack accepts ±400 V or 800 V; "side power rack". Corrected: the 100 ms to 10 s storage band is "a mix of solutions", not supercapacitors (those are named in NVIDIA's October 13, 2025 post); the paper puts large batteries at the utility connection; its busway table is 0.6 against 1.7 kW/mm², which it gives as 157% more power, not "the same comparison" as the blog's 85%; its MV example is 35 kV, not 13.8 kV (13.8 kV is the May 2025 post's). "Reported" labels on these figures removed. |
| NVIDIA white paper V2, "800 VDC Architecture: Industry Alignment & Execution" (Huntington and Tu, 2026, 36 pp.; not on the original list, found beside the first) | **corrected** | 2026-11-25 | https://dam-cdn.nvd.orangelogic.com/AssetLink/7rj0u54stc41tk6s57dbs2p0qdte5874.pdf | Changed: racks fed by the first-step power rack keep an 800 V to 54 V DC/DC shelf (six 15 kW supplies) and the 54 V busbar, so use case 1 no longer says the first-step rack "is already the rack the map draws", and a catalog option for that shelf was added. Changed: protection copy now gives MCCBs first, SSCBs long term (125 A now, 1,250 A for native racks), IMD on the facility bus, RCM at the rack tap. Changed: earthing scheme moved from "unpublished" to "four options under evaluation". Added: power rack about 660 kW, "entering production in Q3 2026", one or two compute racks per power rack; power center up to 2 MW, "as soon as Q3 2027"; power block 4.8 MW, direct MV form "toward 2029"; the three steps are "not sequential requirements"; Vera Rubin NVL72 up to 330 kW; native racks "approaching 1 MW". Confirmed: "two-wire architecture with positive and return conductors". The paper does not mention Kyber or a Kyber date. |
| OCP joint white paper (March 2026): "Data Center Facility – Low Voltage Direct Current Power Distribution", version 1.0, dated 30 March 2026 (155 pp.), and version 1.1.0, dated 2 September 2026 (239 pp.) | **corrected** | 2026-11-25 | https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-0-final-pdf/ and https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-1-0-pdf | Confirmed: an OCP white paper was published in March 2026. Corrected: it is a community paper (sub-project leads from ABB, Eaton, Siemens, Schneider Electric, UL Solutions, Google; contributors from NVIDIA and Microsoft) that surveys several DC schemes "rather than promoting a single solution"; the catalog now says so and no longer says the twin did not open it. Changed: version 1.0 lists "Startup Sequence (Black Start, Precharging)" as future work; version 1.1.0, section 10.6.5, describes the order the trace uses (insulation monitoring healthy and rack feeds open, precharge under a current limit, close the main contactor only when the voltage difference is within limits). The sequence is therefore no longer labelled only as the twin's reading; its durations and the precharge resistor still are. |
| OCP SST specification v0.3: "Solid State Transformer (SST) Specification", revision 0.3.0, authors Google, Microsoft, NVIDIA (24 pp.) | **confirmed** | 2026-11-25 | https://www.opencompute.org/documents/ocp-sst-design-specification-v0-3-final-pdf | Confirmed: version 0.3 exists; the document says "effective 6/22/2026" and the PDF was created July 2, 2026, consistent with NVIDIA's "July 2026". Added to the copy: 13.8 kV input at 5 MW and 34.5 kV at 5 or 10 MW; 800 V unipolar output; efficiency at least 98% from 50% to 100% load; DC earthing floating or high-resistance. Its grounding and insulation-monitoring sections are empty ("details will be provided in later revisions"). The twin's illustrative 98.5% rectifier stage sits between this floor and NVIDIA's "98.5% or better". |
| NVIDIA GTC 2026 material | **still unavailable** (partly) | 2026-11-25 | https://blogs.nvidia.com/blog/gtc-2026-news/ (read: one mention of Kyber, none of 800 VDC); https://glennklockwood.com/garden/kyber (third-party notes on the Kyber shown at GTC 2026) | No GTC 2026 session, slide or NVIDIA text on 800 VDC was found. Settled from third-party notes only, and labelled as press or reporting in the copy: Kyber was shown at GTC in March 2026 as NVL144 and NVIDIA did not restate its rack power. The 2026 white paper says the Google, Microsoft and NVIDIA collaboration was announced at GTC Taipei 2026; that announcement itself was not found. |
| SemiAnalysis report on the Kyber schedule (thread of July 5, 2026) | **confirmed**, second-hand | 2026-11-25 | https://www.tomshardware.com/pc-components/gpus/nvidias-kyber-rack-for-rubin-ultra-slips-to-2028 (embeds and quotes the thread); https://www.sdxcentral.com/news/nvidia-pushes-kyber-release-to-2028-following-manufacturing-concerns-report/ ; https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidias-huang-vows-to-deliver-giant-amounts-of-vera-rubin-company-says-that-our-roadmap-is-intact | Confirmed: SemiAnalysis said Kyber NVL144 was "delayed by more than 12 months, pushing it back to 2028", cause the PCB midplane; 144 Rubin Ultra packages per rack; about 600 kW (SDxCentral, citing NVIDIA's earlier figure). Confirmed: NVIDIA's statement "Our roadmap is intact". Corrected: the copy said NVIDIA "told CNBC"; the statement as read was given to Tom's Hardware, so the copy now says "NVIDIA's reply to the press". The thread itself (on X) was not opened. |
| CNBC report on the Kyber schedule | **still unavailable** | 2026-11-25 | none (search did not return the article; https://thenextweb.com/news/nvidia-kyber-rack-delay-2028 and Spheron say CNBC reported it) | Nothing in the twin now rests on CNBC. The README lists it as not opened. |
| SemiAnalysis, "Inside the 800VDC Revolution – Part 1" (May 26, 2026) | **confirmed**, public portion only | 2026-11-25 | https://newsletter.semianalysis.com/p/inside-the-800vdc-revolution-part | Read to the paywall. Added, labelled as reported: SemiAnalysis says Kyber's on-blade power module takes 800 V in and converts to about 50 V, not to 12 V as NVIDIA's papers describe. The twin keeps NVIDIA's 64:1 stage and states the disagreement in the trace (levels 3 and 4), the map and the catalog. Its "Kyber Ultra approaching 660 kW" matches TrendForce's figure already quoted. The paid portion was not read. |

## Sources the build agent read through a summarising tool, re-read raw

| Source | Outcome | URL | Notes |
|---|---|---|---|
| NVIDIA technical blog, May 20, 2025 (updated July 31) | **corrected** | https://developer.nvidia.com/blog/nvidia-800-v-hvdc-architecture-will-power-the-next-generation-of-ai-factories/ | Confirmed word for word: 13.8 kV, 85%, 45%, up to 5%, up to 70%, up to 30%, up to 200 kg and 200,000 kg, up to eight shelves, up to 64 U, 576 Rubin Ultra GPUs, two-conductor feeds, Kyber 2027, the partner list. Corrected: the post does not list "fuse-and-disconnect combinations, solid-state devices and safety breakers"; that sentence was the summarising tool's. It was removed from the trace (levels 3 and 4), the map, the catalog and the tour, and the catalog option `fuse-disconnect` became `mccb`. |
| NVIDIA blog, August 11, 2026 | **confirmed** | https://blogs.nvidia.com/blog/800-vdc-power-architecture-ai-factory/ | "joint white paper March 2026", "Specification v0.3 July 2026", more than 80 companies, power rack second half of 2026, up to 2 MW per row in 2027, DC power block undated. |
| TrendForce, June 25, 2026 | **confirmed** | https://www.trendforce.com/presscenter/news/20260625-13121.html | 3Q26 shipments, optional for Vera Rubin, about 225 kW and about 660 kW, one power rack per one or two Rubin Ultra racks, 2.5-year transformer lead time. |
| Xenospectrum, August 17, 2026 | not re-read | https://xenospectrum.com/en/nvidia-800vdc-ai-factory-transition/ | Returned 403. Nothing in the twin now depends on it alone. |

## What changed in the twin

- `backend/app/engine.py`: prose only, at the levels named. `rectify`
  (levels 3, 4), `protect` (levels 1 to 4), `busway` (3, 4), `stepdown`
  (3, 4). No stage, efficiency, constant, label or counter changed, so the
  happy-path numbers and `frontend/smoke.json` are unchanged.
- `backend/app/anatomy.py`: descriptions of the grid, rectifier,
  protection, busway, storage, feed, 64:1 and GPU regions; one stat; nine
  primary and press sources added to the source list.
- `backend/app/catalog.py`: 19 passages; `fuse-disconnect` renamed `mccb`;
  new option `dcdc-shelf-800-to-54`.
- `backend/app/usecases.py`: use case 1 rebuilt around the DC/DC shelf;
  dates and rationales elsewhere.
- `backend/app/tour.py`: beats `direct-current-has-no-zero` (levels 1, 3,
  5), `storage-on-the-bus` (3), `sixty-four-to-one` (3, 5).
- `backend/tests/test_catalog.py`: three tests added for the corrections.

## Left unverified

- CNBC's report and the SemiAnalysis thread itself; the paid part of the
  SemiAnalysis article.
- Any NVIDIA GTC 2026 statement about 800 VDC.
- Whether the 800 VDC power rack has shipped to customers. NVIDIA's white
  paper says it "is entering production in Q3 2026"; no shipment
  announcement was found.
- A revised NVIDIA date for Kyber. None was found.
- The publication date of NVIDIA's second white paper. The PDF carries no
  date; it was linked from NVIDIA's August 11, 2026 post and refers to GTC
  Taipei 2026.
- NVIDIA's "up to 5%", "up to 70%", "up to 30%" and "up to 200 kg"
  figures remain NVIDIA's claims. Neither white paper derives them.

## Addendum, 19 December 2026: the breaker's race (DCI-258)

Two sources re-read for what they say about fault current and breakers. PDFs
downloaded with curl, text extracted with mutool.

| Source | Date read | What it gives | What it does not |
|---|---|---|---|
| NVIDIA white paper, "800 VDC Architecture: Industry Alignment & Execution" (https://dam-cdn.nvd.orangelogic.com/AssetLink/7rj0u54stc41tk6s57dbs2p0qdte5874.pdf) | 2026-12-19 | SSCBs "interrupt current before the fault reaches its maximum value" and "isolate faults within sub-millisecond timeframes"; target ratings of 125 A (air-cooled, for 800 V to 54 V shelves) and 1,250 A ("likely utilizing liquid-cooled designs, for future native 800 VDC compute rack power interfaces"); MCCB "clearing time may be up to approximately 20 ms" at the 125 A branch; current limiting wanted at DC sources, capacitors included | Any bus capacitance, loop inductance, trip threshold, delay, or fault current |
| Open Compute Project, LVDC white paper v1.1.0, 2 September 2026, section 7 (https://www.opencompute.org/documents/dcf-power-distribution-lvdc-white-paper-version-1-1-0-pdf) | 2026-12-19 | Rate of rise "in the order of several tens of A/µs has been experienced"; a simulated bolted short on a reference 800 V design: "about 1 kA/μs", peak "about 92 kA"; SSCB "breaking time in the order of microseconds", rated by di/dt "up to several hundreds A/µs"; mechanical breakers "about 1 ms ... to a few tens of milliseconds" | Kyber. Its reference design is a 4 MW system with batteries on the load bus |

Every circuit value in `app/breaker_race.py` (2 to 8 mF, 0.5 to 2 µH, 5 mΩ,
a 2,500 A trip, 1 to 10 µs of delay, 20 ms for a moulded-case breaker on a
1,250 A feed, a rectifier limited to 1.5 times rated) is this twin's estimate
and is tagged so on the page. The base loop's 800 A/µs is above the Open
Compute Project's "several hundreds A/µs" for what a solid-state breaker can
interrupt, which the page says. The 1,200 J per supply that the 4 mF estimate
leans on is the catalog's figure and was not re-read today.
