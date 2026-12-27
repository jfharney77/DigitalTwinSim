# NvidiaIGX source verification

Pass date: 2026-11-25. Scope: the documents the build listed as unopened,
partly opened or read second-hand. PDFs were downloaded and their text
extracted with `mutool draw -F txt`; pages were fetched directly, or from the
Internet Archive where NVIDIA's live URL returns 404.

| Source | Outcome | Date | URL actually read | Claims settled or changed |
|---|---|---|---|---|
| IGX safety product brief (4473375, FEB26), PDF | confirmed, with additions | 2026-11-25 | https://developer.download.nvidia.com/assets/igx/robotics-product-brief-igx-thor-safety-4473375.pdf | Full text read (3 pages). Confirms: island is "an independent, redundant set of processors with onboard memory" with "its own power rail and clocks"; safety MCU is "located on the carrier board" and works with the SoC "to monitor faults and trigger appropriate safety responses"; "heartbeat mechanism at various layers"; error propagation to FSI and sMCU; RTOS on FSI and sMCU; TÜV Rheinland inspection report. Adds: Edge Safety Link as the interface to safety-related sensors and actuators (FSOE, PROFIsafe, CIP Safety); the ASIL and SIL summary quoted below. No heartbeat period, no stop sequence, no pin. |
| IGX safety product brief, June 2026 revision (5341000, JUN26), PDF | confirmed | 2026-11-25 | https://dam-cdn.nvd.orangelogic.com/AssetLink/h8671i44v6kmax0s36jr0p0178duhvw7.pdf | Not on the build's list; found during this pass. Same ASIL and SIL summary, with "Halos Core for IGX" in place of "IGX SEP". Its diagram labels a "Safety Monitor", a "Safety Decision Engine", safety-related sensors and "SR Final Element(s)" on a safety network; diagram labels only, no sequence. |
| IGX Thor module and board kit datasheet (4845700, FEB26), PDF | confirmed, one correction | 2026-11-25 | https://developer.download.nvidia.com/assets/igx/robotics-datasheet-igx-thor-module-board-kit-nvidia-us-4845700-web.pdf | Confirms SoC, memory, 2x QSFP112 at 200 GbE and 2x 1 GbE, RTX PRO 6000 Max-Q with 96 GB, 243.84 x 198.98 x 31.05 mm, BMC yes, "Functional Safety Island on SoC / Safety MCU on the carrier board", 5,581 FP4-Sparse TFLOPS (2,070 for the T5000). Corrected: power reads "40 W–130 W" and "Up to 300 W for dGPU", so the 300 W is the card's and not the board's total. Corrected in the README: the datasheet has no SIL or ASIL figure. |
| IGX Thor Developer Kit and Developer Kit Mini datasheets, PDF | confirmed | 2026-11-25 | https://developer.download.nvidia.com/assets/igx/robotics-datasheet-igx-thor-developer-kit-nvidia-us-web.pdf and https://developer.download.nvidia.com/assets/igx/robotics-datasheet-igx-thor-developer-kit-mini-nvidia-us-web1.pdf | Not on the build's list. Safety MCU on both kits; BMC on the Developer Kit; 262.70 x 382.70 x 151.20 mm; 5,581 and 2,070 FP4 TFLOPS. Neither names the safety MCU's part. |
| `docs.nvidia.com/igx-orin/` SEP developer guide, "Safety Features" | confirmed from archive; added a documented precedent | 2026-11-25 | https://web.archive.org/web/20240622061623/https://docs.nvidia.com/igx-orin/sep-developer-guide/latest/safety-features.html | The live URL redirects to `docs.nvidia.com/igx/sep-developer-guide/...` and returns 404; no current URL was found. The archived page (last updated May 30, 2024) documents a heartbeat and a stop for the IGX Orin Developer Kit: see "Heartbeat and safe stop" below. Changed the twin's copy from "NVIDIA documents no sequence" to "documents one for Orin, which differs". |
| `docs.nvidia.com/igx-orin/` SEP developer guide, "Software Safety Components" | confirmed from archive | 2026-11-25 | https://web.archive.org/web/20240625125513/https://docs.nvidia.com/igx-orin/sep-developer-guide/latest/software-safety-components.html | Confirms: "SMCU – Safety MCU from Infineon"; FSI and sMCU each run a Vector safety-certified OS; BMC runs Linux 5.15 with a Yocto root file system "to control SMCU (reset/flashing)"; BMC to sMCU by three GPIOs (power on, recovery, reset). Adds: "Whenever FSI receives a critical error ... the FSI-FW asserts the SOC_SAFESTATE GPIO, which informs the SMCU". |
| `docs.nvidia.com/igx-orin/` product specification, "Safety MCU" | confirmed from archive | 2026-11-25 | https://web.archive.org/web/20230607184250/https://docs.nvidia.com/igx-orin/product-specification/latest/safety-mcu.html | Confirms "The Safety MCU directly controls the power and recovery pins of Orin and provides access to the BMC Module". Adds: "Directly controls PSU enable pins", "Always-on", SPI to the module's FSI. Live URL 404; only this June 2023 capture exists. |
| IGX Orin BMC user guide | confirmed | 2026-11-25 | https://docs.nvidia.com/igx/bmc/1.1.1/introduction.html, `.../management/power-management.html`, `.../management/flash-mcu.html` | Live at the new `/igx/bmc/` path. Confirms OpenBMC (distro v2.8, Linux 5.15.50, U-Boot); BMC can reset and power-control the module, update safety MCU firmware (Redfish or `flash_tc39x.py`, so an AURIX TC39x), and has a channel to the safety MCU. The current IGX Thor guide's BMC page points to this same guide and adds nothing about what the Thor reference BMC runs. |
| Holoscan latency-determinism paper | confirmed | 2026-11-25 | https://arxiv.org/abs/2402.04466 (PDF, 12 pages) | Sinha, Dwivedi, Azizian (NVIDIA), "Towards Deterministic End-to-end Latency for Medical AI Systems in NVIDIA Holoscan". Confirms the catalog's one-sentence description. Adds: the design "isolates compute and graphics processing onto separate GPUs" (the division the twin draws) and reduces maximum latency by 21–30% against a single-GPU baseline for up to five endoscopy applications; measured on an x86 workstation with RTX A4000 and A6000 cards, not on IGX. |
| NVIDIA Halos page (the "ASIL D" side of the unreconciled point) | confirmed, wording differs | 2026-11-25 | https://www.nvidia.com/en-us/ai-trust-center/halos/ | See below. The phrase "ASIL D conformant" is not on the page as read; it says "engineered for ISO 26262 ASIL D functional safety". |
| IGX Thor in Safety-Related Systems Application Note; Safety Manual; FMEDA | still unavailable | 2026-11-25 | none | Named in the brief as collateral; not public. A Thor heartbeat period, stop sequence or stop pin, if documented, would be here. |
| NVIDIA forum threads; RidgeRun measurement | still second-hand | 2026-11-25 | none (not re-fetched) | Outside this pass's list; labels unchanged. |

