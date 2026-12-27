# Source verification — NvidiaQuantumXPhotonics

Pass run on **2026-11-25**. It covers the sources the build could not open
or read only from search excerpts, and the questions the README listed as
unpublished.

How the pages were read: through a fetch tool that returns a summary of
each page with short quotations, not the raw page. Figures below are as
that tool reported them. One direct download attempt was blocked by the
environment, so no PDF of the manual was read.

| Source or question | Outcome | Date | URL actually read | Claims settled or changed |
|---|---|---|---|---|
| NVIDIA XDR switch user manual (Q3400 / Q3450), previously redirect then 404 | **confirmed**, and it **corrected** four statements | 2026-11-25 | `https://networking-docs.nvidia.com/xdrswitcheshw/1.6/introduction` and the `specifications`, `interfaces`, `installation`, `cable-installation`, `initial-power-on`, `fru-replacements`, `liquid-cooling-system`, `troubleshooting`, `accessory-and-replacement-parts`, `thermal-threshold-definitions`, `document-revision-history` pages under the same path. Manual v1.6, last updated November 24, 2026. The old `docs.nvidia.com/networking/display/XDRSwitchesUM/...` and unversioned `networking-docs.nvidia.com/xdrswitcheshw/<page>` URLs return 404. | Confirmed: Q3400-RA is "144 XDR ports over 72 OSFP cages", two ports per cage; Q3450-LD has 144 MPO connectors, no OSFP cages, DC busbar, four coolant ports on two loops, 18 ELS of 8 lasers. Corrected: coolant connector name `UDQ4` → `UQD04`; "no fans" → two fans; laser-module blast radius "worst case" → documented one laser per MPO connector; platform limits line about pluggables on the Ethernet models (see SN6000 row). Added: Q3450-LD maximum 4.3 kW, 40–60 V; Q3400-RA 7,000 W maximum with active cables, 2,900 W typical with passive cables; PG25 at 4.3 l/min; lasers are Class 4. |
| Field-service procedure for the external laser source | **corrected** | 2026-11-25 | `https://networking-docs.nvidia.com/xdrswitcheshw/1.6/els-replacement-procedure-for-q3450-ld-systems` and `.../fru-replacements` | The twin said an ELS "slides out of the front like a transceiver" with the switch running. The manual: the system may stay powered, but the procedure uses an extraction jig, a scope inspection and cleaning of the ELSFP connector on the module and in the cage, and a limit of 30 minutes with the slot empty; the FRU page says "Do not attempt to remove, replace, or service the ELS module yourself" and sends owners to an NVIDIA service representative. Engine step 8, the tour beat, the anatomy `els-bank` region and overview, the catalog `els-swap` option and the Lambda use case were rewritten. `repairAtFaceplate` stays true. |
| Field-service procedure for the optical sub-assembly | **still unavailable** (none exists in the manual) | 2026-11-25 | Same manual, `fru-replacements`, `liquid-cooling-system`, `troubleshooting`, `appendixes` | The manual's replacement sections that apply to the Q3450 cover the ELS and the fans. No page mentions optical engines or sub-assemblies. The liquid-cooling page describes draining the switch for return. The twin's "chassis repair" stays labelled as its own reading; the prose now says what the manual does and does not document. |
| Whether surviving lasers can cover a failed ELS | **still unavailable** | 2026-11-25 | Same manual, `fru-replacements` and the ELS procedure | The manual says each of the 8 "individually controlled" emitters is mapped 1:1 to one MPO connector and carries 4 × 200 Gb/s. It describes no sparing, redundancy or power sharing, and does not say what happens to ports when a module is out. The twin still counts eight ports, now on the manual's mapping, and still says the question is not answered. |
| Per-engine or per-ELS watts | **still unavailable** | 2026-11-25 | Same manual, `specifications`; NVIDIA Technical Blog, Jan 6, 2026, `https://developer.nvidia.com/blog/scaling-power-efficient-ai-factories-with-nvidia-spectrum-x-ethernet-photonics` | Only whole-switch maxima are published. No figure was added. The 9 W and 30 W per interface remain NVIDIA's blog figures and the multiplication by 72 remains the twin's. |
| Q3400-RA's 72 OSFP cages (search excerpts and reseller listings) | **confirmed** | 2026-11-25 | `https://networking-docs.nvidia.com/xdrswitcheshw/1.6/introduction`, `.../cable-installation`, `.../accessory-and-replacement-parts` | "144x 800 Gb/s ports distributed over 72 ... (OSFP) cages"; "Each OSFP cage physically holds two separate ports". The parts page lists a twin-port 1,600 Gb/s OSFP transceiver. `cfPluggableTransceivers = 72` stands. The anatomy source entry lost its "not opened" label and points at the working URL. |
| Data Center Dynamics on Lambda's deployment | **still unavailable** | 2026-11-25 | Not read. `https://www.datacenterdynamics.com/en/news/lambda-deploys-nvidia-photonics-switches-at-qscale-data-center/` returned HTTP 403. Search excerpt only. | Nothing rests on DCD. The November 2026 deployment (more than 10,000 Blackwell Ultra GPUs, Quebec, announced at SC26 on November 16) was read instead in GCN, `https://gcn.com/?p=23342` (Nov 18, 2026), a secondary report, and is cited as GCN's. SDxCentral and HPCwire on the same announcement also returned 403. The "up to 15x reliability" figure in those reports is not used. |
| Shipping status of Spectrum-X Photonics SN6810 / SN6800 | **confirmed as far as it goes**; shipping itself **still unavailable** | 2026-11-25 | `https://networking-docs.nvidia.com/sn6000hw/ordering-information`, `.../sn6000hw/introduction`, `.../sn6000hw/document-revision-history`; StorageReview, Aug 15, 2026 (re-read); `https://blogs.nvidia.com/blog/nvidia-spectrum-six-arrives-in-gigascale-ai-factories/` (July 21, 2026) | StorageReview's "full production" (Aug 15, 2026) re-confirmed; it does not name the SN6810 or SN6800 and gives no ship date. NVIDIA's SN6000 manual (rev 1.4, November 2026) lists SN6810-LD and SN6800-LD ordering numbers and an ELS replacement procedure. NVIDIA's July blog names first deployers of Spectrum-6 generally and does not say which take the co-packaged models. No general-availability notice and no described deployment was found. The twin's status lines now say this with the date. Added from the manual: SN6810-LD is 2U with 128 MMC-16 and one QSFP112; SN6800-LD is 5U with 512 MMC-16, four QSFP112 and 64 ELS. |

