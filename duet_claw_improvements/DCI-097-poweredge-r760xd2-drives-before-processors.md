# DCI-097 PowerEdge R760xd2 twin: 28 hard drives in 2U, the middle row breathing the front row's air, and why the processors stop at 185 W

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-07

## Summary

A twin of the Dell PowerEdge R760xd2, Dell's 2U, two-socket storage server
for file and object storage, video capture and content delivery. It holds
up to twelve 3.5-inch drives at the front, twelve more in a middle row
behind them and four at the rear, on two Xeon Scalable sockets cooled by
up to six standard fans. The lesson is that this box is built around its
drives: the air crosses two rows of disks before it reaches the
processors, and Dell's own thermal rules say so in numbers. The processors
stop at 185 W, that 185 W is barred at ASHRAE A4 (45 °C), GPUs are held to
30 °C rooms, and the rear drive module is not supported in A3 or A4 rooms.
The twin lets a reader build a configuration, pick a room, and watch which
part becomes the binding constraint: a processor, a middle-row disk or a
rear disk.

## Dell product, confirmed

- Dell US product page, dell.com/en-us/shop/ipovw/poweredge-r760xd2, read
  2026-12-07 from a stored copy (metadata "Last Refreshed on: 12/03/2026").
  The page sells through "Contact Sales" (no Add to Cart shown). Figures
  read from the page: up to 2 × 4th or 5th Gen Intel Xeon Scalable; 16
  DDR5 RDIMM slots, up to 1.5 TB, 5600 MT/s DIMMs limited to 4800 MT/s by
  the processor; front up to 12 × 3.5-inch SAS/SATA (max 264 TB), middle up
  to 12 × 3.5-inch SAS/SATA (max 264 TB), rear up to 4 × 3.5-inch SAS/SATA
  (max 88 TB) or NVMe and E3.S options; five PCIe Gen 4 slots, slot 5
  dedicated to the internal PERC; accelerators up to 2 × 75 W single-wide,
  75 W + 150 W single-wide, or 1 × 180 W double-wide; 2U, 86.8 mm high,
  481.6 mm wide, 837 mm deep without bezel, up to 46.3 kg.
