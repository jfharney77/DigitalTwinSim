# Dell PowerEdge R6725: the processor you pick is the cooling you pick

A 1U, two-socket AMD EPYC 9005 server whose processors run from 125 W to
500 W. In a box 42.8 mm tall, Dell's own thermal tables decide, for every
processor in every drive chassis, whether the order stays on air (and with
which fan and how warm the room may be) or needs Direct Liquid Cooling. The
twin walks one order from the processor pick to that verdict, then runs the
box and splits its heat between liquid and air.

```bash
scripts/dev.sh DellPowerEdgeR6725        # backend :8122, frontend :5295
```

## The trace: `GET /api/cooling` (and `POST /api/cooling`)

Eight steps for a buildable order, three for a refused one:

| Phase | What happens |
|---|---|
| `pick-cpu` | Two processors picked (default: EPYC 9755, 500 W) |
| `thermal-config` | Table 37 answers: a fan type, the 30 °C mark, or Require DLC (signature step) |
| `ambient-class` | The ASHRAE class is applied; a pick the air tables forbid is refused here |
| `power-on` | Standby, then the host on and idle |
| `load` | Package power ramps to TDP |
| `steady` | The heat split, settled |

The default order is two EPYC 9755 in the 10 x 2.5-inch chassis at A2,
which Table 37 marks Require DLC. `GET /api/cooling?cpu=&chassis=&ashrae=`
takes any id `GET /api/options` lists; the page sends any non-default order
as `POST /api/cooling` with `{cpu, chassis, ashrae}` so the hosted static
build can answer it with the engine under Pyodide (a GET query it never
enumerated would be a 404 there). An unknown id is a 404, never a guess.
`#order=<cpu>/<chassis>/<ashrae>` opens the trace page on that order.

Tour signature step: `cpu-picks-the-coolant` (trace step 1, the matrix
answer). The question sits on `two-processors-picked`, the beat before it.

## The nearest air orders: `GET /api/nearest` (and `POST /api/nearest`)

When the cell reads Require DLC, Not supported or No matrix row, the verdict
card lists the nearest orders Dell's tables allow on air, and each line loads
that order. `app/nearest.py` is a search of the same tables `verdict()` reads
and nothing else: it enumerates every processor, chassis and class, keeps the
air cells, and sorts them lexicographically by

1. fewest things changed (processor, chassis, room class);
2. cores (more first);
3. drive bays lost;
4. degrees the cell's inlet ceiling sits below the order's class maximum;
5. fan tier (STD, HPR Silver, HPR Platinum);

with ties in Table 37's column order. There are no weights, so no exchange
rate between a core and a degree. `keep=` (comma-separated `cpu`, `chassis`,
`class`) holds things fixed; the class is kept by default because the room is
rarely the buyer's to change. `fullClass` in the answer is the cheapest move
per set of changes whose cell allows the class maximum (35 °C at A2).

For the default order (9755, 10 x 2.5-inch, A2) the list is the 9845 (160
cores, 390 W), the 9825 and the 9745 in the same chassis, each on the HPR
Silver fan with the room at most 30 °C, then the 9755 in the 16 x E3.S and
the 8 x 2.5-inch (C02-02/03) chassis on the HPR Platinum fan at 30 °C. For
the full 35 °C: the 32-core 9335 in the same chassis, or the 9845 in the
16 x E3.S chassis on the HPR Platinum fan.

What the list does not know: speed, price, and whether the buyer's drives fit
another chassis. Cores are a count. A move to a chassis with a different
drive type (2.5-inch, 3.5-inch, E3.S, none, read off the manual's column
names) is marked and not ranked on it. A move onto one of the cells where
Dell's two tables disagree carries the second reading.

## What the map draws of the verdict

On the trace page `ServerView` takes the order's cell as four layers
(`frontend/src/verdictGlyphs.ts`); the anatomy and tour maps do not.

- An inlet ruler under the front edge, 5 to 45 °C: the room class as a band
  (Tables 27 to 29), the cell's ceiling as a tick, and the degrees a `**`
  cell takes hatched, labelled "the room must stay at 30 °C or below".
- A bar on each processor: its TDP on a 0 to 500 W scale with a tick at the
  240 W line of the store's heat-sink label. The default 9755 runs 260 W past
  it. The line is a label Dell's store prints, not a rule the twin applies.
- The fan wall carries a band in one of three strengths and the fan type's
  letter from Table 37 (S, V, P) with its name.
