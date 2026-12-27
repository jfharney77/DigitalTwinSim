# xAI Colossus — Memphis, Tennessee

Open `setup.html` in a browser for the drawing.

The publicly reported facts: Dell Technologies and Supermicro supplied the GPU servers for
xAI's Colossus supercluster. 100,000 GPUs were brought online in 122 days and doubled to
200,000 within about three more months. Servers are 8-GPU HGX systems, 64 GPUs per
liquid-cooled rack, roughly 1,500 racks at the first build. Every GPU gets a dedicated
400 GbE NIC on an NVIDIA Spectrum-X Ethernet fabric: 8 × 400 GbE is 3.2 Tb/s for the GPUs,
and ~3.6 Tb/s per server once the host's own ninth link is counted (ServeTheHome's figure).
The Dell server model at Colossus has not been published, and the 64-GPU liquid-cooled racks
shown on the public tour were Supermicro's; the XE9680 twin stands for the 8-GPU HGX class,
so that block is tagged inferred, not sourced.
The march toward one million GPUs runs on Dell-built NVIDIA Blackwell (B200/GB200) systems.

Twins referenced by the drawing (frontend ports — start each with its `scripts/start_all.sh`):

| Block | Twin | Port |
|---|---|---|
| 8-GPU HGX servers (first build) | `DellPowerEdgeXE9680/` | 5201 |
| GB200 rack-scale compute (expansion) | `DellPowerEdgeXE9712/` | 5181 |
| One GPU die under a matmul | `GPU/` | 5173 |
| Spectrum-X Ethernet fabric | `DellPowerSwitchSN6000/` | 5185 |
| Liquid cooling loop | `DellIR7000/` | 5182 |
| Training data tier (representative, not reported) | `DellExascale/` | 5184 |

## Photos

No openly licensed photograph of Colossus or of its Memphis site was found; `setup.html` shows only the drawing.

Looked at and not used (recorded under `declined` in `images.json`):

- Declined, <https://www.blackburn.senate.gov/2025/5/jobs%20and%20economy/technology/photo-blackburn-tours-memphis-xai-facilities> (checked 2026-11-30): A US senator's office released a photo of a May 2025 tour of xAI's Memphis facilities. The page names no photographer and states no licence (its footer has only a privacy policy link), so it cannot be shown to be a US-government work. Not fetched.

<!-- photos:end -->

Sources:
- https://www.datacenterdynamics.com/en/news/dell-and-super-micro-computer-to-provide-server-racks-for-xai-supercomputer/
- https://introl.com/blog/xai-memphis-colossus-100000-gpu-supercomputer-infrastructure
- https://www.datacenterfrontier.com/machine-learning/article/55244139/the-colossus-ai-supercomputer-elon-musks-drive-toward-data-center-ai-technology-domination
- https://introl.com/blog/xai-colossus-2-gigawatt-expansion-555k-gpus-january-2026