## What changed in the twin

| Where | Old | New |
|---|---|---|
| Engine step 1 (technical) | `4 x UDQ4 coolant connections` | `4 x UQD04 coolant connections, two parallel loops, PG25; 40-60 V busbar; 2 fans` |
| Engine step 1 (novice) | "This switch has no fans pushing air across its chips" | liquid carries the chips' heat; two small fans remain |
| Engine step 8, tour beat `a-laser-is-a-faceplate-job`, anatomy, catalog | ELS "slides out ... like a transceiver", "worst case eight ports" | replaced at the faceplate with the system powered, by a tool-and-inspection procedure NVIDIA routes through its service; eight ports on the manual's one-laser-per-connector mapping |
| Engine step 9, tour beat, catalog `osa-chassis-service` | "no source describes a field swap" | the same, plus: the manual's replaceable units for this switch are laser modules and fans, and it documents draining the switch for return |
| Engine step 7, anatomy `busbar`, catalog `busbar-48v`, anatomy stats | Lambda's 3.95 kW against 7.0 kW only | adds NVIDIA's maxima: Q3450-LD 4.3 kW; Q3400-RA 7,000 W with active cables (2,900 W typical with passive cables) |
| Catalog `platform` limits | "none takes a pluggable data transceiver" | none on the 800 Gb/s ports; one QSFP112 cage on the SN6810 and four on the SN6800 |
| Catalog `sn6810`, `sn6800`, `q3450-ld`; anatomy Status stat; Lambda use case | status to August 2026 | status to November 25, 2026, with the Lambda 10,000-GPU report (GCN) and the SN6000 manual's ordering entries |
| Counters footnote (`LightpathCounters.tsx`) | "Ports lost per fault are worst case." | eight per laser module follows the manual; six per sub-assembly is the twin's arithmetic |
| Anatomy sources | manual "not opened; read from search excerpts", dead URL | manual v1.6 at the working URL, plus the FRU and ELS-procedure pages, GCN and the SN6000 manual |

No engine number changed: every counter, the 72, the 8 / 6 / 2 ports, the
watts and the dB figures are as before. Labels, step ids, the signature
step and `frontend/smoke.json` assertions are unchanged, because none of
the asserted strings changed. Two tests were added to
`backend/tests/test_engine.py`.

## Things the manual says that the twin does not resolve

- The Cable Installation page says the Q3450 front panel has "144 MPO
  connectors, where each connector supports two independent 4-lane XDR
  ports", and in the same passage numbers ports up to `sw1p144` at "the
  72nd MPO connector". The Specifications and Interfaces pages say 144
  MPO-12 connectors, and the FRU page gives 800 Gb/s per MPO. The twin
  keeps 144 connectors, one port each, and treats the Cable Installation
  sentence as carried over from the OSFP text.
- Lambda's 7.0 kW "standard switch" equals NVIDIA's listed maximum for the
  Q3400-RA with active cables. Whether Lambda's 3.95 kW is a measurement or
  a rating is not stated; NVIDIA's maximum for the Q3450-LD is 4.3 kW. The
  twin reports all four numbers with their owners and does not recompute
  the 1,538 W "not itemised" figure.
