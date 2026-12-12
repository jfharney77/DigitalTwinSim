# NvidiaMIG — source verification, November 27, 2026

The twin was built from summarised readings of nine NVIDIA pages. On
November 27, 2026 all nine were downloaded with `curl` and read as raw page
text (HTML stripped locally). Two further sources were read to settle the
placement question. No trace number changed.

## Per source

| Source | Outcome | URL read | How read | Claims settled or changed |
|---|---|---|---|---|
| MIG User Guide: introduction | confirmed | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/introduction.html | raw page text | "separate and isolated paths through the entire memory system", "a defined quality of service (QoS) with fault isolation", "up to seven separate GPU Instances" are all verbatim on the page. |
| MIG User Guide: concepts | confirmed | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/concepts.html | raw page text | Memory slice (roughly one eighth, capacity and bandwidth, with controllers and cache), SM slice (roughly one seventh in MIG mode), GPU engine, GPU instance, compute instance. A100-40GB as 8 × 5 GB memory slices and 7 SM slices. MPS limit of 48. |
| MIG User Guide: supported GPUs | confirmed, one addition | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-gpus.html | raw page text | Page still says "Last updated on Nov 04, 2026". Instance maxima and memory sizes in the catalog match. Added to the catalog: H100 96 GB on GH200, and the Thor iGPU with at most two instances. The list also has H20 and H200 NVL, which the catalog does not name. |
| MIG User Guide: supported MIG profiles | confirmed | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/supported-mig-profiles.html | raw page text | The whole H100 80 GB table in `anatomy.PROFILES` matches cell for cell: memory, SM and L2 fractions, copy engines, NVDEC and JPEG counts, instances available (7, 4, 3, 2, 1, 1). `1g.20gb` is listed with 1/4 of the memory and 1/8 of the L2. OFA only on `1g.10gb+me` and `7g.80gb`. B300's smallest profile is `1g.34gb`. |
| MIG User Guide: H100 profile diagram | confirmed (new) | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/_images/h100-profiles-v1.png | image downloaded and read | 19 supported configurations by SM slice. Config 12 is 2 + 2 + 2 + 1, the drawn cut's compute shape. The diagram does not say whether a "1" is `1g.10gb` or `1g.20gb`. |
| MIG User Guide: getting started | corrected | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html | raw page text | Confirmed: commands, no reset and no persistence of the mode on Hopper and later, devices not persistent across reboot, the A100-40GB `-lgipp` listing, 98 SMs on a whole A100. Corrected: the "N/A utilization" note is scoped to Ampere GPUs (A100 or A30), so "per-instance utilization needs DCGM, not nvidia-smi" was too strong for an H100. Corrected: the page does give an H100 SM count (60 SMs and 40,448 MiB for `3g.40gb` on an H100 80GB HBM3), which the catalog said the pages did not give. |
| MIG User Guide: deployment considerations | confirmed | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/deployment-considerations.html | raw page text | No graphics except `+gfx`; no display output; P2P only between instances on the same GPU with R570; no CUDA IPC across GPU instances; MPS on top of MIG with 48 clients scaled; profiling of shared resources not supported. |
| GPU Operator: time-slicing | confirmed, version moved | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html | raw page text | Verbatim: "Unlike Multi-Instance GPU (MIG), there is no memory or fault-isolation between replicas" and "The GPU simply provides an equal share of time to all GPU processes, across all of the pods." The share is per process. Helm example now names v26.7.3 (README said v26.7.2). |
| GPU Operator: MIG | confirmed, new figures used | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html | raw page text | MIG Manager, `nvidia.com/mig.config` label, single and mixed strategies, GPU pods terminated and restarted. The page prints H100 80GB HBM3 node labels: 16 SMs and 9,984 MiB for `1g.10gb`, 32 and 20,096 for `2g.20gb`, 60 and 40,320 for `3g.40gb`. These replace the catalog's and README's "not published" statements. |
| GPU debug guidelines: node triage | confirmed, label added to the copy | https://docs.nvidia.com/deploy/gpu-debug-guidelines/gpu-node-triage.html | raw page text | Xid 95 verbatim: "If MIG is enabled, drain any work on the other GPU instances, wait for all work to complete, and reset GPU(s) reporting the XID ... If MIG is disabled, the node should be rebooted immediately since there is an uncorrectable uncontained ECC error." Xid 94 as the catalog says. Both rows are labelled "(A100 only)"; the catalog and the fault step's standard text now say so. |
| Scaleway: How to use the NVIDIA MIG technology (third party) | confirmed (new, second-hand) | https://web.archive.org/web/20260907082047id_/https://www.scaleway.com/en/docs/gpu/how-to/use-nvidia-mig-technology/ | raw text of an Internet Archive copy; the live page returned 403 | `nvidia-smi mig -lgipp` on an H100 PCIe: profile 19 `{0,1,2,3,4,5,6}:1`, 15 (`1g.20gb`) `{0,2,4,6}:2`, 14 (`2g.20gb`) `{0,2,4}:2`, 9 `{0,4}:4`, 5 `{0}:4`, 0 `{0}:8`. Identical to NVIDIA's A100 listing, so `anatomy.PLACEMENTS` holds on an H100. Its `-lgip` gives 14 / 30 / 46 / 62 / 114 SMs per profile on that H100 PCIe. |
| NVIDIA mig-parted `examples/config.yaml`, GPU Operator `0400_configmap.yaml` | no help | raw.githubusercontent.com | raw text | Checked for a named configuration of three `2g.20gb` plus one `1g.20gb`. Neither file has one. |

