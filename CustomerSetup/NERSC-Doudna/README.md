# NERSC Doudna — Lawrence Berkeley National Laboratory

Open `setup.html` in a browser for the drawing.

The publicly reported facts: Doudna is NERSC-10, the next flagship supercomputer of the US
Department of Energy's National Energy Research Scientific Computing Center at Berkeley
Lab. DOE announced the Dell contract on May 29, 2025 and described a Dell Technologies
system on NVIDIA's Vera Rubin platform, due in 2026, named after Jennifer Doudna (2020
Nobel Prize in Chemistry). Berkeley Lab's account adds: more than ten times the performance
of Perlmutter, Dell Integrated Rack Scalable Systems and PowerEdge servers with ORv3 direct
liquid cooling, NVIDIA Quantum-X800 InfiniBand, a parallel file system plus a
quality-of-service storage system, and a link to DOE experimental facilities through ESnet.
NVIDIA says two to three times Perlmutter's power and three to five times the performance
per watt. NERSC serves about 11,000 users.

Dell's June 22, 2026 release, as reported by StorageReview, names the hardware: PowerEdge
XE8812 servers with NVIDIA Vera Rubin NVL4 and Quantum-X800 InfiniBand. Dell gives the
XE8812 as fanless and direct liquid-cooled, up to 144 GPUs and more than 300 kW per rack,
globally available in early 2027.

Storage is not Dell's: a platform storage system (all-flash parallel scratch on IBM Storage
Scale) and a quality-of-service storage system from VAST Data.

Cech, the early access system announced in March 2026, is a different generation: 72 NVIDIA
Grace CPUs and 144 Blackwell GPUs in a Dell IR7000-series liquid-cooled rack with a
PowerCool enclosed rear door and a Rittal in-row CDU, on Quantum-X800 InfiniBand with VAST
Data storage. That announcement puts the full Doudna system in late 2026.

Not published, so not stated: Doudna's rack, node and GPU counts, fabric topology, network
adapter, CDU model and placement, and power feed. The sources read do not say whether the
full system has been installed. No source ties Doudna to 800 V DC power, so
`NvidiaKyber800VDC/` is not drawn.

Twins referenced by the drawing (frontend ports; start each with `scripts/dev.sh <name>`):

| Block | Twin | Port | Basis |
|---|---|---|---|
| PowerEdge XE8812 racks, Vera Rubin NVL4 | `DellPowerEdgeXE8812/` | 5224 | sourced |
| Quantum-X800 InfiniBand fabric | `DellQuantumX800/` | 5202 | sourced |
| Cech's IR7000-series rack and rear door | `DellIR7000/` | 5182 | sourced |
| Coolant plant for the fanless racks | `PhysicsCDU/` | 5216 | representative |
| IBM Storage Scale and VAST storage (the parallel-file-system idea only) | `DellExascale/` | 5184 | representative |
| Vera Rubin as NVL72, for contrast with NVL4 | `NvidiaVeraRubinNVL72/` | 5277 | representative |
| The InfiniBand adapter's transfer (platform lists ConnectX-9) | `NvidiaConnectX8/` | 5273 | representative |

Pages that returned HTTP 403 or 404 or timed out and were not read: Dell's June 22, 2026
press release on dell.com (listed below and in `sources.json` as unopened; its Nasdaq copy
timed out), the NERSC and Berkeley Lab News Center copies of the announcements (the
Computing Sciences and HPCwire copies were read instead), Data Center Dynamics, R&D World,
and HPCwire's July 2025 storage article.

## Photos

Fetched by the licensed-image pipeline (`docs/IMAGE_PIPELINE.md`) from `images.json` into
`photos/`; `photos.lock.json` records each source, licence and credit. Captions say what a
photo shows and when, and what it does not show.

- `photos/wang-hall-2016-1600.webp`: Shyh Wang Hall at Lawrence Berkeley National Laboratory, the building that houses NERSC, at sunset in 2016. It shows the building, not Doudna, which was announced in 2025.
  Credit: U.S. Department of Energy from United States · Public domain · Wikimedia Commons
  Licence: Public domain. Source: <https://commons.wikimedia.org/wiki/File:U.S._Department_of_Energy_-_Science_-_391_009_010_(31308713210).jpg>

Looked at and not used (recorded under `declined` in `images.json`):

- Declined, <https://www.lbl.gov/terms-and-conditions/> (checked 2026-11-30): Berkeley Lab's own photo archive and news pages (photos of Perlmutter and of the Doudna early-access system). The lab is run by the University of California, so its photographs are not US-government works by default; the terms page returned HTTP 403 to every fetch, so the terms were not read. Nothing is taken from a source whose terms were not read. The owner can ask Berkeley Lab Strategic Communications for permission.
- Declined, File:U.S. Department of Energy - Science - 391 007 010 (31565807901).jpg (checked 2026-11-30): Public domain (US DOE Flickr), but it shows the Edison system in 2013 at the Oakland Scientific Facility, NERSC's former building, not the Berkeley site. A predecessor at a different site is not shown as this deployment.
- Declined, File:Front of server racks at NERSC.jpg (checked 2026-11-30): CC0, but taken in 2011 at the Oakland Scientific Facility, which NERSC left in 2015. Same reason for the rest of Derrick Coetzee's 2011 NERSC set on Commons.

<!-- photos:end -->

Sources:
- https://cs.lbl.gov/news-and-events/news/2025/doe-announces-new-supercomputer-by-dell-nvidia-scientific-discovery/
- https://www.energy.gov/articles/doe-announces-new-supercomputer-powered-dell-and-nvidia-speed-scientific-discovery
- https://blogs.nvidia.com/blog/dell-nvidia-berkeley-doudna/
- https://cs.lbl.gov/news-and-events/news/2025/doudna-storage-solutions/
- https://www.blocksandfiles.com/ai-ml/2025/07/04/vast-data-cracks-into-hpc-with-doudna-supercomputer-win/1591929
- https://www.hpcwire.com/off-the-wire/berkeley-lab-takes-major-step-toward-doudna-with-delivery-of-early-access-system-cech/
- https://www.storagereview.com/news/dell-poweredge-xe8812-brings-nvidia-vera-rubin-nvl4-to-hpc-up-to-144-gpus-per-rack
- https://nvidianews.nvidia.com/news/nvidia-vera-rubin-delivers-world-class-supercomputers-for-science
- https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~06~the-dell-ai-factory-with-nvidia-advances-supercomputing-class-infrastructure-powering-the-next-generation-of-hpc-and-ai.htm