- The Thermal Threshold page gives the Emergency threshold as 125 °C in
  its label and 130 °C in its text. The twin uses neither.

## The ten-times resiliency claim, tested against a stated model (2026-12-10)

DCI-130. The claim is NVIDIA's and has no published baseline. This pass
looked for failure rates to test it with and found none; what it opened is
below. Pages marked "summary" were read through a fetch tool that returns a
summary with quotations, not the raw page.

| Source | How read | What it says | Why it is not a rate for this model |
|---|---|---|---|
| NVIDIA Technical Blog, Aug 18, 2025, `https://developer.nvidia.com/blog/scaling-ai-factories-with-co-packaged-optics-for-better-power-efficiency/` | summary | "a 10x improvement in resiliency by reducing the number of overall optical components that may fail" | No baseline, rate or method. |
| NVIDIA Silicon Photonics product page, `https://www.nvidia.com/en-us/networking/products/silicon-photonics/` | summary | As read on 2026-12-10: "15x higher resiliency over pluggable transceivers", and "10x higher mean time between incidents" in a video blurb | No number, sample or method. The page's figure is 15x, not the blog's 10x; the twin keeps quoting 10x, the figure in the source it cites, and records the difference here. |
| Avago AV02-3650EN, July 9, 2012, `https://docs.broadcom.com/doc/AV02-3650EN` | PDF opened, both pages read | Telcordia SR-332 parts-count prediction for a 1 Gb/s SFP: 127.4 FIT at 40 °C, laser 3.2 FIT of it, 649.5 FIT at 85 °C | A prediction, not field data, for a 2012 one-laser module with no DSP. |
| Broadcom release, Oct 1, 2025, `https://www.broadcom.com/company/news/product-releases/63616` | summary | One million cumulative 400G-equivalent port device-hours without a link flap in Meta's high-temperature lab | Another vendor's switch, link flaps and not part failures, a lab, and no rate. `investors.broadcom.com`'s copy returned 403. |

Not opened: the ECOC 2025 paper Broadcom's release cites, and any OFC
paper on hyperscale transceiver field failures. No field FIT for a
1.6 Tb/s pluggable module, an external laser source or a co-packaged
engine was found.

**Result.** Every rate in `backend/app/constants.py` is therefore an
estimate, and the engine rate's default is 0 FIT, the claim's best case.
On those estimates (`backend/tests/test_availability.py`):

- The pluggable build loses 3.12 port-hours per switch per year and this
  one 0.79 to its laser modules: 3.96 times, with engines that never fail.
- Each FIT of engine failure rate adds 0.454 port-hours a year if a failed
  engine leaves six ports dark for 72 hours and then takes the switch out
  for 2. **The two builds are level at 5.1 FIT per engine**, and at 8.6 if
  the dark wait is 24 hours.
- Ten times is reached at no engine rate. It needs about 989 FIT of
  non-laser failure per pluggable module with perfect engines; with 2,000
  FIT it still needs engines under 1.3 FIT.
- Counting failures and not port-hours (the product page's "mean time
  between incidents"), the best case is 4.89 times; ten needs about 725 FIT
  of pluggable electronics.

**Verdict.** The ten-times claim does not survive as arithmetic on the
published part counts, and it is not refuted either: it is a claim about
the optical engine's failure rate and the pluggable DSP's, and neither is
published. The trace's `resiliency` step, `GET /api/resiliency` and the
use-case panel all say that every rate is an estimate.

One caution about the Avago sheet, since it is the only printed rate read:
its laser is 3.2 FIT of 127.4, so by that method the electronics carry
nearly all of a module's predicted rate. The model's default (8 lasers at
50 FIT against 150 for the rest) leans the other way. Moving weight from
lasers to electronics raises the ceiling ratio, which is why the
pluggable-electronics slider runs to 2,000 FIT.


## NVIDIA's reason for liquid, tested against a ring model (2026-12-19)

DCI-238. NVIDIA's blog of August 26, 2025 speaks of "mitigation of thermal
sensitivity" and "robust thermal control" for its micro-ring modulator and
gives no Q, heater, bias, optical power or lock figure. The model in
`spec_ring_lock.md` therefore uses rings from the literature. What was opened
(PDFs and pages downloaded and read as text) is in `sources.json`.

One thing the manual settles: its Liquid-Cooling System page (v1.6, last
updated December 8, 2026) gives the Q3450-LD a coolant inlet range of 17 to
45 °C. The model's default ring could not follow that whole 28 K span on one
set-up, so either NVIDIA's rings reach further or they are set up at the
supply they get. Neither is published.

**Verdict.** The stated reason is plausible on the model and not proved by
it: liquid's narrower temperature band is what the heaters need, if their
range is the 0 to 8 mW the review calls typical. With a 32 mW heater it is not.