## The drawn cut on an H100

Three `2g.20gb` plus one `1g.20gb` rests on three things, none of which is an
NVIDIA page showing that exact command:

1. NVIDIA's H100 table allows three `2g.20gb` and four `1g.20gb`.
2. NVIDIA's H100 diagram lists 2 + 2 + 2 + 1 as a supported configuration.
3. An H100 PCIe's own `-lgipp` output, published by Scaleway, puts `2g.20gb`
   at 0, 2, 4 and `1g.20gb` at 0, 2, 4, 6.

## Sentences no source supports

- **Catalog, `7g.80gb`:** "The pages this twin read do not give the H100's SM
  count in MIG mode." Two of them do, per profile. Rewritten with the figures.
- **README, unpublished list:** "the H100's SM count in MIG mode; usable GiB
  per H100 instance". NVIDIA prints both for `1g.10gb`, `2g.20gb` and
  `3g.40gb`. Narrowed to `1g.20gb` and the whole GPU.
- **Catalog, monitoring:** "Per-instance utilization needs DCGM, not
  nvidia-smi." The guide scopes the nvidia-smi limitation to A100 and A30.
  Rewritten.
- **Catalog and fault step, Xid 95:** the guidance is real and verbatim, but
  NVIDIA labels it "A100 only" and the copy applied it to an H100 without
  saying so. The label is now in the copy and the extension is marked as the
  twin's reading.
- **Anatomy, memory description:** "A process here that asks for more than its
  instance holds gets an out-of-memory error." Not attributed to NVIDIA and
  not found in the pages read. Left as is.

No quotation attributed to NVIDIA was found to be invented. Every quoted
phrase in the copy is on the page it is attributed to.

## Still unverified

- No NVIDIA page prints `nvidia-smi mig -lgipp` for an H100, or creates this
  exact layout.
- SM count and usable memory of `1g.20gb`, and the whole-GPU SM count in MIG
  mode, on an H100 80GB HBM3, in NVIDIA's own pages.
- Whether Xid 94 and 95 handling is documented for Hopper. The Xid catalog
  and A100 memory-error pages were fetched only as index pages.
- NVIDIA's H100 datasheet, MPS documentation and the Blackwell diagrams were
  not opened.

## Checks run

- `backend`: 85 passed.
- `frontend`: `npm run build` succeeded.
- `python -m pytest -q compose` from the repo root: 110 passed (only prose in
  `engine.py` changed; coupling c9's inputs are untouched).
- `python3 scripts/gen_sources.py --check`: no NvidiaMIG entries reported.

## December 5, 2026: the placement planner (DCI-049)

Three guide pages and the H100 diagram were downloaded again with `curl`
(the old URLs now redirect to `.../mig-user-guide/latest/...`; all three
pages still say "Last updated on Nov 04, 2026") and read as raw page text;
the diagram was read as an image.

| Source | Outcome | What it settled |
|---|---|---|
| Supported MIG profiles page | confirmed | The H100 80 GB combinations are given only as the figure "Profiles on H100". There is no enumerated list in text. |
| H100 profile diagram (`_images/h100-profiles-v1.png`) | transcribed | 19 rows, as SM-slice counts left to right, now `anatomy.SUPPORTED`: 7; 4+3; 4+2+1; 4+1+1+1; 3+3; 3+2+1; 3+1+1+1; 2+2+3; 2+1+1+3; 1+1+2+3; 1+1+1+1+3; 2+2+2+1; 2+1+1+2+1; 1+1+2+2+1; 2+1+1+1+1+1; 1+1+2+1+1+1; 1+1+1+1+2+1; 1+1+1+1+1+2; seven 1s. Columns are "GPC Slice #0" to "#6". Rows 5 to 7 draw slice 6 grey. A "1" is not labelled 1g.10gb or 1g.20gb. |
| Getting started, "Instance Geometry" | new, and it limits a claim | "If a mixed geometry of the profiles is specified by the user, then the NVIDIA driver chooses the placement of the various profiles." A100-40GB example 1: `-cgi 19,14,5` then `-lgi` shows 1g at 6:1, 2g at 4:2, 4g at 0:4. Example 2: `-cgi 19,19,14,9` fails with "Insufficient Resources" ("a known issue with the APIs"); `-cgi 9,19,14,19` works, 3g at 4:4, 2g at 2:2, 1g at 0:1 and 1:1. |
| Concepts, "Profile Placement" | confirmed | "As GPU Instances are created and destroyed at different locations, fragmentation can occur, and the physical position of one GPU Instance will play a role in which other GPU Instances can be instantiated next to it." The 4+3 restriction ended with driver R510. |

What follows from it:

- **First-fit is not the driver.** The spec's headline (a 1g then a 4g, the
  4g refused with seven memory slices free) is what a lowest-position-first
  allocator does. NVIDIA's own example shows the driver placing that 1g at
  position 6, where both fit. The UI, the tour beat and the README call
  first-fit a naive allocator and quote the example. No source was found
  saying nvidia-smi or any NVIDIA tool places lowest-first.
