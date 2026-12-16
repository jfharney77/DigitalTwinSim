# Dell PowerEdge R760xd2: 24 disks stand in front of the processors

A 2U, two-socket storage server: twelve 3.5-inch drives at the front,
twelve more in a middle row behind them, an optional rear drive module, and
two Xeon processors that breathe the air the disks have already warmed. Pick
a build and a room; Dell's tables answer first, then the twin follows the air
through the box and names the part that sets the fans. With 28 disks at
35 °C it is a rear disk, not a processor.

```bash
scripts/dev.sh DellPowerEdgeR760xd2        # backend :8125, frontend :5298
```

## A failed fan: `?fail=1`

"Fail one fan" on the page (`#fail=1`, or `&fail=1` after a `#build=` link)
adds two steps after the fans settle, `fan-fails` and `fans-resettle`, and a
`fanFailure` block on the summary: each protected part's margin, the warmest
room that still holds every part (found by bisection), and the two-fans-out
case. Any other `fail` value is a 404. In the default build at 35 °C the fans
go to 100 % and a rear disk is 1.2 K over 60 °C, which is inside the model's
error: no margin left. Two fans out puts it 7.4 K over. Without the rear module
five fans settle at 55 %. The one-fan-out room limit is 33 °C with the module.

This is the twin's airflow, not a Dell limit. The running fans' share scales
both the mass flow and the velocity through the box; the dead fan neither
blocks nor back-flows and no disk is starved more than another, so the result
is optimistic. Dell's cooling fan page says "up to 6 standard (STD)
hot-swappable cooling fans"; the pages read for this twin say nothing about
running with a failed one. The full manual's fan section was not found.

## The trace: `GET /api/airflow` (and `POST /api/airflow`)

Eight steps for a build the tables allow, two for one they refuse:

| Phase | What happens |
|---|---|
| `build` | The configuration and the room |
| `rules` | Dell's tables answer; a refused build stops here, quoting the rule |
| `front-row` | Room air crosses twelve disks |
| `middle-row` | The middle row breathes the front row's air |
| `processors` | The processors sit in the disks' wake |
| `rear-module` | The rear drives breathe the processors' exhaust |
| `fans-settle` | The controller settles; the part that set the duty is named (signature step) |
| `exhaust` | Heat in equals heat out |

Query (or body) fields: `tdp` (125, 150, 165, 185), `config` (`cfg1-4x35`,
`cfg1-4x25`, `cfg2`, `cfg3`), `rear`, `gpu` (`none`, `a2`), `dimm_gb` (64,
96), `boss` (`none`, `480`, `960`), `psus` (1, 2), `room_c` (25 to 45).
`GET /api/options` lists them; an id it does not list is a 404.
`#build=<tdp>/<config>/<rear 1|0>/<gpu>/<dimm>/<boss>/<psus>/<room>` opens
the trace page on a build.

The default build is two 125 W processors in configuration 1 with four rear
3.5-inch disks at 35 °C: the fans settle at 87 % and a rear disk sets them.
The three use cases are the spec's guided scenarios: full of disks at 35 °C
(a disk sets the fans), the same kind of box at 45 °C (refused: A4 bars
185 W and the rear module), and a GPU (configuration 3 only, 30 °C).

Tour signature step: `a-disk-sets-the-fans` (trace step 6, `fans-settle`).
The question sits on the beat before it.

## Invariants (pinned in `backend/tests/`)

- Every rule is a cell of a `twinkit.restrictions.Matrix` naming its table
  (`app/rules.py`); `assert_matrix_sourced`, `assert_derate` (A2 300 m, A3
  175 m, A4 125 m per °C) and one test per rule quoting its source line.
- The rules refuse exactly what the manual refuses: 165 W and 185 W in
  configuration 1; 185 W at A4; the rear module, the GPU, BOSS-N1 and a single
  PSU at A3 and A4; the GPU outside configuration 3 or above 30 °C; 96 GB
  DIMMs above 30 °C; the 960 GB BOSS in configurations 2 and 3 above 30 °C.
