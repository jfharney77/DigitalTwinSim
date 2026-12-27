# NvidiaGraceCPU: source verification, November 27, 2026

Every source the twin cites was fetched again and read without a summarising
tool wherever the site allowed it. "Raw text" means the HTML was downloaded
with `curl`, tags were stripped by a local script, and the text was searched
directly. "PDF text" means the PDF was downloaded and extracted with
`mutool draw -F txt`. Quotations below are copied from that text.

No trace number changed. Phase order, the unique longest stage (`swap`) and
the signature tour step (`memory-on-the-module`) are unchanged.

## Sources

| Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|
| NVIDIA, Grace CPU Superchip product page | confirmed | https://www.nvidia.com/en-us/data-center/grace-cpu-superchip/ | raw text | "It delivers up to 500 GB/s in only about 16W, approximately one fifth the power of conventional DDR5 memory." "…up to 960GB of LPDDR5X in a single compact module requiring only 500W for the CPU and memory." Memory bandwidth, Superchip column: "Up to 768 GB/s for 960GB", "Up to 1024 GB/s for 240GB, 480GB". "Grace delivers 2x the performance per watt… compared to today's leading servers." L3 114MB (C1) and 228MB (Superchip). C1 "configurable from 140W to 250W". NVLink-C2C "Up to 900 GB/s"; "Up to 8x PCIe Gen 5x16". Quotations in `engine.py` comments were made verbatim; no figure changed. |
| NVIDIA developer blog, Grace CPU Superchip architecture in depth | confirmed | https://developer.nvidia.com/blog/nvidia-grace-cpu-superchip-architecture-in-depth | raw text | Published January 20, 2023. "Compared to an eight-channel DDR5 design, the NVIDIA Grace CPU LPDDR5X memory subsystem provides up to 53% more bandwidth at one-eighth the power per gigabyte per second while being similar in cost." Table: "LPDDR5X with ECC, co-packaged"; "500 W TDP with memory, 12 V supply"; "L3: 234 MB per superchip". The post does not print 117 MB; that is 234 divided by two, and the anatomy now says so. |
| NVIDIA, Grace CPU Superchip datasheet, October 2023 (new) | corrected | https://web.archive.org/web/20251029203700/https://www.amax.com/content/files/2023/12/NVIDIA_Grace_CPU_Superchip_Datasheet.pdf | PDF text, from an Internet Archive capture of a reseller's mirror; PDF metadata gives author "NVIDIA Corporation", created October 2, 2023. No copy on nvidia.com was found | "The co-packaged memory employs a novel provisioning and error-detection technique, which eliminates the need to service or replace failed memory in the field. This offers improved reliability and allows Grace to be deployed in scenarios where serviceability is difficult or costly." This contradicts the premise of the trace's fault and swap steps, which were and remain the twin's reading. The claim is now quoted in the fault and swap steps at all five levels, the tour's swap beat at levels 1, 3 and 5, the anatomy overview, the memory region description, a new anatomy stat, the service catalog entry and the README. Also confirms "500W module (CPU + memory)", L3 234MB, "twice the performance per watt of the latest conventional x86-64 platforms"; table headed "Preliminary Product Specifications". |
| NVIDIA press release, May 21, 2023, Isambard 3 | confirmed | https://nvidianews.nvidia.com/news/nvidia-grace-drives-wave-of-new-energy-efficient-arm-supercomputers | raw text | "384 Arm-based NVIDIA Grace CPU Superchips"; "expected to deliver 6x the performance and energy efficiency of Isambard 2"; "about 2.7 petaflops of FP64 peak performance and consume less than 270 kilowatts of power, ranking it among the world's three greenest non-accelerated supercomputers"; "to be built by Hewlett Packard Enterprise". |
| ServeTheHome, Isambard 3 at ISC 2023 | confirmed | https://www.servethehome.com/nvidia-notches-a-modest-grace-superchip-win-at-isc-2023-arm-hpe/ | raw text | May 22, 2023. "that is around 700W/super chip all-in with networking". |
| Green et al., CUG 2025, evaluation of Isambard 3 (was search-summary only) | corrected | https://cug.org/proceedings/cug2025_proceedings/includes/files/pap139s2-file1.pdf | PDF text | "Isambard 3 consists of 6 racks of 64 XD224 servers each, for a total of 384 nodes"; "Each node's memory consists of 256GB of LP-DDR (240GB useable)"; "a shared L3 cache of 114 MB, giving the two socket Superchip a total of 228MB". The six-racks claim is confirmed first-hand. New: Isambard's nodes carry the 240 GB option, half the trace's 480 GB; the use case now says so and has a "Memory per node" stat. The venue is the Cray User Group proceedings; the README had called it "the ACM paper". |
| NVIDIA press release, March 16, 2026, Vera CPU | confirmed | https://nvidianews.nvidia.com/news/nvidia-launches-vera-cpu-purpose-built-for-agentic-ai | raw text | "88 custom NVIDIA-designed Olympus cores"; "Each core can run two tasks"; "up to 1.2 TB/s of bandwidth — twice the bandwidth and at half the power compared with general-purpose CPUs"; "256 liquid-cooled Vera CPUs"; "both dual and single-socket CPU server configurations"; "NVIDIA Vera is in full production and will be available from partners in the second half of this year." The release does not mention SOCAMM. |
| NVIDIA, Vera CPU product page (new) | corrected | https://www.nvidia.com/en-us/data-center/vera-cpu/ | raw text | "NVIDIA Vera pairs LPDDR5X memory with SOCAMM, detachable, field-replaceable modules that deliver low-power (LP) efficiency with server-class flexibility and upgradable capacity." "With up to 1.5 TB of memory". Vera on SOCAMM is now attributed to NVIDIA; "press coverage reports", "reportedly" and "if that coverage is right" were removed from the trace, tour, anatomy, catalog and use cases. |
| NVIDIA blog, Delivering Vera (new) | corrected | https://blogs.nvidia.com/blog/vera-cpu-delivery/ | raw text | August 27, 2026. Title: "NVIDIA's First CPU Built for Agents Is Shipping Now". "AWS has received its first NVIDIA Vera CPU server and Vera Rubin GPU"; "Previously, Buck delivered Vera CPU systems to Oracle Cloud Infrastructure and three leading AI labs: Anthropic, OpenAI and SpaceXAI." Replaces the search-summary basis for Vera at AWS. |
| NVIDIA and Oracle press release, October 27, 2026 (new) | corrected | https://nvidianews.nvidia.com/news/nvidia-and-oracle-expand-nvidia-vera-rubin-to-multi-gigawatt-scale-and-bring-nvidia-vera-cpu-to-oracle-cloud-infrastructure | raw text | "Oracle and NVIDIA also expanded their AI infrastructure collaboration with the general availability of NVIDIA Vera Rubin NVL72 and NVIDIA Vera CPUs on OCI." Replaces the search-summary basis. The copy now gives the date and names NVIDIA and Oracle. The release says nothing about limited regions or about Oracle being first, so the README's "in limited regions" and the novice step's "the first cloud service offered it" were removed. |
| ServeTheHome, Micron SOCAMM and GB300 (new) | corrected | https://www.servethehome.com/micron-socamm-memory-powers-next-gen-nvidia-grace-gb300-servers/ | raw text | March 24, 2025. "The new SOCAMM memory form factor… is going to be the new memory form factor to give NVIDIA Grace CPUs modular memory"; "Here is the GB300 board. Here we can see the Grace CPUs on the bottom with the Micron SOCAMM memory." Added to the last trace step (standard and technical), the Vera catalog entry and the README: removable memory arrived beside Grace processors on GB300 boards before Vera, so the twin's zero belongs to the Grace CPU Superchip module. |
| Tom's Hardware, March 22, 2023 (new) | confirmed | https://www.tomshardware.com/news/nvidia-ceo-jensen-huang-grace-delay | raw text | "the company's announcement that systems will now ship in the second half of this year represents a delay from its original launch timeline that targeted the first half of 2023"; Huang: "Grace and Grace Hopper are both in production". One half of the basis for "shipping since 2023". |
| Supermicro press release, October 18, 2023 (new) | confirmed | https://ir.supermicro.com/news/news-details/2023/Supermicro-Starts-Shipments-of-NVIDIA-GH200-Grace-Hopper-Superchip-Based-Servers-the-Industrys-First-Family-of-NVIDIA-MGX-Systems/default.aspx | verbatim quotations from a summarising fetch (supermicro.com returned 403 to a direct download) | Dateline "SAN JOSE, Calif., Oct. 18, 2023"; headline "Supermicro Starts Shipments of NVIDIA GH200 Grace Hopper Superchip-Based Servers, the Industry's First Family of NVIDIA MGX Systems"; list item "ARS-121L-DNR – 2 NVIDIA Grace CPU Superchips in each of 2 Nodes, 288 Cores in total". The other half of the basis for "shipping since 2023". The headline names Grace Hopper servers; the release does not say on which date the Grace CPU Superchip models first shipped. |
| Inside Deep Tech, SOCAMM guide | confirmed, with a narrower role | https://www.insidedeeptech.com/socamm-lpddr5x-ai-server-memory-full-guide/ | raw text | Published September 8, 2026. "Soldered LPDDR5X solved Grace-class bandwidth and power. It also locked capacity to the motherboard. When a package fails, or when you need more DRAM next quarter, the board leaves with it." "a bad package is a board event." A third party agreeing with the twin's reading of the service unit; not NVIDIA documentation. It is no longer the basis for Vera on SOCAMM (NVIDIA's own page is). |
| University of Bristol, Isambard 3 goes online | confirmed | https://www.bristol.ac.uk/news/2024/november/gw4-isambard-3.html | raw text | "Press release issued: 4 December 2024… has officially launched this week". Supports the README's "Isambard 3 went online in 2024". Not cited in the app. |
| Tom's Hardware, July 21, 2026, Grace standalone shipments | confirmed (README only) | https://www.tomshardware.com/pc-components/cpus/nvidia-has-shipped-hundreds-of-thousands-of-grace-standalone-servers-gpu-firm-pivots-messaging-as-cpus-take-center-stage-in-agentic-data-centers | raw text | Ian Buck: "shipped... let's put it in the hundreds of thousands of Grace standalone servers." Used in the README's shipping-status paragraph only. |
| Per-DIMM DDR5 power range (2 to 8 W per 64 GB module) | still unavailable | none | search excerpt, from the original build | Not re-opened. It was only a sanity check on the counterfactual's 8 W per DIMM, which is the twin's arithmetic on NVIDIA's ratio and is labelled illustrative. |
| An NVIDIA or server-maker service document for Grace memory faults | still unavailable | searched; supermicro.com refused direct download | search | None found. The service procedure remains the twin's reading. |