- The coolant route dashed in the warning colour, labelled "Dell's table
  requires liquid here", where the cell says Require DLC and no DLC module is
  fitted yet (the first step of the default order). From the step that fits
  the modules it is the solid path it was before.

Every value drawn is the order's, an option's or the trace step's.

## Invariants (pinned in `backend/tests/`)

- The tables are also held as a `twinkit.restrictions.Matrix`
  (`matrix.RESTRICTIONS`, DCI-110): one cell per processor, chassis and
  class, each naming its table, with the altitude slope a field of each
  class. `verdict()` reads its answer from that through the shared
  `build_verdict`; all 480 answers are held to the earlier rule in
  `tests/test_matrix.py`. A new row is a new `Cell` with a table number.
- Every verdict is a lookup in `matrix.py`, a transcription of Dell's
  Table 37 and Tables 38 to 44; no verdict is computed from physics.
- `heat_to_liquid + heat_to_air == system_watts` on every step of every
  buildable order (480 orders checked).
- `dlc_required` is true exactly where the transcribed cell reads Require
  DLC; the A3 and A4 air tables never answer with liquid.
- The 9015 (125 W) ends on air at A2 with the STD fan; the 9965 and 9755
  (500 W) require DLC in four of eight chassis and run on air with the 30 °C
  mark in the other four (the matrix, not the spec, is pinned).
- The 240 W heat-sink line is a constant quoted from Dell's UK store.
- Memory is 24 slots x module size, one DIMM per channel, never more.
- Twice the face height is exactly half the air speed on every step.
- A refused order (forbidden class, or a processor with no matrix row) ends
  at the step that refuses it and powers nothing on.
- Every move `nearest()` returns is an air cell by `verdict()`, with deltas
  that are differences of the tables' own counts (all 480 orders, nothing
  held fixed), and the ranking equals a second sort written in the test.
- An order already on air gets no list; a capped (`**`) order gets only the
  full-class one.
- `ServerView` with no `verdict` prop draws the SVG it drew before the
  layers (snapshot recorded from the earlier component).
- Pure engine (AST-checked), deterministic, default trace pinned by digest.

## Sourced, illustrative, unpublished

**Sourced** (Dell's R6725 Installation and Service Manual, Rev. A06, and
Dell's UK store, both read 2026-12-05; see `sources.json` and
`VERIFICATION.md`): every verdict cell, the 20 store-listed processors and
their TDPs and core counts, the eight drive chassis, the ASHRAE A2/A3/A4
ranges and the altitude derating, what A3 and A4 take away (fan, DIMM size,
GPU, PSU, PCIe, OCP, BOSS), the 24 slots at one DIMM per channel and the
DIMM sizes, the chassis width and height (Table 12), up to four dual-fan
modules in three types, fans turning in standby, the store's PSU ratings
and its 240 W heat-sink label.

**Illustrative** (labelled in the UI): every watt that is not a processor
(6 W per DIMM, per-drive watts, 120 W for fans, board and cards, 30 W in
standby), the load fractions, the 20 K inlet-to-exhaust air rise, the PSU
pick, the timings, and the module size of the build (64 GB, 32 GB where the
class forbids 64 GB). The airflow is `V = Q / (rho c_p dT)` with textbook
air properties; it is the mechanism behind the matrix, not a reproduction
of it.

**The twin's reading, not Dell's:** a DLC module takes all of its
processor's heat. Dell publishes no capture figure for this server.

**Unpublished in what was read:** the DLC loop's coolant temperature and
flow, whether a DLC build may run at A3 or A4, the fan airflow and pressure,
and any verdict for the EPYC 9455 and 9535, which the store lists and Table
37 does not. The twin says so and gives none.

## What it leaves out

GPUs, PCIe cards, BOSS and OCP choices do not move the verdict here,
although the air tables restrict them at A3 and A4 (listed as conditions).
Altitude derating is stated, not applied. Table 37 and the air tables
disagree in 16 cells (listed in `VERIFICATION.md`); the twin follows
Table 37 for A2 and shows the air table's reading beside it (`conflict` on the
order, absent where the two agree; `#order=9555/4x35/A2`).

## Air density (DCI-320)

`POST /api/cooling` with `airModel: "ideal-gas"` sizes the airflow for dry air
at the order's own class limit (35 °C for A2) and sea level
(`twinkit.air.density`): 4.8% more air for the same 20 K rise at A2. The
default, `"constant"`, is 1.2 kg/m³, and the page asks only for that.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