- Dell PowerEdge R760xd2 Technical Guide, Rev. A07, June 2026
  (delltechnologies.com asset `poweredge-r760xd2-technical-guide.pdf`),
  first 100,000 of 102,835 characters read 2026-12-07:
  - "Up to 6 STD hot-swappable fans", "N+1 fan redundancy".
  - PSUs: 700 W HLAC Titanium, 1100 W Titanium, 1400 W Platinum and
    Titanium, 1400 W 277 Vac/HVDC Titanium, 1800 W HLAC Titanium, 1100 W
    −48 V DC; 1100 W and 1400 W units derate to 1050 W at 100 to 120 Vac.
  - "Maximum CPU TDP supported is 185 W in configuration 2 and
    configuration 3"; single CPU only in configurations 1, 2A and 2B.
  - Thermal matrix (Table 41, standard fans, standard heatsink): 125 W and
    150 W at 35 °C across configurations; 165 W and 185 W "NA" in the
    first two configuration columns and 35 °C in the last. The extracted
    table was garbled; re-read the PDF before encoding it.
  - GPU and FPGA matrix (Table 42): limited to 30 °C ambient,
    "Configuration 3 Only".
  - A2, A3 and A4 (the technical guide's list): two PSUs in redundant mode
    required and single-PSU failure not supported, no BOSS-N1, no GPU or
    FPGA, no rear storage module, no peripheral card above 25 W, no OCP
    card above 25G. A4 only: "CPU TDP equal or greater than 185 W are not
    supported." "Need 30C ambient restriction for 96 GB memory supporting
    of all configurations."
  - Largest drives: 22 TB 3.5-inch 7.2K SAS and SATA; 7.68 TB 2.5-inch SSDs
    (rear 2.5-inch HDD capacity restricted to 7.68 TB); E3.S 15.36 TB; the
    system "does not support Gen5 PCIe speeds".
- Not read, and not to be invented: the fan positions relative to the
  drive rows (figures only), how the middle tray is serviced, each drive's
  power and temperature limit (that is the drive maker's datasheet, not
  Dell's), airflow per fan, and the remaining 2,835 characters of the
  guide.

"R760xd2" appears nowhere on `main` or `add-ai-factory-twins`. The nearest
twins are `DellPowerEdgeR760` (the boot narrative of the general-purpose
R760) and `DellPowerEdgeR760Thermal` (its power and thermal physics). This
twin's lesson, drives standing in front of the processors, is not in
either.

## Motivation

Every PowerEdge twin in the repo so far puts the processors or GPUs at the
centre and the drives at the front as a small preheat. The storage-dense
2U turns that around: two dozen spinning disks are most of the box, their
heat and their airflow resistance come first, and Dell's limits on the
processor and the room follow from that. It also adds a part with its own
temperature limit that is not silicon, so the fan controller has a third
thing to protect.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellPowerEdgeR760Thermal/backend/app/engine.py` models one front drive
  zone (`front_out = inlet + drive_w / (m_dot · cp)`), a lane split after
  the fan wall, first-order masses and a fan controller targeting the
  hottest of CPU and GPU. Drives are a heat source; they have
  `t_drive_ss = inlet + 8 + 10 × storage_pct` with no limit the controller
  protects.
- `scripts/new_twin.py` scaffolds a twin; `twinkit` provides the shared
  units, testing profiles and golden digests.

## Proposed design

Scaffold `DellPowerEdgeR760xd2/` from `DellPowerEdgeR760Thermal` (same
`simulate(scenario)` contract, same purity rules), with:

1. **Three drive rows in series.** Front row (0 to 12 drives), middle row
   (0 to 12) and rear module (0 to 4), each a zone whose outlet air is
   `T_in + n · P_hdd / (ṁ · c_p)`. The middle row's inlet is the front
   row's outlet; the processors sit after the middle row; the rear module
   sits after the processors (its exact position must be confirmed from
   the guide's figures before it is drawn).
2. **Drives with a limit.** Each row's hottest drive is
   `T_air,row + P_hdd · R_hdd`, with `P_hdd` and the drive's operating
   limit taken from a cited 22 TB 7.2K enterprise drive datasheet, not
   from Dell, and labelled so. The fan controller's error becomes
   `max(T_cpu − target_cpu, T_drive,max − target_drive)`, so a disk can
   be what sets the fans.
3. **Dell's rules as a rule engine.** Encode the technical guide's
   restrictions as data: 185 W TDP ceiling; Table 41 rows once re-read;
   GPU only in configuration 3 at 30 °C; A3/A4 bans (rear module, cards
   above 25 W, OCP above 25G, BOSS-N1, GPU); A4 bars 185 W; 96 GB DIMMs
   need 30 °C; two PSUs in redundant mode in A2 to A4; 1100 W and 1400 W
   PSUs derate to 1050 W on low line. The build panel greys out what Dell
   does not support and says why, quoting the rule.
4. **The lesson made visible.** A side view of the airflow: room air,
   front row, middle row, processors, rear module, with each stage's air
   temperature written on the arrow. The instrument that matters is "what
   sets the fans": CPU, middle-row disk or rear disk.

### Worked numbers (illustrative until the drive datasheet is cited)

Air rise across the drive rows with six fans at R760Thermal's estimated
22 CFM per fan (`ṁ · c_p` 45.1 W/K at 60 % speed, 75.1 W/K at 100 %):

| Drive power | After front row, 60 % | After middle row, 60 % | After middle row, 100 % |
|---|---|---|---|
| 6 W | +1.60 K | +3.19 K | +1.92 K |
| 8 W | +2.13 K | +4.26 K | +2.56 K |
| 10 W | +2.66 K | +5.32 K | +3.19 K |

With 8 W drives at 60 % fan speed, and R760Thermal's standard heatsink
estimate of 0.22 K/W, a processor's case runs at room + 4.26 K + P × 0.22:

| Room | 125 W | 150 W | 185 W |
|---|---|---|---|
| 35 °C | 66.8 °C | 72.3 °C | 80.0 °C |
| 40 °C | 71.8 °C | 77.3 °C | 85.0 °C |
| 45 °C | 76.8 °C | 82.3 °C | 90.0 °C |

The bulk air rise alone is small. The twin must therefore get its
processor limit mostly from what the bulk-air number leaves out, which
is the point to teach: a wall of 3.5-inch drives also cuts the airflow
(its impedance), the middle row sees the front row's wake rather than
mixed air, and the fans may already be held up by a disk. The spec's
build step is to calibrate the drive-wall impedance so the twin
reproduces Dell's own boundary (150 W fine at 35 °C, 185 W fine at 35 °C
only in the last configuration column, 185 W barred at 45 °C), and to
say in the README that the boundary is Dell's and the mechanism is the
twin's.

## Implementation steps

1. Re-read the technical guide's Tables 41 and 42 from the PDF itself and
   its last 2,835 characters; read the Installation and Service Manual's
   system-layout and thermal pages for fan and row positions and the
   middle-tray service steps.
2. Pick and cite one 22 TB 7.2K enterprise drive datasheet for idle,
   operating and spin-up power and the operating temperature limit.
3. Scaffold with `scripts/new_twin.py`; write `rules.py` (the restriction
   table) with one test per rule quoting its source line.
4. Write the three-row engine with the heat-balance identity (exhaust =
   inlet + DC ÷ ṁc_p at steady state) and the "what sets the fans"
   output; pin the worked tables above as unit tests of the zone
   function.
5. Calibrate the impedance constant against Dell's boundary; a test
   asserts the twin lands on the right side of every Table 41 cell.
6. Build the side-view map, the rules panel and three guided scenarios:
   "full of disks at 35 °C", "same box at 45 °C" (A4 bars 185 W and the
   rear module), "add a GPU" (configuration 3 only, 30 °C).

## Acceptance criteria

- Every number on the twin's surfaces that is Dell's carries its source
  line; drive power and limits carry the drive datasheet; everything else
  is labelled an estimate.
- The rules panel refuses exactly the combinations the technical guide
  refuses and quotes the rule for each.
- Steady-state heat balance holds every tick within rounding.
- With the calibrated impedance, the twin agrees with every readable cell
  of Table 41.
- At least one guided scenario ends with a disk, not a processor, setting
  the fan speed.

## Effort estimate with reasoning

L, 1 to 2 days: a scaffolded twin with a familiar engine shape, a rule
table of about fifteen entries, one calibration and one new map. Reading
the PDF tables and the service manual is the slowest step, because the
garbled table must be read by eye.

## Risks

- Dell does not publish airflow or drive-row impedance; the calibrated
  mechanism is a model that reproduces Dell's boundary, not Dell's
  design, and must be labelled so.
- Drive power and temperature limits differ by maker and model; one
  datasheet stands for all and must be named.
- The page sells through Contact Sales only; re-check that the product is
  still listed before building, and keep the Rev. A07 date on every rule.
- Keep clear of `DellPowerEdgeR760Thermal`'s lessons (fan feedback, PSU
  sweet spot, recirculation): this twin is about the drives.

## Status history

- 2026-12-07: Proposed. Product page and technical guide Rev. A07 read the
  same day (product page from a stored copy of 2026-12-03 metadata); both
  tables computed with a short script from R760Thermal's estimated fan and
  heatsink constants and illustrative drive powers. "R760xd2" searched on
  both branches: absent.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
