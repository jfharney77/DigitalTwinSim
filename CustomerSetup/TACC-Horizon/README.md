# TACC Horizon — Texas Advanced Computing Center, Austin

Open `setup.html` in a browser for the drawing.

The publicly reported facts: Horizon (announced November 2025) is the largest academic
supercomputer in the US — 300 petaflops, 10× TACC's Frontera. Dell builds it from
Integrated Rack Scalable Systems (IRSS): direct-liquid-cooled Dell PowerEdge servers on the
NVIDIA Grace Blackwell platform with Vera CPUs — one million CPU cores and 4,000 NVIDIA
GPUs — interconnected with NVIDIA Quantum-X800 InfiniBand. TACC's Dell lineage runs back
through Stampede3 (PowerEdge XE9640, direct liquid cooling) and Frontera (8,008 PowerEdge
nodes, the previous top academic system).

This is the closest public match to the repo's AI Factory quartet — it exercises three of
the four pillars directly.

Twins referenced by the drawing (frontend ports — start each with its `scripts/start_all.sh`):

| Block | Twin | Port |
|---|---|---|
| IRSS Grace Blackwell racks | `DellPowerEdgeXE9712/` | 5181 |
| Direct liquid cooling plant | `DellIR7000/` | 5182 |
| Quantum-X800 InfiniBand fabric | `DellQuantumX800/` | 5202 |
| The Ethernet fork, for contrast | `DellPowerSwitchSN6000/` | 5185 |
| Management plane (BMCs) | `DellIDRAC/` | 5177 |
| One GPU's work | `GPU/` | 5173 |

## Photos

Fetched by the licensed-image pipeline (`docs/IMAGE_PIPELINE.md`) from `images.json` into
`photos/`; `photos.lock.json` records each source, licence and credit. Captions say what a
photo shows and when, and what it does not show.

- `photos/frontera-aisle-700.webp`: An aisle of Frontera, the Dell system that was TACC's flagship before Horizon, in a photo TACC released in January 2023. It is the predecessor at the same centre, not Horizon.
  Credit: Texas Advanced Computing Center (TACC) · public domain, as stated on its EurekAlert! listing
  Licence: Public domain. Source: <https://www.eurekalert.org/multimedia/972409>

Looked at and not used (recorded under `declined` in `images.json`):

- Declined, File:20250808 144834 TACC main building.jpg (checked 2026-11-30): CC0, but the wrong TACC: the Commons page describes the Taiwan Advanced Composite Center in Taichung. The same goes for the uploader's other three 'TACC' files of 2025-08-08 (sign, main gate, welcome sign).
- Declined, File:TACC Visualization Lab (9807741915).jpg (checked 2026-11-30): CC BY-SA 2.0 and genuinely TACC, but it shows a wall of displays in TACC's visualization lab in 2013, not a machine room and not Horizon. It would stand in for the deployment without showing it.
- Declined, <https://www.eurekalert.org/multimedia/1002271> (checked 2026-11-30): TACC's photo "Scientists tour the data center with TACC's Frontera supercomputer. Credit: TACC." The listing reads "Usage Restrictions: none" and "License: Original content". That is not a public-domain dedication or a Creative Commons licence, so the allow-list has no family for it. The same wording is on TACC's other EurekAlert! listings checked (994141 Frontera, 1057541 TACC supercomputers, 1085032, 1106101 and 1118207 Stampede3, 1126117 Stampede3 and Lonestar6, 1088516 Lonestar6 and Corral). Only listing 972409 says "Public Domain", and that one is used. The owner can ask TACC (communications@tacc.utexas.edu) for a licence statement on the others.
- Declined, <https://tacc.utexas.edu/news/brand-and-media-toolkit/> (checked 2026-11-30): TACC's Brand and Media Toolkit returned HTTP 403 to every fetch, so its terms were not read. Nothing is taken from a source whose terms were not read.

<!-- photos:end -->

Sources:
- https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2025~11~dell-technologies-powers-taccs-new-supercomputer-horizon.htm
- https://investors.delltechnologies.com/news-releases/news-release-details/dell-technologies-powers-taccs-new-supercomputer-horizon
- https://tacc.utexas.edu/news/latest-news/2024/05/13/stampede3-supercomputer-enters-full-production-modernizes-to-meet-computational-needs/
