# Isambard 3 — University of Bristol and GW4, Bristol

Open `setup.html` in a browser for the drawing.

**This is not a Dell deployment.** Hewlett Packard Enterprise built Isambard 3, and no
source reports Dell hardware in it. The page is in this section because the repo's
`NvidiaGraceCPU/` twin cites Isambard 3 as its use case; it is the first setup anchored on
an NVIDIA twin. The three Dell twins it links are stand-ins for the idea behind an HPE
part. They carry the `representative` basis tag and are drawn dashed.

The publicly reported facts. From the operators' Cray User Group 2025 paper: six racks of
64 air-cooled HPE Cray XD224 servers, 384 nodes, one NVIDIA Grace CPU Superchip per node
(two 72-core Arm Neoverse V2 processors, 144 cores), 55,296 cores in total, 256 GB of LPDDR
per node (240 GB usable), two 1.92 TB M.2 drives per node, HPE Slingshot 11 at 200 Gb/s in
a Dragonfly topology with one Cassini network card per node, a 2 PiB Cray ClusterStor E1000
Lustre file system, an air-cooled modular datacentre in Bristol (direct liquid cooling was
added to it for Isambard-AI phase 1), a Multi-Architecture Comparison System of small Intel
and AMD partitions, and service from January 2025. From the University of Bristol: a
£10 million UK Research and Innovation award to the GW4 universities (Bath, Bristol,
Cardiff, Exeter) with HPE, NVIDIA and Arm, and a site at the National Composites Centre on
the Bristol and Bath Science Park. From NVIDIA's May 2023 announcement, as expectations at
the time: under 270 kW, about 2.7 petaflops of peak double-precision performance, and six
times the performance and energy efficiency of Isambard 2.

Illustrative, not sourced: block positions, link lines, four nodes drawn per rack, the
roughly 700 W per node (270 kW divided by 384), and every figure quoted from a twin (the
Grace twin's 600 W node, 480 GB module, 33-node rack and 20,000 W budget are its own).

Not used: a 2023 Next Platform preview described a planned 32-node Grace Hopper partition,
a 400 kW envelope and rear-door liquid cooling. Those were plans, the 2025 paper does not
confirm them, and the page leaves them out. No TOP500 entry for Isambard 3 was found.

Twins referenced by the drawing (frontend ports — start each with its `scripts/start_all.sh`):

| Block | Twin | Port | Basis |
|---|---|---|---|
| Grace CPU Superchip nodes | `NvidiaGraceCPU/` | 5275 | sourced |
| HPE Slingshot 11 interconnect | `DellPowerSwitchSN6000/` | 5185 | representative |
| Cray ClusterStor E1000 (Lustre) | `DellExascale/` | 5184 | representative |
| Air cooling, node and datacentre | `DellPowerEdgeR760Thermal/` | 5203 | representative |

## Photos

Fetched by the licensed-image pipeline (`docs/IMAGE_PIPELINE.md`) from `images.json` into
`photos/`; `photos.lock.json` records each source, licence and credit. Captions say what a
photo shows and when, and what it does not show.

- `photos/national-composites-centre-2017-1600.webp`: The National Composites Centre on the Bristol and Bath Science Park, in April 2017. Isambard 3's modular data centre was put on this site years later and is not in the picture.
  Credit: Rwendland · CC BY-SA 4.0 · Wikimedia Commons
  Licence: CC BY-SA 4.0. Source: <https://commons.wikimedia.org/wiki/File:National_Composites_Centre,_from_north-east.jpg>

Looked at and not used (recorded under `declined` in `images.json`):

- Declined, <https://bristol.ac.uk/news/2024/november/gw4-isambard-3.html> (checked 2026-11-30): The University of Bristol's photo "Isambard 3 Data Centre" ("Image credit: Christy Nunns") is the real machine room, but the page footer reads "Copyright © 2026 University of Bristol. All rights reserved." and states no reuse licence. Needs the university's permission.

<!-- photos:end -->

Sources:
- https://cug.org/proceedings/cug2025_proceedings/includes/files/pap139s2-file1.pdf
- https://nvidianews.nvidia.com/news/nvidia-grace-drives-wave-of-new-energy-efficient-arm-supercomputers
- https://www.bristol.ac.uk/news/2023/may/isambard-3-investment.html
- https://bristol.ac.uk/news/2024/november/gw4-isambard-3.html
- https://www.servethehome.com/nvidia-notches-a-modest-grace-superchip-win-at-isc-2023-arm-hpe/
