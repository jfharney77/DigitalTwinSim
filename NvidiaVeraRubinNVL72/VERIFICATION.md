# Source verification — NvidiaVeraRubinNVL72

Pass run on 2026-11-27. Every source the twin cites was fetched again and
read as raw text where the site allowed it. "Raw page text" means the HTML
was downloaded with curl and stripped to text locally, then searched for the
exact phrases; no summarising tool stood between the page and the check.

No trace number changed. Phase order, the unique longest stage (`test`) and
the signature tour step (`tray-without-cables`) are unchanged.

## Sources

| Source | Outcome | Date read | URL read | How read | What it settled or changed |
|---|---|---|---|---|---|
| NVIDIA developer blog, "Vera Rubin POD" (Mar 16, 2026) | confirmed | 2026-11-27 | https://developer.nvidia.com/blog/nvidia-vera-rubin-pod-seven-chips-five-rack-scale-systems-one-ai-supercomputer | raw page text | Verbatim: "a cable-free, hose-free, and fanless design"; "from nearly two hours to just five minutes—up to 20x faster assembly and serviceability"; 72 GPUs, 36 CPUs, 18 + 9 trays; two superchips "with 17,000 components each"; eight ConnectX-9 and one BlueField-4 in "front modular bays ... through the PCB midplane"; "four modular preintegrated cable cartridges housing 5,000 copper cables"; 45 °C; "new internal tray manifolds"; busbars "up to 5,000 A"; 1.3 million components, "roughly 4,000 lbs"; switch trays replaced "while the rack continues operating"; SOCAMM. New: it uses "Kyber NVL144" for a later rack. |
| NVIDIA developer blog, "Inside the NVIDIA Vera Rubin Platform" (Jan 5, 2026) | corrected (new source) | 2026-11-27 | https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/ | raw page text | "Assembly that used to take more than 1.5 hours for Blackwell now takes only ~5 minutes"; "reduces service time by up to 18x"; "Although the compute tray must be taken offline during maintenance". The last replaced the twin's reading that a live swap was simply unpublished. Also: "eliminates many manual PCIe, networking, and management connections within the tray". |
| NVIDIA press release, "NVIDIA Kicks Off the Next Generation of AI With Rubin" (Jan 5, 2026) | confirmed (new source) | 2026-11-27 | https://nvidianews.nvidia.com/news/rubin-platform-ai-supercomputer | raw page text | Primary source for 18x: "modular, cable-free tray design enables up to 18x faster assembly and servicing than Blackwell". |
| OCP, MGX Accelerated Computing Rack and Trays Design Specification, rev 1.2.0 (NVIDIA; effective Oct 6, 2026) | corrected (new source) | 2026-11-27 | https://www.opencompute.org/wp-content/uploads/2026/10/MGX-Accelerated-Computing-Rack-and-Trays-Specification-1.2.0-Final.pdf | PDF text (mutool), all 92 pages; figure 20 rendered and viewed | Contradicts three choices in the drawing, now stated in the copy: three front bays (Bay B, Bay C, Bay B), not eleven slots; a "manifold and midplane assembly" in the former fan zone, not a rail between the superchips; front bays with "blind mate liquid cooling through MQD-03 quick disconnects". Settles the coolant edge join as a blind mate (UQD-08 insert in a float mechanism, UQDB-08 socket on the rack manifold). Confirms 5000 A busbar and 250 kW. It does not name Vera Rubin and gives no module or connector count for that tray: "specific module and IO board designs are not included". |
| StorageReview, CES 2026 launch report (Jan 6, 2026) | confirmed; attribution corrected | 2026-11-27 | https://www.storagereview.com/news/nvidia-launches-vera-rubin-architecture-at-ces-2026-the-vr-nvl72-rack | raw page text | Verbatim: "uses only PCBs and connectors"; "blind-mate connectors when inserted into the rack"; "The only external connections are two liquid inlet and outlet hoses"; "approximately 100 minutes"; "by 18x"; 88 cores. The 100 minutes is StorageReview's sentence; the copy said "NVIDIA's roughly 100 minutes" and now names StorageReview. |
| SDxCentral, "Nvidia opens up Vera Rubin rack and tray designs to OCP" (Oct 12, 2026) | confirmed; attribution corrected | 2026-11-27 | https://www.sdxcentral.com/news/nvidia-opens-up-vera-rubin-rack-and-tray-designs-to-ocp/ | raw page text | MGX 1.2, cable- and fan-free trays, 5,000-amp busbar, 250 kW confirmed. "without any unwanted spillage" is SDxCentral's phrase; the copy attributed it to NVIDIA's contribution and now attributes it to SDxCentral. |
| NVIDIA press release, "Vera Rubin Ramps Into Full Production" (May 31, 2026) | confirmed | 2026-11-27 | https://nvidianews.nvidia.com/news/vera-rubin-full-production-agentic-ai-factory | raw page text | "Production shipments of Vera Rubin are set to begin starting this fall." Builder list confirmed. |
| NVIDIA press release, Q3 fiscal 2027 results (Nov 17, 2026) | corrected (new source) | 2026-11-27 | https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-third-quarter-fiscal-2027 | raw page text | Status moved to shipping: "Vera Rubin NVL72 ... has shipped"; "Ramped production and began shipping NVIDIA Vera Rubin NVL72", racks running at CoreWeave, Google Cloud, Microsoft Azure, Oracle Cloud Infrastructure and Nebius. |
| NVIDIA blog, "Vera Rubin Driving Performance Per Watt" (Jul 21, 2026) | corrected (new source) | 2026-11-27 | https://blogs.nvidia.com/blog/vera-rubin/ | raw page text | "no cables, fans or hoses in the tray, cutting compute tray assembly time from hours to one minute". The README had "about one minute" as other outlets' figure; it is NVIDIA's own. |
| NVIDIA blog on the 2025 OCP Global Summit (Oct 13, 2025) | confirmed (new source) | 2026-11-27 | https://blogs.nvidia.com/blog/gigawatt-ai-factories-ocp-vera-rubin | raw page text | "central printed circuit board midplane replaces traditional cable-based connections"; editor's note on "a branding change from Vera Rubin NVL144 to Vera Rubin NVL72". |
| The Next Web (Jul 21, 2026) | confirmed | 2026-11-27 | https://thenextweb.com/news/nvidia-vera-rubin-full-production-customers | raw page text | Shipping to OpenAI, CoreWeave, Google Cloud, Microsoft Azure, Meta and Dell; "Volume shipments ... are still ahead." |
| Tom's Hardware, "$20 billion of Vera Rubin systems in Q3" (Aug 27, 2026) | confirmed (new source) | 2026-11-27 | https://www.tomshardware.com/tech-industry/artificial-intelligence/nvidia-expects-to-sell-usd20-billion-worth-of-vera-rubin-hardware-this-quarter-would-account-for-20-percent-of-data-center-revenue-its-fastest-ramp-in-company-history | raw page text | "commenced first revenue shipments of actual VR200 NVL72 racks in August". |
| Tom's Hardware, Jensen Huang CES 2026 Q&A | confirmed (was a search extract) | 2026-11-27 | https://www.tomshardware.com/pc-components/gpus/jensen-huang-ces-2026-q-and-a | raw page text, full page | "it used to take two hours to assemble this node. But now, Vera Rubin takes five minutes."; "The fact that there are no cables, instead of 43 cables, and that it's 100% liquid-cooled instead of 80% liquid-cooled, makes a huge difference." |
| The Register, CES 2026 (Jan 5, 2026) | confirmed (was a search extract) | 2026-11-27 | https://www.theregister.com/2026/01/05/ces_rubin_nvidia/ | raw page text | "Nvidia has decided not to use the NVL144 naming convention and to stick to counting SXM modules as GPUs rather than dies." |
| Fast Company, "Where Nvidia is going, it doesn't need cables" | still unavailable | 2026-11-27 | https://www.fastcompany.com/91578917/nvidia-vera-rubin | HTTP 403 to curl and to the fetch tool; Internet Archive has no snapshot; search excerpt only | Second-hand only: Andrew Bell, "We call it cableless—it actually has two cables" (power, networking); two to three hours; 50 to 60 cables in the older tray. Labelled as a search summary wherever it appears. |

