# Dell PowerEdge R7625: the socket owns the slots

A 2U two-socket AMD EPYC 9004 server that Dell's US store starts with one
socket filled. Every riser slot, memory channel and GPU position is wired to
one processor (manual Table 1), so the empty socket takes them with it: Riser
Config 9 is the only one-processor row of Table 2 (three slots, 32 lanes, all
on processor 1), twelve of the 24 DIMM sockets are usable, and no GPU fits the
default build. The twin is a rule explorer: one order changes eight times and
each change is judged by Dell's rows.

```bash
scripts/dev.sh DellPowerEdgeR7625        # backend :8136, frontend :5309
```

## The trace: `GET /api/build` (and `POST /api/build`)

| Step | Phase | What happens (from the default) |
|---|---|---|
| 0 | `start` | Dell's starting build: 1 x EPYC 9124, 12 x 3.5-inch, Config 9, 64 GB, 1 x 800 W, A2. 3 / 0 slots, 12 DIMMs, 460.8 GB/s |
| 1 | `add-gpu` | Two double-wide GPUs: blocked by Table 14 (none in Config 9) and the guide's 12 x 3.5-inch line |
| 2 | `second-socket` | The second EPYC: 24 DIMMs, 921.6 GB/s, 15 riser configurations, moves to Config 2 (signature step) |
| 3 | `chassis` | 24 x 2.5-inch chassis: the 12 x 3.5-inch GPU line stops binding |
| 4 | `riser` | Riser Config 4: Table 8 allows two double-wide GPUs |
| 5 | `gpus` | The two GPUs again: allowed |
| 6 | `room` | ASHRAE A3: blocked by the GPU, 64 GB DIMM and single-supply lines; 2 of 18 store processors pass |
| 7 | `cpu-up` | A 360 W EPYC 9654: also blocked in A3, allowed in A2 |

`GET /api/options` lists every field. `#build=<sockets>/<cpu>/<chassis>/<riser>/<rear>/<gpu>/<gpuCount>/<dimmGb>/<psus>/<ashrae>`
opens the page on another starting build. An unknown id is a 404.

Tour signature step: `the-socket-owns-the-slots` (trace step 2).

## What a two-processor order keeps: `GET /api/upgrade?from=9`

`backend/app/upgrade.py` splits each Table 2 riser string into named parts and
compares one configuration (default 9) with all fifteen two-processor rows:
kept, added, left out, the card tables' double-wide and A2 maximums, rear
storage, and the 12 DIMM sockets the second processor makes usable. An unknown
config is a 404. The table under the trace shows the Config 9 comparison with a
double-wide GPU filter.

Only Config 2 keeps both R1B and R2A, and it takes no double-wide GPU. Config 4,
where the trace ends, keeps R2A and leaves out R1B, as does every row with a
double-wide maximum above zero.

It is titled and worded as a comparison of factory orders, not an upgrade. The
manual's riser page (re-read 2026-12-12) states nothing about changing risers in
the field and lists no part numbers, so "kept" means the same name in Dell's
Table 2. Kit contents, cables, heat sinks and fans were not read and none is
counted.

## Invariants (pinned in `backend/tests/`)

- Every rule is a `Rule` with its table, Dell's words, its URL and whether it
  was read; the warm-room lines are a `twinkit.restrictions.Matrix` whose every
  cell names its source (`assert_matrix_sourced`).
- Table 2 is transcribed whole (16 rows); only Config 9 is a one-processor row,
  and a two-processor row on one processor is blocked.
- Slots and lanes are counted from Table 2's x8/x16 columns; a slot wired to an
  empty socket counts zero. DIMM sockets are 12 per filled socket; bandwidth is
  channels x 4800 MT/s x 8 bytes.
- Each A3/A4 line (CPU over 200 W, any GPU, DIMM over 32 GB, rear drives, one
  supply) blocks alone in A3 and A4 and never in A2.
- Pure engine and rules (AST-checked), deterministic, every route pinned by
  golden digest.

## Sourced, estimated, unread

**Sourced, read 2026-12-10** (see `sources.json`):

- Dell US product page: the 18 processors and TDPs (9124 200 W to 9684X
  400 W), the default build ("1CPU, LP Adapter PERC 11", "Riser Config 9, 2 x8
  FH + 1 x16 LP", 64 GB RDIMM, single 800 W), the chassis list, $12,198.99.
- Installation and Service Manual: expansion card risers Tables 1 and 2 and the
  GPU rows of Tables 4 to 20; thermal air restrictions for A3 and A4; memory
  specifications (24 sockets, 4800 MT/s, 3 TB / 6 TB); environmental
  specifications (A2 1 °C/300 m, A3 1 °C/175 m, A4 1 °C/125 m above 900 m;
  3,048 m).

**Arithmetic, not a measurement:** memory bandwidth is the peak 12 x 4800 MT/s
x 8 B per socket, not a STREAM figure. "Double-wide" stands for the A40, A100,
A800, A30, A16 and MI210 rows, which share their maximum in every table.

**Not read (HTTP 403):** the R7625 Technical Guide. Its line "GPU is not
supported on 12x3.5-inch configurations and system configurations with rear
module installed" is applied as DCI-122 quotes it and shown as "reading".

**Where the spec and the sources disagree:**

- DCI-122 says 3 of 19 store processors are 200 W or less (9124, 9224, 9254).
  The store listed 18 on 2026-12-10, and 2 of them (9124, 9224) are 200 W or
  less; the 9254 is a guide row. The twin uses the store.
- The manual's A3/A4 list also refuses DIMMs over 32 GB, which DCI-122 does not
  mention. The store's default 64 GB DIMM is blocked in A3, so the room step
  blocks three rows, not two.
- The manual's card tables list two A2 GPUs for Config 9 (Table 14). Only the
  guide's 12 x 3.5-inch line keeps the default build at zero GPUs; on any other
  chassis a one-processor build may take two A2s.

## What it leaves out

Power-supply sizing, OCP and BOSS-N1 lines of the A3/A4 lists, liquid-cooled
builds (their A3/A4 list has no CPU TDP line), and memory population rules
beyond one DIMM per channel.