## ASIL B versus ASIL D

Both come from the same three sentences of the safety brief, identical in the
February and June 2026 revisions apart from the software's name:

> Avoidance of systematic failures in hardware. The process with which IGX SoC
> has been developed is compliant with ISO 26262 up to ASIL D and compatible
> up to IEC 61508 SIL 3 / SC 3.
>
> Avoidance of systematic failures in software. The process with which IGX SEP
> has been developed (named "NVIDIA PLC-L3") is compliant with ISO 26262 up to
> ASIL D and compatible up to IEC 61508 SIL 3 / SC 3.
>
> Detection and control of random hardware failures. Thor SoC meets the
> applicable ISO 26262 requirements for random hardware integrity of ASIL B
> and compatible up to IEC 61508 SIL 2 (SIL 3 for Safety Island).

- **ASIL D (and SIL 3 / SC 3)** applies to the development process, hardware
  and software: systematic capability.
- **ASIL B (and SIL 2)** applies to the Thor SoC's random hardware integrity,
  with the Safety Island alone at SIL 3.

Other NVIDIA wording, none of which says which half it means: the Halos page,
"NVIDIA DRIVE AGX Thor for vehicles and NVIDIA IGX Thor for robots provide
safety-capable compute, engineered for ISO 26262 ASIL D functional safety"
and "ASIL D-certified OS software" (the OS claim is about DriveOS); the IGX
Thor developer blog, "complying with ISO 26262 and IEC 61508 while targeting
ASIL D/SC3 and ASIL/SIL 2"; the Halos for Robotics blog, "IEC 61508 SIL 3
capable Safety Island". Before this pass the twin's copy quoted only the SIL
figures; the catalog's island entry now carries the split.