- **`PLACEMENTS` was not changed.** NVIDIA still prints no `-lgipp` listing
  for an H100. The diagram neither confirms nor contradicts the listing as
  a whole, because it is drawn in compute slices. One row does not line up:
  config 18 draws a 2g in compute slices 5 and 6, and the A100 listing has
  2g only at memory positions 0, 2 and 4. The mix itself is placeable.
  `test_one_diagram_row_cannot_be_read_left_to_right_as_memory_positions`
  records it.
- **Not established by any source read:** `1g.10gb` and `1g.20gb` on one
  GPU; that part of a diagram row is itself "supported"; that `1g.20gb` may
  stand wherever the diagram draws a "1" (the twin's existing reading, from
  November 27). The planner refuses the first, and the README labels the
  other two as the twin's reading.
- **Not opened:** nvidia-smi's manual page, for whether a placement can be
  given by hand. Nothing in the twin says it can or cannot.

Checks run on December 5, 2026: see the README's test list; `pytest
NvidiaMIG` 176 passed; `npm run build` succeeded.

## December 10, 2026: repartition or wait (DCI-134)

One page was re-read for this item, as page text:
https://docs.nvidia.com/datacenter/tesla/mig-user-guide/getting-started-with-mig.html

| Question | What the page says |
|---|---|
| Placements NVIDIA allows on an H100 | Not on the page. The `nvidia-smi mig -lgipp` listing is printed once, under profiles for "the MIG feature in A100": 1g at `{0..6}:1`, 1g double-memory at `{0,2,4,6}:2`, 2g at `{0,2,4}:2`, 3g at `{0,4}:4`, 4g at `{0}:4`, 7g at `{0}:8`. No H100 listing is shown. |
| Must an instance be idle to be destroyed | Not stated in words on this page. It shows compute instances and then GPU instances destroyed by ID, and says "Once the GPU is in MIG mode, GIs and CIs can be configured dynamically." |
| How long creating or destroying takes | Not on the page. |

What follows for the twin:

- **Placements are unchanged and still not verified by NVIDIA for an H100.**
  Both layouts the option table shows use only starts in `anatomy.PLACEMENTS`
  (4g.40gb at 0; 3g.40gb at 4; 2g.20gb at 0, 2, 4; 1g.20gb at 6), which is
  NVIDIA's A100 listing. The only H100 evidence is still Scaleway's H100
  PCIe output (third party, read on November 27, 2026 from an archive copy;
  not re-read today). Their SM-slice shapes, 4 + 2 + 1 and 2 + 2 + 3, are
  configs 3 and 8 of NVIDIA's H100 diagram.
- **"Only the instances being changed must be idle" is the twin's reading.**
  The concepts page's "When Idle" and the GPU Operator page's "no user
  workloads running on the GPUs being configured" were read on earlier
  dates and not re-read today. The Operator's sentence supports the
  whole-GPU switch; nothing read states the narrower rule in words. The
  panel says so.
- **The 10-minute drain is an estimate** with no source. It is a slider.
- **No trace number changed.** The new figures (568, 562, +78, +72, 322,
  368, 4.13, 5.11, 6.05, 9.14) are computed from the trace's demands by
  `repartition.py` and pinned in `tests/test_repartition.py`.