## Claims settled, in the order the brief listed them

- **"one-fifth the power of conventional DDR5"**: confirmed verbatim as
  "approximately one fifth the power of conventional DDR5 memory".
- **"one-eighth per GB/s" (2023 post)**: confirmed verbatim.
- **500 W**: confirmed three times ("500 W TDP with memory", "requiring only
  500W for the CPU and memory", "500W module (CPU + memory)"). The 468 + 32
  split remains the twin's subtraction; no source divides the 500 W.
- **1,024 GB/s at 240/480 GB, 768 GB/s at 960 GB**: confirmed verbatim.
- **"2x performance per watt"**: confirmed on the product page and in the
  datasheet ("twice the performance per watt of the latest conventional
  x86-64 platforms").
- **"shipping since 2023"**: no NVIDIA first-shipment date found. Supported by
  NVIDIA's March 2023 schedule (second half of 2023) as reported by Tom's
  Hardware and by Supermicro's October 18, 2023 shipment release. The README
  now states that basis. The phrase is kept.
- **A memory fault means replacing the whole module**: still the twin's
  reading, and NVIDIA's datasheet contradicts its premise (above). Stated
  prominently in the copy.
- **Vera on removable SOCAMM**: now NVIDIA's own product page.
- **Vera at AWS and on Oracle's cloud**: now NVIDIA's blog and the NVIDIA and
  Oracle press release.

## Sentences that no source supports

- "press coverage reports its memory on SOCAMM modules" and its variants
  (trace, tour, anatomy, catalog, use cases). Not wrong, but misattributed:
  the statement is NVIDIA's. Corrected.
- "news reports say the first cloud service offered it in October 2026"
  (last trace step, level 1). No source read says Oracle was first; NVIDIA's
  August blog lists deliveries to several customers. Replaced with the dated
  general-availability statement.
- "general availability on Oracle Cloud Infrastructure from October 27, 2026
  in limited regions" (README). "Limited regions" is in neither NVIDIA's
  release nor anything else read. Removed.
- "its 2023 architecture post said 117 MB" (processor region description).
  The post prints 234 MB per Superchip; 117 is a division. Reworded.
- "an uncorrectable one means a memory device has to be replaced" and "A
  device that produces uncorrectable errors has to come out" (fault step).
  Written as fact; no source says it of Grace, and NVIDIA's datasheet says
  failed memory needs no field service. Reworded as the operator's decision
  in an illustrative case, with the datasheet quoted beside it.
- "The ACM paper evaluating Isambard 3" (README). The paper read is in the
  Cray User Group 2025 proceedings. Corrected.
- "a DIMM is swapped without tools in about 20 minutes" (swap step, level
  3). The time is labelled illustrative; "without tools" is general practice
  for DIMMs and has no cited source. Left in place.

No sentence presented in quotation marks as NVIDIA's was found to be
invented. Two were close paraphrases set in quotation marks in `engine.py`
comments ("up to 500 GB/s in about 16 W", "one-fifth the power of
conventional DDR5") and are now verbatim.

## What a neighbour should know

`CustomerSetup/Isambard-3/` quotes this twin's 600 W, 480 GB, 33 nodes and
20,000 W as the twin's own figures. None of the four changed. The paper now
read first-hand shows Isambard 3's real nodes carry 256 GB (240 GB usable),
not 480 GB, so that page should not let the twin's 480 GB be taken for
Isambard's.

## Trace decision, 5 December 2026

DCI-020 asked for a verdict on each trace its own sources undercut. This
twin's row, also in [`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md)
and, in machine-readable form, in [`trace_decision.json`](trace_decision.json):

| Twin | Verdict | Source | Date | Who decided |
|---|---|---|---|---|
| `NvidiaGraceCPU` | **Relabel.** The memory fault and the whole-module swap stay in the trace as the twin's what-if against NVIDIA's claim, and the page says so above the fold | NVIDIA Grace CPU Superchip datasheet, October 2023 (archived reseller mirror, URL in the table above) | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

The datasheet was downloaded again with `curl` on 2026-12-05 and its text
extracted with `mutool draw -F txt`. The sentence is unchanged: "The
co-packaged memory employs a novel provisioning and error-detection
technique, which eliminates the need to service or replace failed memory in
the field. This offers improved reliability and allows Grace to be deployed
in scenarios where serviceability is difficult or costly." NVIDIA's product
page was fetched the same day; "in only about 16W, approximately one fifth
the power of conventional DDR5 memory" and "requiring only 500W for the CPU
and memory" are still there.

Why relabel and not rebuild: there is no sourced figure to rebuild on. NVIDIA
says the repair is not needed and describes no case where it is, so the swap
can only be the twin's reasoning from the layout.

No trace number moved. `tests/test_scenarios.py` pins a digest of every
field of the happy path except the prose `description`, and it equals the
digest computed on 2026-12-05 from the engine committed at HEAD before this
change. The full digests (prose included, five levels) were retaken because
step 0's description gained the caveat; that is the only prose in the trace
that changed.

What changed:

- `GET /api/watts` carries four new optional fields: `premiseTitle`,
  `premise` and `heroCaption` (levels 1, 3 and 5) and `premiseSource`. The
  trace page prints the premise under the introduction, above the map, and
  the caption directly under the DIMM-slots hero counter. Neither is behind
  an InfoDot.
- The first trace step served (step 0, "An empty rack with a power
  budget") ends, at all five levels, by saying the later fault and swap are
  the twin's what-if and that NVIDIA's datasheet claims no field memory
  service.
- The first tour beat (`a-rack-and-a-budget`) now warns, at levels 1, 3 and
  5, that the fault and swap near the end are a what-if and that NVIDIA's
  datasheet says no field memory service is needed. Its duration went from
  28 to 40 seconds for the longer script.
- The happy-path entry in `GET /api/scenarios` names the what-if in its
  summary and basis and cites the datasheet.
- The timeline's note on the longest stage says the swap is the twin's
  what-if.
- `tests/test_trace_decision.py` reads `trace_decision.json` and asserts the
  default trace's headline figures, that the caveat is served with the trace
  and the first tour beat at every level, and that the standard premise
  quotes NVIDIA verbatim.
- `frontend/smoke.json` asserts the premise, the caption and step 0's
  caveat are visible on the trace page.

Whether the twin's other claims stand: `memory-on-the-module` (co-packaged
LPDDR5X, no slots, 2 x 16 W) rests on NVIDIA's page and datasheet and holds.
33 against 27 nodes is the twin's arithmetic on NVIDIA's one-fifth ratio
inside an illustrative 20,000 W budget with an illustrative 100 W for the
rest of the node, and was already labelled so. The half of the one-line
description that says a memory fault "costs the whole module" is the
what-if; the catalog line in `components.json` still states it as fact.