Not re-read and not used for any figure: Tom's Hardware on NVIDIA's SuperLab
(about two and a half hours for a Grace Blackwell tray), SemiAnalysis on the
naming, Implicator ("six minutes"). HPCwire's ASUS release and Data Center
Dynamics returned 403 and were not needed.

## What changed

| Where | Before | After |
|---|---|---|
| Status | "in production"; no update after July 2026 | shipping; NVIDIA, Nov 17, 2026: "has shipped" |
| Source of 100 minutes | "NVIDIA's roughly 100 minutes" | StorageReview's report of NVIDIA's CES launch; NVIDIA's own figures listed beside it |
| NVIDIA's time claims listed | nearly two hours, five minutes, 20x; 100 minutes and 18x "at CES" | adds "more than 1.5 hours" and "up to 18x" (Jan 2026, primary), "two hours" (Huang), "from hours to one minute" (Jul 2026) |
| Tray offline for service | "has not said ... whether a front-bay module can be swapped with the tray live"; the twin "takes the cautious path" | NVIDIA: "the compute tray must be taken offline during maintenance"; the trace follows it |
| Coolant edge join | "Sources disagree on how" | blind mate per MGX 1.2 (UQD-08 in a float mechanism); StorageReview's "two hoses" read as the supply and return fittings, labelled the twin's interpretation |
| Front bays | eleven single-card modules, unqualified | still drawn; the copy says the published example tray has three wide front bays |
| Coolant rail | position "the drawing's"; front-bay cooling "not published" | the copy says MGX 1.2 puts the manifold with the midplane and feeds liquid to the front bays, so the twin's two fluid joins undercount |
| "cold plate swapped without spilling" | attributed to NVIDIA's OCP contribution | attributed to SDxCentral |
| Spine cables | "about 5,000" in the anatomy | "5,000" where NVIDIA is cited (other prose keeps "about") |
| Name | NVL144 was the old name | adds that NVIDIA now uses "Kyber NVL144" for a later rack |
| 43 cables | "via a search extract" | read in the transcript itself |
| Tests | 71 | 73 (two tests pin the new statements) |

