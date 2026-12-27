# Dell PowerEdge R360: the room decides what goes in the box

A one-socket 1U entry rack server that mostly ends up in a comms closet, not a
data hall. Dell's manual turns that room into rules: above ASHRAE A2 (35 °C) no
processor over 80 W, no BOSS-N1 boot module, no A2 GPU, no card over 25 W, and
two supplies in redundant mode; and the 700 W Titanium supply is "200-240V
ONLY, not for 100-120V outlet". The twin is a configurator whose answer is a
room, then an afternoon in that room after its air conditioner trips.

```bash
scripts/dev.sh DellPowerEdgeR360        # backend :8127, frontend :5300
```

## The trace: `GET /api/closet` (and `POST /api/closet`)

| Phase | What happens |
|---|---|
| `build` | The buyer's choices (default: a 95 W Xeon 6 6377P, a BOSS-N1, two 600 W supplies, a 120 V outlet, sea level) |
| `rules` | Dell's A3/A4 list names every part that holds the build to A2 (signature step) |
| `outlet` | The supply against the outlet; the 700 W Titanium on 120 V is refused here |
| `altitude` | Each class's ceiling at the site's altitude |
| `cooling-stops` | Noon: the closet's air conditioner trips |
| `heating` | Hourly steps, plus one step at each class ceiling the closet crosses |
| `outcome` | Eight hours on: how long the build stayed inside its rating |

`GET /api/options` lists every field and choice. Any build but the default is
sent as `POST /api/closet` (the static build answers it under Pyodide);
`#build=<cpu>/<slot>/<gpu>/<card>/<psus>/<psuType>/<outletV>/<altitudeM>/<slopes>`
opens the page on a build. An unknown id is a 404. The first four use cases
are DCI-102's guided lessons: `the-closet-in-july`, `the-120-volt-outlet`,
`the-ac-trips-at-noon`, `mile-high`; the fifth, `keep-the-door-open`, is
TI-096's.

Tour signature step: `the-room-takes-the-parts` (trace step 1, the rules step).

## What buys the closet time: `GET /api/levers` (and `POST`)

The panel under the closet curve (TI-096). It takes the build fields plus
`itWatts` (100 to 500 W left running) and `ua` (15 to 120 W/K) and answers the
hours until the ceiling is passed for each lever alone: the refused parts
swapped, load shed, ventilation; then both sliders together. It also gives the
conductance that never crosses, `UA = P / (T_lim - T_building)`, and the air
that supplies the excess over the walls, `(UA - 15) / (rho c_p)`. The trace
does not use it.

| Default build, 500 W | Result |
|---|---|
| As built, to 35 °C | 1.83 h |
| Parts swapped, to 45 °C | 4.55 h |
| Never past 35 °C | 45.5 W/K, about 25 L/s (53.5 CFM) |
| Never past 45 °C | 23.8 W/K, about 7 L/s |
| Ventilation alone matches the swap | 42.8 W/K |

So ventilation buys more time than the part swap only above 42.8 W/K; a little
air buys less than changing the parts.

## Invariants (pinned in `backend/tests/`)

- Every rule is a `Rule` in `app/rules.py` with its source table, Dell's
  words and its URL; the matrix is a `twinkit.restrictions.Matrix` whose every
  cell names its table (`assert_matrix_sourced`).
- A 95 W processor, a BOSS-N1, an A2 GPU, a card over 25 W or a single supply
  each lower the build to A2, and each is named; with none of them the build
  keeps A4 (the manual gives A3 and A4 the same list).
- An A2 GPU with neither riser nor BOSS-N1 is refused in every class (Table 4).
- The 700 W Titanium is refused on 120 V and accepted on 230 V.
- The closet's simulated crossing of every ceiling is within one 5-minute tick
  of the closed form `t = -(C/UA) ln(1 - (T_lim - T0)/(P/UA))`.
- At the conductance the levers return, the ceiling is never crossed; 1%
  below it, it is. Shedding load never shortens any time.
- Headroom is the build's ceiling minus the closet on every step; the closet
  never cools and never passes where it settles.
- Pure engine, rules and room (AST-checked), deterministic, every route pinned
  by golden digest.

## Sourced, illustrative, unread

**Sourced, read 2026-12-10** (see `sources.json`):

- Dell US product page: the 18 processors and their TDPs (35 W to 95 W), the
  600 W MM (100-240 Vac) and 700 W HLAC Titanium (200-240 V only) supplies,
  the A3 (40C) and A4 (45C) options and "Requires 30C or less Ambient Temp",
  the NVIDIA A2 (60 W, low profile), "Starting at $4,399.00".
- Installation and Service Manual, dell.com support pages: Tables 1 to 3
  (A2 10-35 °C, A3 5-40 °C, A4 5-45 °C, **each reduced by 1 °C per 300 m above
  900 m**), Table 4 (3,048 m; 20 °C per hour and 5 °C per 15 minutes),
  thermal restriction matrix Tables 3 and 4 (fans and heat sink per
  configuration, 35 °C; no GPU in Config 3; slot 2 filled or blanked) and the
  "ASHRAE A3/A4 environment" list (950 m line, CPU over 80 W, BOSS-N1, A2 GPU,
  cards, two PSUs).

**Illustrative, marked estimated in the UI:** the closet (247.3 kJ/K, 15 W/K,
500 W of IT, a 24 °C building, starting at 24 °C), DCI-102's worked example.
Dell publishes no R360 draw. The lesson (which ceiling is crossed first, and
how much later a higher class is crossed) holds for any load.

**Assumed for the levers:** rho c_p of 1,206 J/(m3 K) (textbook dry air;
density from Wikipedia, read 2026-12-12), scaled by standard-atmosphere
pressure at altitude. The airflow is arithmetic, not ventilation guidance or a
code requirement; no local guidance was read. The slider's 100 W floor is not
the server's share, which nobody publishes.

**Not read (HTTP 403 to automated readers):** the R360 Technical Guide Rev.
A03 and the spec sheet. DCI-102 quotes the guide as giving A3 a slope of 1 °C
per 175 m and A4 1 °C per 125 m. That is the opposite of the manual, which
gives 300 m for every class. The twin uses the manual by default and offers
the guide's slopes as `slopes=guide`, labelled "reading (quoted, not re-read)".
Under the manual, the classes stay 5 °C apart at every altitude and never
meet. Under the guide, they meet near 27.8 °C at 3,048 m, which was DCI-102's
claim. Facts in the anatomy quoted only from the spec sheet (Broadcom 5720 LOM,
128 GB maximum, the PERC slot) say "as quoted by DCI-102".

**Two inconsistencies carried, not hidden:** the manual's A3/A4 section says
derating starts at 950 m while its Tables 1 to 3 say 900 m (the twin uses
900 m and adds a finding between them); and the guide's slopes against the
manual's.

## What it leaves out

Memory population (Table 7 of the guide, not read) and drive power. The
"Requires 30C or less Ambient Temp" store option is quoted, not modelled. A
one-node closet has no door leakage or building coupling beyond one UA.