- Heat in equals heat out: exhaust = room + draw / (m c_p) on every allowed
  build, within rounding.
- The air only warms along the path, the same disk runs hotter in the middle
  row than at the front, and the processors' inlet is above the bulk air (the
  wake).
- The settled duty holds every protected part, and 0.5 % less does not.
- Calibration: with the cell's rear module fitted at 35 °C, the twin's air
  holds the build at full speed exactly where Table 3 supports it (all 16
  cells), fails 185 W and holds 165 W at 45 °C, and holds 185 W at 40 °C.
- The spec's worked tables are pinned as tests of the zone functions
  (45.1 W/K at 60 %, 75.1 W/K at 100 %; the row rises; room + 4.26 K + P x 0.22).
- A refused build ends at the rules step and powers nothing.
- Pure engine and tour (AST-checked), deterministic, every route pinned by
  golden digest.

## Sourced, illustrative, unpublished

**Sourced from Dell** (all read 2026-12-10 on dell.com; see `sources.json`):
the product page (up to two 4th or 5th Gen Xeon; 16 DDR5 slots, 1.5 TB,
5600 MT/s DIMMs at 4800; front and mid bays of 12 x 3.5-inch each; rear
options; accelerator options; 86.8 x 481.6 x 837 mm, 46.3 kg; Contact Sales,
no list price) and the Installation and Service Manual's thermal
restriction matrix (Tables 3 and 4 and their notes), thermal air
restrictions, environmental specifications (A2, A3, A4 and their altitude
slopes), PSU specifications (1,100 W and 1,400 W units give 1,050 W at 100
to 120 V), cooling fan specifications (up to six STD fans), drives, and the
"Inside the system" figure titles.

**Sourced from a drive datasheet** (Oracle's 22 TB LFF SAS-3 HDD
specification, standing in for every maker's 22 TB 7,200 rpm drive): 10.0 W
maximum workload, idle 0.41 A at 5 V and 0.33 A at 12 V (6.01 W), 0 to 50 °C
operating case, 60 °C maximum sustained, AFR derating above 40 °C. The twin
protects the 60 °C figure; at 50 °C no 24-disk box could run in a 45 °C room,
which Dell supports.

**The twin's reading, not Dell's:** the online Table 3 is flattened; the twin
reads its four cells as configuration 1 with each of its two rear options,
then configuration 2, then 3, which agrees with Dell's note "Maximum CPU TDP
supported is 185 W in configuration 2 and configuration 3" and with Table 4's
last-cell GPU support. The pairing of configurations 2 and 3 with Figures 5
and 8 is read from the figure titles. Where the fans and the rear module sit
along the air path is the twin's reading of the parts' names; the drawings
were not read for positions.

**Estimates, each labelled in code and UI:** 22 CFM per fan (R760Thermal's
figure), the drive rows' and rear cages' impedance, the wake factor, the
heat-sink and disk resistances, the 86 °C processor case target, the rear
SSD's 8 W and 70 °C, 140 W of DIMMs, board and cards, 60 W for the A2, the
30 % fan floor and the wall-clock times. The impedances, the wake and the
processor target were calibrated so the twin lands on Dell's side of every
readable cell: **the boundary is Dell's, the mechanism is the twin's.**

**Not read and not invented:** the technical guide (its PDF returned HTTP
403); the fan positions relative to the drive rows; how the middle tray is
serviced; airflow per fan; processor models and core counts (the processor
specifications page says "Data is not available"); the single-CPU rule's
configurations 2A and 2B.

## What it leaves out

Single-processor builds, the E3.S rear option, PCIe cards other than the A2,
OCP and transceiver limits (listed in the catalog, not modelled), altitude
(the slopes are transcribed and tested, the trace runs at sea level), and
PSU sizing.
