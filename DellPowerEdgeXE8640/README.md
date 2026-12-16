# DellPowerEdgeXE8640: liquid inside, air out

A 4U, two-socket Dell server with an NVIDIA HGX H100 four-GPU board (four
700 W SXM GPUs). Dell cools the GPUs with liquid-assisted air cooling (LAAC):
closed loops to a radiator inside the chassis, no facility water. The twin's
one idea: **the liquid never leaves the box, so every watt still exits as
air**. Built from `duet_claw_improvements/DCI-192`.

Backend 8142, frontend 5315 (`scripts/dev.sh DellPowerEdgeXE8640`).
Pages: power-on (`#scenario=pump-out` for the pump failure), anatomy, catalog,
use cases, `#tour` (signature step `liquid-inside-air-out`).

API: `GET /api/poweron?scenario=power-on|pump-out&altitude=<0..3048>`,
`/api/scenarios`, `/api/anatomy`, `/api/catalog`, `/api/usecases`,
`/api/tour`; all take `?level=1..5`.

## Invariants (tests/test_engine.py, every step of both traces)

- `airWatts == itWatts`
- `liquidLoopWatts == gpuWatts`
- `facilityWaterWatts == 0`
- `itWatts <= psuUsableWatts` (8,400 W: three of four 2,800 W supplies)
- inlet limit 35 °C to 900 m, then 1 °C lower per 300 m (33 °C at 1,500 m)
- altitude moves no watt; it lowers the inlet limit and raises the volume of
  air needed, `airflowCfm`, in proportion to 1 / air density. Density is
  1.15 kg/m3 x (1 - 2.25577e-5 h)^5.2559, the ISA tropospheric pressure
  ratio at an unchanged inlet temperature: 593 CFM at 0 m for the 4,850 W
  steady load, 862 CFM at 3,048 m
- `airRiseAtSeaLevelFlowK` is the rise if the fans moved only the sea-level
  volume: 15.0 K at 0 m, 21.8 K at 3,048 m (0 when there is no heat)

The CFM figure is a volume of air, not fan power. Real fans also lose
pressure capability in thin air, which the twin does not model, so the true
penalty is larger than the volume ratio suggests.

## Sourced, illustrative, unpublished

**From Dell documents.** 4 x H100 80 GB 700 W SXM; two Xeons up to 350 W; 32
DDR5 slots at up to 4800 MT/s; up to 8 x 2.5-inch NVMe (122.88 TB); four
PCIe Gen5 x16; 2,800 W Titanium supplies, 3+1 (the guide also lists 2+2,
which would leave 5,600 W usable); LAAC with no facility water; one failed
fan or pump tolerated; 35 °C inlet and the altitude slope; 4U, 174.3 x 481.91
x 865.54 mm, 61.4 kg. From the service manual: up to six mid-frame 60 mm fans
and five front 80 mm fans; one failed pump sends all fans to full; two failed
pumps, or a detected leak, shut the server down.

**From NVIDIA.** The four-GPU board is point-to-point NVLink with no NVSwitch,
300 GB/s bidirectional between any two H100s.

**Illustrative estimates.** Every watt except the GPU and processor ceilings
(full load: 2,800 + 700 + 1,350 estimated = 4,850 W); fan watts in every
state; the 1.15 kg/m3 sea-level air density, the 15 K air rise and the airflow
from them (about 590 CFM at sea level); one pump per
GPU (four); the order "cooling before GPU release"; all timings and cycle
costs; the map positions; the 400 Gb/s example card and the use-case
quantities.

**Unpublished, so not claimed.** The loop plumbing, the pump count, GPU
performance with a pump out, coolant type or temperatures.

## Conflicts between Dell's own documents (listed, not resolved)

1. Memory maximum: the product page says 4 TB with 4th Gen processors; the
   Technical Guide Rev. A05 says 6 TB with 4th Gen and 4 TB with 5th Gen.
2. Processor generations: the page lists 4th Gen only; the guide adds 5th.
3. GPU module: the page says SXM5; the guide's slot priority table labels the
   baseboard "SXM4".
4. NVLink topology: Dell says "fully interconnected"; the guide gives no link
   count or bandwidth per pair (the twin's per-pair figure is NVIDIA's).

## How the sources were read (2026-12-11)

- The product page and the Rev. A05 guide were **not opened** by this build
  (dell.com refuses automated reading). Their figures (4 TB, "no facility
  water required", SXM5, 4th Gen only, the dimensions; 5th Gen and the
  3,200 W supply) are as DCI-192 recorded them on 2026-12-10.
- [Technical Guide Rev. A00, reseller mirror](https://cdn.accentuate.io/8883230343480/8161139785813/dell-poweredge-xe8640-technical-guide-v1701453462556.pdf): opened.
- [Installation and Service Manual, ManualsLib mirror](https://www.manualslib.com/manual/3120855/Dell-Poweredge-Xe8640.html): pages 22 and 27 read as a summary.
- Air pressure with altitude (2026-12-12), both read as summaries:
  [Engineering ToolBox](https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html)
  gives p = 101325 (1 - 2.25577e-5 h)^5.25588;
  [Wikipedia, Barometric formula](https://en.wikipedia.org/wiki/Barometric_formula)
  gives the troposphere constants those numbers come from.
- [NVIDIA blog on HGX H100](https://developer.nvidia.com/blog/introducing-nvidia-hgx-h100-an-accelerated-server-platform-for-ai-and-high-performance-computing/): read as a summary.

No photographs or Dell renders are used: none with a licence for reuse was
fetched, so the maps are schematic.
