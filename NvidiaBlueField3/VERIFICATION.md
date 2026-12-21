# NvidiaBlueField3 — source verification, 2026-11-27

Every source below was fetched on 2026-11-27 with `curl` and read as raw text
(HTML stripped locally, PDFs through `mutool draw -F txt`). No summarising
fetch was used for any claim. Web search was used only to find URLs; anything
known only from a search summary is listed as such.

## Sources

| Source | Outcome | URL actually read | How read | What it settled or changed |
|---|---|---|---|---|
| BlueField-3 Networking Platform datasheet, July 2025 edition | **corrected** (new source) | `resources.nvidia.com/en-us-accelerated-networking-resource-library/datasheet-nvidia-bluefield`, PDF at `dam-cdn.nvd.orangelogic.com/AssetLink/tlf6ud477c3bc846ci7m252l3x3a2yrh.pdf` | PDF text | The edition NVIDIA's product page links today. 32 GB on-board DDR5 (twin said 16 GB), 1 or 2 ports (twin said 1, 2 or 4), 128 GB on-board SSD, integrated BMC, "Secure boot with hardware root-of-trust" (twin's technical overview said "PKA root-of-trust"). No M.2/U.2 options. Confirms 16 A78 cores, 32 lanes PCIe Gen 5, 1 GbE OOB, 16-core/256-thread datapath accelerator, ASAP2, VXLAN/GENEVE/NVGRE, connection tracking, IPsec/TLS/MACsec, SNAP NVMe and Virtio-blk. |
| BlueField-3 DPU datasheet, April 2021 launch edition | confirmed as read, **superseded** | `www.nvidia.com/content/dam/en-zz/Solutions/Data-Center/documents/datasheet-nvidia-bluefield-3-dpu.pdf` | PDF text | The twin's original source, dated APR21. It does say 16GB, "1, 2, 4 ports", M.2/U.2 options and PKA root-of-trust. The twin was a datasheet edition behind. |
| BlueField-3 Networking Platform User Guide, ordering part numbers | **corrected** (new source) | `networking-docs.nvidia.com/bf3dpu` (page updated 24 November 2026) | raw text | Every DPU model (B3240, B3220): 16 Arm cores, 32GB, 2 ports, integrated BMC. Every SuperNIC model: 8 Arm cores, 16GB. So 16 GB belongs to SuperNICs, not to the 16-core DPU in the trace. |
| BlueField Modes of Operation, DOCA 3.6.0 | confirmed, and **corrected** on two points | `networking-docs.nvidia.com/doca/sdk/bluefield+modes+of+operation` (redirects to `/doca/archive/3-6-0/bluefield-modes-of-operation`; page updated 16 November 2026) | raw text | Confirmed: three modes; DPU SKUs default DPU mode, SuperNIC SKUs default NIC mode; Zero Trust "a specialized variation of DPU Mode"; the five individually restrictable operations; `mlxprivhost ... r --disable_rshim --disable_tracer --disable_counter_rd --disable_port_owner` on the Arm OS command line; BlueField-3 Arm cores inactive in NIC mode; NIC mode "reduces power consumption"; Zero Trust to NIC "Not supported". New: the table lists NIC mode and DPU mode as "Host-trusted"; in DPU mode the host administrator can "update the firmware, change the mode of operation on BlueField"; DPU to NIC from the external host command line is available by default; DPU to Zero Trust from the external host is "Always blocked". Settled the reset question: "For the configuration to take effect, Arm and NIC components must undergo a reset. Power cycle is recommended." Corrected: the dpu-os region said the Arm side was "the only place" the privilege level can be set; the page also gives a Redfish PATCH to the DPU's BMC. |
| mlxprivhost manual, NVIDIA Firmware Tools | confirmed (new source) | `networking-docs.nvidia.com/mftswum/4.38.0/mlxprivhost-nic-configuration-by-the-host-restriction-tool-zero-trust-mode` (updated 8 November 2026) and the 4.36.0 page | raw text | Exact list of what restricted mode blocks through the tool: four flags, `--disable_rshim` ("power cycle is required to apply changes"), `--disable_tracer`, `--disable_counter_rd` ("Physical port counters"), `--disable_port_owner` (each "requires FW reset to be applied"). No flag for firmware flashing. "Restrict configuration takes effect immediately, but disabling/enabling RShim requires power cycle". Query output shows an unrestricted host as `PRIVILEGED` with all four flags `FALSE`. |
| DPF Zero Trust guide | confirmed; **version moved** 26.4.1 → 26.8.0 | `networking-docs.nvidia.com/dpf/26.8.0/dpf-zero-trust` and `.../dpf/26.4.1/dpf-zero-trust` | raw text | Both versions carry the same six bullets: host "an untrusted entity towards the data center network"; DPUs "managed through their Baseboard Management Controller (BMC) via Redfish protocol"; management traffic over the OOB network "for secure isolation"; "The host sees the DPU as a standard NIC with no access to the internal DPU management plane". Corrected: the catalog's "isolated from the host and from production traffic" is not in the page. |
| Security bulletin 5815, July 2026 | confirmed | `raw.githubusercontent.com/NVIDIA/product-security/main/2026/5815/5815.md` (NVIDIA's own repository, the reference in the CVE record) | raw markdown | CVE-2026-65094, description verbatim, CWE-123, CVSS 3.1 9.0 CRITICAL, vector AV:A/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H. Affected products VIRTIO-Net GA / LTS25 / LTS24 / LTS23 on Bluefield-3; updated versions 25.10.6, 25.10.2, 24.10.50, 23.10.23 "or newer". Dated 2026-07-28. Revision 2.0.0: "CVE-2025-33209 has been withdrawn and replaced by CVE-2026-65094" (added to the catalog). Corrected: two passages said "in NVIDIA's words" over a paraphrase; they now carry NVIDIA's wording. |
| The same bulletin on NVIDIA's support site | **still unavailable** | `nvidia.custhelp.com/app/answers/detail/a_id/5815` | HTTP 403 to a raw fetch | Nothing. Kept as a citation because it is the bulletin's home; content read from GitHub. |
| CVE record | confirmed | `cveawg.mitre.org/api/cve/CVE-2026-65094` and `services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-65094` | raw JSON | The identifier exists, assigner NVIDIA, reserved 2026-07-21, record published 2026-11-20, NVD status "Awaiting Analysis". Description, score and affected versions match the bulletin. |
| BlueField-3 press release, 12 April 2021 | confirmed | `nvidianews.nvidia.com/news/nvidia-extends-data-center-infrastructure-processing-roadmap-with-bluefield-3` | raw text | "One BlueField-3 DPU delivers the equivalent data center services of up to 300 CPU cores, freeing up valuable CPU cycles to run business-critical applications." The twin's wording matches. |
| BlueField-4 blog, 28 October 2025 | confirmed | `blogs.nvidia.com/blog/bluefield-4-ai-factory/` | raw text | "combines an NVIDIA Grace CPU and NVIDIA ConnectX-9 networking to deliver 6x the compute power"; 800Gb/s; "NVIDIA BlueField-4 is expected to launch in early availability as part of NVIDIA Vera Rubin platforms in 2026." |
| BlueField-4 DPU datasheet, June 2026 | **corrected** (new source) | `resources.nvidia.com/en-us-accelerated-networking-resource-library/bluefield-4-dpu-datasheet`, PDF at `dam-cdn.nvd.orangelogic.com/AssetLink/whs8mhb340t412js4612g3356607hapf.pdf` | PDF text | The twin said no datasheet was found. There is one, dated JUN26: Grace CPU with 64 Arm Neoverse V2 cores, up to 128 GB LPDDR5x, PCIe Gen6 x16, 800 Gb/s, integrated DPU BMC, 1GbE OOB, ASTRA. "Trade reporting gave a 64-core Arm processor" replaced by NVIDIA's own figure. |
| Vera Rubin release, 31 May 2026 | confirmed (new source) | `nvidianews.nvidia.com/news/vera-rubin-full-production-agentic-ai-factory` | raw text | "The NVIDIA Vera Rubin platform also integrates NVIDIA BlueField-4 DPUs"; "Production shipments of Vera Rubin are set to begin starting this fall." No BlueField-4 general-availability statement. |
| ServeTheHome, 28 October 2025 | confirmed | `www.servethehome.com/nvidia-bluefield-4-with-64-arm-cores-and-800g-networking-announced-for-2026/` | raw text | Reports the 64-core Grace CPU. No claim rests on it any more. |

## What changed in the twin

| Claim | Before | After |
|---|---|---|
| DPU on-board memory | 16 GB (2021 datasheet) | 32 GB (July 2025 datasheet, user guide); 16 GB named as the 2021 figure and as what SuperNICs carry |
| Network ports | 1, 2 or 4 | 1 or 2 |
| M.2 / U.2 option | "the datasheet lists" | labelled as the 2021 edition only; current edition lists 128 GB on-board SSD |
| Does the restriction need a reset? | "the twin does not say" | stated at all five levels of the lockdown step, in the tour, the catalog and the mode table: reset required, power cycle recommended (RShim: power cycle). The restart is not a trace step. |
| Host privileges in plain DPU mode | "inferred" | rests on NVIDIA's "Host-trusted" label, the DPU-mode paragraph and the mlxprivhost query output; still no per-capability table, and the copy says so |
| DPU-mode row basis | five channels only | adds the documented host-side switch to NIC mode (not counted among the six attempts) |
| DPF version | 26.4.1 | 26.8.0 current; same text |
| BlueField-4 | "no datasheet found"; "trade reporting gave a 64-core Arm processor" | NVIDIA datasheet June 2026: 64 Neoverse V2 cores, up to 128 GB, PCIe Gen 6; still no general-availability notice as a card (checked 2026-11-27) |
| Catalog option id | `dpu-memory-16` | `dpu-memory-32` (not referenced by any use case) |

No trace number changed. Phase order, the 13 steps, every counter, the mode
table (0,0,0) / (0,3,2) / (5,4,2), the unique longest stage and the signature
tour step `host-owned-policy-holds` are as they were. Tests: 93 → 96.

## Sentences found that no source supports

- **Catalog, DPU management controller:** management traffic "isolated from
  the host and from production traffic". NVIDIA's page says only "for secure
  isolation". Replaced with the quoted phrase.
- **Catalog and limits step:** "in NVIDIA's words, a VM user may cause a
  write-what-where condition by crafted message, which may lead to code
  execution within the Virtio-Net scope". A close paraphrase presented as a
  quotation. Replaced with the bulletin's wording.
- **Anatomy, dpu-os region:** the Arm side is "the only place the card's
  privilege level can be set". NVIDIA's page also gives a Redfish request to
  the DPU's BMC. Rewritten.
- **Catalog, BlueField-4:** "no datasheet were found". False on the day it was
  written: the datasheet is dated June 2026.
- **Overview, technical level:** "PKA root-of-trust secure boot". True of the
  2021 datasheet, not of the current one. Rewritten.
- **Aftermath step, standard level:** "Dell offers BlueField-3 DPUs in servers
  such as the one in the DellPowerEdgeXE9680 twin". No Dell source was opened
  by either pass; it rests on the sibling twin's catalog. Left in place and
  listed in the README as unverified.
- **dpuboot step and dpu-bmc region:** that the DPU's controller "comes up on
  standby power" with the host off, and that it "can install the card's
  operating system and restart the Arm cores without any help from the host".
  The sources read establish an integrated BMC, Redfish management over the
  OOB port and (DPF) provisioning through the BMC; none of them states the
  standby-power behaviour or BMC-driven OS install in those words. Left in
  place as the twin's reading; NVIDIA's BlueField BMC documentation was not
  opened.
- **firstpacket step:** "This first-packet-to-software, rest-in-hardware
  pattern is what NVIDIA calls ASAP2." The modes page describes the slow path
  and fast path without that name; the datasheet lists ASAP2 as "Accelerated
  Switch and Packet Processing for SDN and VNF acceleration" without
  describing the pattern. The link between the two is the twin's. Left in
  place.

## Still unverified

- BlueField-4 general availability as a card. NVIDIA's last statement read is
  the 31 May 2026 release (Vera Rubin shipments "set to begin starting this
  fall"). A search summary mentioned a GCN article reporting systems shipping
  in July 2026; it was not opened.
- Whether DOCA 3.6.0 is the newest DOCA documentation. It is the newest in the
  version menu of the page read, and the `sdk` URL redirects to it.
- How firmware flashing from the host is restricted individually (listed by
  the modes page, no mlxprivhost flag).
- The Redfish route to Zero Trust: NVIDIA's summary table says "Roadmap", its
  command section gives the request.
- Whether BlueField-4's operating modes match BlueField-3's.
- The per-attempt outcomes in NIC mode, and the split of the five channels
  into three "changes" and two "reads": the twin's reading.
- Dell's BlueField advisories and Dell's XE9680 BlueField-3 option: not opened.

## Trace decision, 5 December 2026 (DCI-020)

Decision table: [`../docs/NVIDIA_TRACE_DECISIONS.md`](../docs/NVIDIA_TRACE_DECISIONS.md).
The machine-read record is `trace_decision.json`, and
`backend/tests/test_trace_decision.py` holds the default trace to it.

| Twin | Verdict | Source | Date | Decided by |
|---|---|---|---|---|
| NvidiaBlueField3 | Rebuild (draw the missing beat) | NVIDIA, BlueField Modes of Operation, DOCA 3.6.0, `networking-docs.nvidia.com/doca/sdk/bluefield+modes+of+operation`: "For the configuration to take effect, Arm and NIC components must undergo a reset. Power cycle is recommended." | 2026-12-05 | DCI-020's suggested verdict, carried out by agent `settle`; awaiting the owner's confirmation |

Sources re-read on 2026-12-05, with `curl`, tags stripped locally, read as raw
text:

- The modes page (still DOCA 3.6.0, still "Last updated: November 16, 2026").
  The sentence above is under "Changing Mode". The Arm OS command line row for
  DPU Mode to DPU Mode with Zero Trust is still
  `mlxprivhost -d /dev/mst/<device> r --disable_rshim --disable_tracer --disable_counter_rd --disable_port_owner`,
  and from the external host the same change is still "N/A". The page does not
  say who issues the reset, by what means, or how long it takes.
- The mlxprivhost manual, MFT 4.38.0: "Restrict configuration takes effect
  immediately, but disabling/enabling RShim requires power cycle";
  `--disable_rshim` "(power cycle is required to apply changes)"; the tracer,
  counter and port-owner flags each "(requires FW reset to be applied)".

What changed in the twin:

| Item | Before | After |
|---|---|---|
| Steps in the default trace | 13 | 14 |
| The restart after the restriction | stated in prose, not drawn | step 4, phase `lockdown`, "The card is power cycled, and only then is the restriction in force" |
| Step indices | 0 to 12 | old N is new N for N ≤ 3, new N + 1 for N ≥ 4 |
| Step at which `dpuMode` becomes `zero-trust` | 3 (the command) | 4 (the power cycle) |
| Step 3 label | "The operator takes the host's privileges away" | "The operator sets Zero Trust mode from the card's own side" |
| Unique longest stage | step 2, the DPU's boot, 180,000 ms, `cycleCost` 6 | step 4, the power cycle, 240,000 ms, `cycleCost` 7 |
| `elapsedMs`, every step from the old step 4 on | e.g. 555,002 at the end | plus 240,000 (795,002 at the end) |
| Tour cursors | 0, 2, 3, 4, 5, 7, 8, 11, 12 | 0, 2, 4, 5, 6, 8, 9, 12, 13 |
| Tour beat for the longest stage | `the-dpu-boots-first` | `the-host-loses-its-privileges`, now paused on the power cycle |
| Failure scenario `left-in-dpu-mode` | 13 steps, 7 rewritten | 14 steps, 8 rewritten; the new one says no power cycle follows because nothing was set |
| Happy-path digest | `7962cb81…2d95cb` | `tests/test_scenarios.py::HEALTHY_SHA256`, re-pinned on purpose |

Unchanged: every counter at every surviving step (checked field by field
against the previous engine: the only non-prose difference on an old step is
`dpuMode` on step 3), phase names and order, the mode table (0,0,0) /
(0,3,2) / (5,4,2), the packet ledger, the signature step id
`host-owned-policy-holds` and its claim, `leveling.py`.

The twin's own, labelled so in the copy: the 240 s (the twin's 60 s of
standby and 180 s of boot, repeated, computed in the engine from those two
constants); the operator issuing the power cycle out of band with the host
off; and keeping `dpuMode` at `dpu` until the power cycle although the manual
says the restrict level itself is immediate (the four flags, which are the
channels the attempts test, are not).

Still unverified: how long a BlueField-3 power cycle takes; whether a
firmware reset without a power cycle would be shorter (it would leave RShim
open, per the manual); who can issue the power cycle on a server whose host
is off (NVIDIA's BlueField BMC documentation was not opened).

Checks run: see the DCI-020 report. `python3 -m pytest -q -p no:cacheprovider NvidiaBlueField3`: 128 passed.

## Slow-path planner (TI-065), 2026-12-12

- Read: NVIDIA, "Virtual Switch on BlueField" (PDF,
  `docs.nvidia.com/doca/sdk/virtual-switch-on-bluefield.pdf`, text extracted
  locally). Connection Tracking Offload: "traffic of established connections
  bypasses the kernel and goes directly to hardware" and "only established
  connections can be offloaded. TCP should have already finished the
  handshake, UDP should have gotten the reply."
- Not found: a BlueField-3 new-connections-per-second or rule-insertion rate.
  Two web searches, the OVS-DOCA hardware acceleration page (3.6.1) and the
  OVS-DOCA troubleshooting page were tried. A third-party slide deck with a
  flow-programming rate appeared in a search summary; it was not opened and
  is not used. The 20 µs per new flow stays the twin's estimate.

## The data path in host cores (DCI-400), 2026-12-17

- Read: Robin Jarry (Red Hat), "OvS DPDK Conntrack Benchmarking", 28
  September 2022 (`people.redhat.com/~rjarry/posts/conntrack-benchmarking/`,
  raw HTML, tags stripped locally). Xeon Gold 5118 at 2.30 GHz, Intel X710,
  one PMD core, one queue per port. OVS 3.0.0, long-lived connections: 1.8 M
  packets/s with the conntrack flows, 4.2 M with `action=normal` (2.17.2: 1.4 M
  and 4.7 M). Short-lived connections with conntrack: 334.9 K packets/s. The
  author says the numbers "should be taken with a grain of salt". No overlay
  encapsulation in any run.
- Read: Intel, "DPDK v25.11 Intel Cryptodev Performance Report", test date
  March 2026 (`fast.dpdk.org/doc/perf/DPDK_25_11_Intel_crypto_performance_report.pdf`,
  text extracted locally with mutool). Test Case 3, AESNI-MB PMD, 1C1T, Intel
  IPsec-mb 2.0.1, Xeon Platinum 8468H. AES-GCM-128 in Gb/s by buffer size:
  64 B 13.65, 256 B 34.94, 512 B 51.74, 1,024 B 64.11, 1,500 B 73.26, 2,048 B
  82.00, 4,096 B 91.27, IMIX 39.02. The IMIX command line is buffers of 64,
  590 and 1,514 bytes at 28:16:4, which is 7:4:1. AES-GCM-256 at the same
  sizes: 12.37, 58.59 at 1,500 B, 34.60 at IMIX.
- Read: Mellanox, "ASAP2" solution brief, 2019
  (`network.nvidia.com/files/doc-2020/sb-asap2.pdf`, text extracted locally).
  ASAP2 is supported "in ConnectX-5 NICs along with BlueField SmartNICs";
  33 M packets/s for one flow and "about 18 mpps with 60,000 flows performing
  VXLAN encap/decap", "three to ten times higher than DPDK-accelerated OVS".
  It gives no core count for the software side, so no per-core rate is taken
  from it.
- Re-read: NVIDIA's 12 April 2021 announcement. "One BlueField-3 DPU delivers
  the equivalent data center services of up to 300 CPU cores" is still there.
  It names no traffic, services or processor.
- Read, not used for any figure: Tu et al., "Revisiting the Open vSwitch
  Dataplane Ten Years Later", SIGCOMM 2021 (PDF from conferences.sigcomm.org):
  its per-core numbers are for forwarding without tunnels or connection
  tracking (7.1 M packets/s, one flow, AF_XDP, estimated), and its DPDK
  figures are in charts. Red Hat's blog on offloading to BlueField-2: host
  CPU use fell 70% on a 25 Gb/s Geneve link, figures in images.
- Not found: a measured per-core rate for a software switch doing overlay
  encapsulation and connection tracking together. Two web searches; the
  developers.redhat.com copy of the conntrack article returned 403 and the
  2016 Mellanox blog the brief links is gone (the Wayback copy did not load).
  The 3 M packets/s default stays the twin's estimate.
- Not checked: whether a BlueField-3's pipeline itself reaches 595.2 M
  packets/s of 64-byte frames with all three tasks on.
- Arithmetic recomputed: 400 Gb/s is 32,509,753 / 130,947,185 / 595,238,095
  packets/s at 1,518 B / the 7:4:1 mix (mean 361.83 B) / 64 B. The catalogue
  item's packet rates and switching cores agree; its encryption cores do not
  (see the README).