## Heartbeat and safe stop

Nothing for IGX Thor. For the IGX Orin Developer Kit, the archived SEP
developer guide documents the reference firmware:

- Heartbeat: "SMCU will continuously ping Orin in every 3 seconds to get the
  current status of Orin over SPI3", answered by a telemetry client on the
  CPU complex. The same section says the sMCU's callback runs "every 1
  second"; the page does not reconcile the two, and the twin quotes 3 seconds.
- On loss: "SMCU will send PAUSE to FPGA ... if application is not recovered
  within 3 minutes, then SMCU will send STOP command to FPGA". The FPGA is
  the customer's, at address 0x65 on I2C1.
- Hardware faults: "HSI and BPMP failure relayed by FSI to SMCU ... call API
  to send STOP command to FPGA"; the island asserts SOC_SAFESTATE to the sMCU.
- ESTOP: two GPIO pins that power the developer kit off.

Against the twin's chain this differs in who watches (the safety MCU directly,
not the island) and in scale (seconds and minutes, not 30 ms). It agrees on
the point the hero counter tests: no step runs on the AI stack. The twin's
chain stays labelled as its own reading for Thor, and the Orin sequence is
now stated beside it.

## What changed in the twin

| Where | Old | New |
|---|---|---|
| `anatomy.py` power region, Power stat; `catalog.py` discrete-GPU limits | "up to 300 W for a board with a discrete GPU" | 40 to 130 W for the module, up to a further 300 W for the discrete GPU |
| `anatomy.py` AI performance stat; `catalog.py` T7000 | 5,581 from "NVIDIA's post", 5,511 on "its product page" | 5,581 on the datasheet and post (the product page also prints 5581); 5,511 on the developer page |
| `catalog.py` RTX PRO 6000 | "NVIDIA quotes 3,511 FP4 TFLOPS added by this card" | The post says 3,511 and prints the unit as "FP4 TOPS"; it is the datasheet's 5,581 minus 2,070 |
| `anatomy.py` island region and stat; `catalog.py` island entry | SIL 3 capable; SoC up to SIL 2 | Adds onboard memory and own power rail; the systematic (ASIL D, SIL 3 / SC 3) versus random-hardware (ASIL B, SIL 2, island SIL 3) split; core count stated as unpublished |
| `anatomy.py` safety MCU region, heartbeat-stop action; `catalog.py` safety MCU entry; `engine.py` docstring and detect step (standard, technical) | NVIDIA documents a heartbeat mechanism, not a sequence or period | Adds the Orin reference sequence (sMCU polls every 3 s, PAUSE, STOP after 3 min) as the documented precedent; Infineon part named as AURIX |
| `anatomy.py` stop-output region | No published stop circuit | Adds Edge Safety Link as NVIDIA's named interface to actuators, and Orin's STOP/PAUSE/RESUME to an FPGA and ESTOP pins |
| `catalog.py` Holoscan SDK | One sentence on the 2024 paper | Adds its separate-GPU design, the 21 to 30% figure and that it was measured on x86 |
| `anatomy.py` sources | Brief and datasheet labelled unread | Relabelled as read; six sources added |

No number in either ledger, no phase, no link in the dependency graph and no
tour text changed, so `frontend/smoke.json` is unchanged. `leveling.py` is
byte-identical to the shared copy.

## Left unverified

- Any IGX Thor heartbeat period, window, stop sequence or stop pin.
- The safety MCU's part number on the T7000, and what the Thor reference BMC
  runs.
- The island's core count and whether it runs in lockstep.
- The 1 GbE ports: the twin says they are "on a ConnectX-7 adapter"; the
  datasheet lists them under networking without saying what drives them.
- A current NVIDIA URL for the Orin SEP developer guide and product
  specification; the archive captures are from 2023 and 2024.

## Failure scenario `safety-mcu-heartbeat-lost` (added 2026-12-04)

No source was fetched for this pass. Nothing read earlier describes the
safety MCU failing or a stop circuit for IGX Thor. The run permit that the
safety MCU must keep refreshing, its 10 ms period and three-refresh window
are the twin's illustration of de-energise-to-trip practice, which is named
as general machine-safety practice and not attributed to NVIDIA or to a
cited standard. The scenario cites only the safety brief and the archived
IGX Orin safety MCU page.