The ledger (15 parts, 16 internal mates, 4 rack mates, 9 faceplate cables),
the counterfactual (38 cables, 4 hoses), the three time constants (20, 140
and 95 s) and every trace value are unchanged. The published specification
contradicts the module list but supplies no count to put in its place, so
changing the numbers would have meant inventing them.

## Sentences no source supports

- "about 100 minutes ... by NVIDIA's CES 2026 figure" (catalog) and
  "NVIDIA's roughly 100 minutes" (trace, several levels). No NVIDIA document
  read contains 100 minutes. NVIDIA's January 2026 text says "more than 1.5
  hours". The figure is StorageReview's. Corrected.
- "At CES in January 2026 NVIDIA gave 18x against about 100 minutes" (trace,
  step 8). The 18x is NVIDIA's; the pairing with 100 minutes is
  StorageReview's. Corrected.
- "NVIDIA's Open Compute contribution describes connectors that let a cold
  plate be swapped without spilling coolant" (anatomy, catalog). The
  specification says nothing about spillage or swapping cold plates; the
  wording is SDxCentral's. Corrected.
- "HPCwire and IT Brief ('about one minute')" as the origin of that figure
  (README). NVIDIA's own July 21, 2026 blog post says "one minute".
  Corrected.
- "which is what lets more than one company build parts that meet at the
  same midplane" (use case). The specification covers chassis, bays, busbar
  and coolant interfaces and says specific module and IO board designs are
  not included. Reworded.

No sentence was found that was invented outright and attributed to NVIDIA in
quotation marks; every quoted phrase in the copy was found verbatim.

## Still unverified

- Everything from Fast Company (403).
- How the eight ConnectX-9 and the BlueField-4 are divided among the front
  bays of the real tray, and the tray's actual count of modules, connectors
  and coolant joins. The OCP package includes 3D models and drawings that
  were not downloaded; they describe an example tray, not a parts list.
- Whether a front-bay module can be changed with the tray still in the rack.
- Where StorageReview's 100 minutes came from (keynote, briefing or slide).
- The MQD quick-disconnect specification, which the MGX document lists as a
  pending OCP contribution.

## Addendum, 4 December 2026: the `module-not-seated` failure scenario

No new source was read and none was found. NVIDIA has not published a tray test procedure, a presence or seating interlock, or any timing for either (see "Still unverified" above). The scenario is labelled illustrative in its `basis`, in the trace steps and in the README. It cites only the 5 January 2026 developer blog, for the cable-free midplane tray.

## Trace decision, 5 December 2026 (DCI-020)

Decision table: [`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md).
The machine-read record is [`trace_decision.json`](trace_decision.json), and
`backend/tests/test_trace_decision.py` holds the default trace and the
anatomy to it. The 27 November pass above kept the fifteen-part ledger
because the specification gave no count to replace it; this decision
replaces it with the specification's example tray. The sections above are
the record of that earlier pass and are left as they were.

| Twin | Verdict | Source | Date | Decided by |
|---|---|---|---|---|
| NvidiaVeraRubinNVL72 | Rebuild | OCP, MGX Accelerated Computing Rack and Trays Design Specification rev 1.2.0 (NVIDIA, October 6, 2026), section 5.5 and Figure 20, section 7.4.8 | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

Source re-read on 2026-12-05: the PDF downloaded with `curl`, the text of all
92 pages extracted with `mutool`, and pages 28, 29, 32 and 80 rendered and
viewed. Verbatim, section 5.5: "blind mate IO connectivity to eliminate
cables"; "eliminate or minimize hoses"; "the Bay B, Bay C, Bay B front
layout of a fanless compute tray"; the "manifold and midplane assembly ...
hosts the blind mate MQD interfaces to distribute liquid to the modules and
blind mate IO connectors to distribute IO and management signals between
modules and HPMs". Figure 20 labels "Dual Fanless uMGX HPMs", "Integrated
Cooling and IO Zone – Cable Free Implementation", "Blind mate MQDs", and the
bay widths 130 mm, 164 mm, 130 mm. Section 7.4.8: fanless bays "support
blind mate liquid cooling through MQD-03 quick disconnects and the MGX IO
connector".

What changed in the default trace (`/api/assemble`):

| Item | Before | After |
|---|---|---|
| Steps | 12 (`kit` ... `power` ... `returned`) | 11 (no `power` step: no power board is in any source) |
| Step indices | `run` 8, `fault` 9, `service` 10, `returned` 11 | `run` 7, `fault` 8, `service` 9, `returned` 10 |
| Parts seated | 15 | 6 (assembly, 2 HPMs, 3 front bays) |
| Internal mates | 16 (14 electrical, 2 fluid) | 10 (5 IO, 5 liquid) |
| Cabled counterfactual | 38 cables, 4 hoses | 10 cables, 10 hoses |
| Assembly seconds, cabled | 300, 6,000 | 120, 2,470 (constants 20, 140, 95 s unchanged and still illustrative) |
| Module swapped | one SuperNIC module | the left front bay module |
| Mates disturbed by the swap | 1 (3 cables cabled) | 2 (2 cables and 2 hoses cabled) |
| Swap seconds, cabled | 40, 880 | 40, 980 |
| Mating actions over the trace | 17 | 12 |
| Faceplate cables during the swap | 8 of 9 | 5 of 9 |
| Unchanged | | 0 cables and 0 hoses in the tray on every step, 4 edge mates, 9 faceplate cables, signature step `tray-without-cables` |

The `module-not-seated` failure scenario was rebuilt on the same part list:
8 steps (was 9), the check fails at step 4 finding 4 of 5 modules and 8 of
10 mates (was 13 of 14 and 15 of 16), the reseat is 40 s against 980 s
cabled (was 880), and the tray passes at 2,560 s on the clock (was 2,740).

**Signature claim.** `tray-without-cables` still holds: no cable and no hose
is counted inside the tray on any step, and the specification's own drawing
of this kind of tray is labelled "Cable Free Implementation". What no longer
holds is the number in the one-line description: the same modules cabled
need 10 cables and 10 hoses on the twin's rule, not 38. The rule counts one
cable per signal medium and two hoses per liquid join, and leaves out power
wiring, so 10 is a floor. NVIDIA's count for the Blackwell tray is 43 cables
(Jensen Huang, CES 2026); the twin does not tune towards it.

Still not in any source read: which ConnectX-9 and BlueField-4 cards sit in
which bay (the twin puts 4, the DPU, 4), how power travels inside the tray,
and whether the Vera Rubin tray is the Figure 20 example or the coplanar
example of Figures 22 and 23.

## Addendum, 19 December 2026: spare trays in the NVLink domain (DCI-263)

One new source, used only as an anchor for an estimate.

| Source | How read | Date | What it settles |
|---|---|---|---|
| Meta, "The Llama 3 Herd of Models", arXiv 2407.21783 (https://arxiv.org/pdf/2407.21783) | PDF downloaded with curl; text extracted with mutool; section 3.3.4 and Table 5 read | 2026-12-19 | "During a 54-day snapshot period of pre-training, we experienced a total of 466 job interruptions. Of these, 47 were planned ... The remaining 419 were unexpected interruptions"; "trained on up to 16K H100 GPUs"; about 78% of the unexpected interruptions attributed to confirmed or suspected hardware issues; 54 listed under Software Bug |

What it does not settle: anything about Vera Rubin. The tray failure rate in
`app/spares.py` (419 / 54 days / 16,384 GPUs × 4 GPUs, one in 528 days) is
arithmetic on another machine's counts and is labelled an estimate wherever
it is shown. "16K" is read as 16,384. No NVIDIA or Dell figure for tray
failure rate or time to repair was found in the pages this twin has read, and
no wider search was made. The repair times, the checkpoint cost and the
restart time are the twin's.
