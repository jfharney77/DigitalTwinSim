# Dell PowerEdge R760xs: the drive cage sets the room

The cost-optimised 2U, two-socket, air-cooled Xeon server. Its manual's
thermal restriction matrix gives every component a room-temperature limit in
every drive configuration, and "the most limiting component" sets the
build's. The twin applies that rule to six builds and to any build the reader
picks, and shows that the lowest number is often not the processor's: the
12 x 3.5-inch cage, a BOSS boot card or a 75 W NVIDIA A2 can set it.

```bash
scripts/dev.sh DellPowerEdgeR760xs        # backend :8139, frontend :5312
```

## The trace: `GET /api/room`

Twelve steps: each build's verdict, then the single change that raises its
limit most.

| Phase | Build | Room limit | Set by |
|---|---|---|---|
| `big-disks` | Xeon 6548Y+ (250 W), 96 GB, 12 x 3.5-inch + rear, BOSS | 30 °C | the processor and the 96 GB DIMMs |
| `cage-swapped` | Same processor, 64 GB, 16 x 2.5-inch, no BOSS | 35 °C | the processor (signature beat `the-cage-sets-the-room`) |
| `gpu-sets-it` | Xeon 5512U (185 W), 64 GB, 8 x 3.5-inch, one A2 | 30 °C | the A2 GPU |
| `nothing-binds` | Xeon 4514Y (150 W), 32 GB, no backplane, no BOSS | 45 °C (A4) | every part ties |
| `boot-card` | The same plus BOSS | 35 °C | the BOSS card |
| `gpu-refused` | 5512U, 64 GB, 12 x 3.5-inch, one A2 | not allowed | the A2's "Not supported" cell |

`POST /api/verdict` answers any build (ids from `GET /api/options`; an
unknown id is a 404): its limit, every part at that limit, the ASHRAE class
it can claim, the extended-ambient exclusions it meets, Table 4's fans, the
90 % fan cap of a 3.5-inch cage, the heat sink, and each single change with
the limit it would give and, for a cage swap, the drive bays before and after.

## Invariants (pinned in `backend/tests/`)

- The six builds give 30, 35, 30, 45, 35 °C and not allowed, with the
  limiting parts above. Dropping the BOSS from build 5 gives 45 °C; build 1
  with the 16 x 2.5-inch cage and 64 GB DIMMs gives 35 °C. Changing only one
  of build 1's two tied parts leaves 30 °C.
- Over every combination of the twin's processors, DIMMs, cages, BOSS, GPU
  count and PSU count, the limit equals the lowest Table 3 cell, capped at
  35 °C when any extended-ambient exclusion applies; a "Not supported" cell
  refuses the build. (The limit is computed by
  `twinkit.restrictions.build_ceiling`; the test recomputes it by hand.)
- A single PSU keeps a 45 °C build at 35 °C (two are required for A3/A4).
- Every Table 3 row, every configuration and every named number carries a
  source string, and the matrix passes `assert_matrix_sourced`.
- The fan cap is 90 % in all three 3.5-inch columns and 100 % elsewhere.
- The best single change raises the limit and is the highest of those that
  keep a drive bay. It never removes every bay (checked over every build). At
  the same limit a change that leaves the drives alone wins over a cage swap,
  then the swap that gives up fewest bays. A limit only removing the backplane
  reaches is named (`drivesOnlyFixC`) and not recommended.
- The signature tour beat points at the `cage-swapped` verdict; the tour's
  one question comes on the beat before it.
- Engine and tour are pure (AST-checked); the trace is deterministic.

## Sourced, the twin's reading, not read

**Dell's figures (dell.com, read live 2026-12-10).**
- ISM thermal restriction matrix, Table 3: every cell in `rules.py` (six
  processor rows, five DIMM rows with Dell's per-DIMM watts, the A2 GPU and
  BOSS rows) across eight drive configurations; the A2 "Not supported" in both
  12 x 3.5-inch columns; BOSS 35 °C everywhere; "most limiting component".
- The same page: the 90 % fan cap in 3.5-inch chassis; A2 slots 3, 4 and 6;
  HPR heat sink for 185 W and up and for 12 x 3.5-inch; Table 4's fan
  grades; the extended-ambient (A3/A4) exclusions; the 12 x 3.5-inch
  network-card limits (recorded in the anatomy, not modelled).
- ISM environmental specifications: A2 10-35 °C, A3 5-40 °C, A4 5-45 °C, with
  1 °C per 300, 175 and 125 m above 900 m.
- ISM system memory guidelines: 16 sockets, 8 channels per processor, 1 DPC,
  up to 4800 or 5200 MT/s.
- Product page: "an air-cooled chassis"; 5th-gen Xeon up to 28 cores, 4th-gen
  up to 32; "2 x 75 W SW, LP"; fans Standard, HPR Silver, HPR Gold. On
  2026-12-10 it showed **Contact Sales and no price**; the spec's "Starting at
  $15,956.82" with Add to Cart (2026-12-08) was not seen again.

**The twin's reading (not Dell's words).**
- The page text of Table 3 is flattened; the column order is the twin's
  reconstruction. It reproduces all six of the spec's builds, computed from a
  stored copy of 2026-10-18.
- Table 4 is flattened too. The twin reads it as: zone 1 a blank, or HPR Gold
  with BOSS, a GPU or the rear module; fans 2 to 6 by cage (standard or HPR
  Silver), HPR Silver with a GPU or the rear module. The extraction also said
  GPUs are "not supported" in 16 x 2.5-inch SAS in Table 4, while Table 3
  gives the A2 30 °C there; the twin follows Table 3 and flags the conflict.
- Table 1 has two HPR heat-sink rows that disagree on 185-250 W with 12 x
  3.5-inch drives (one "not supported", one "supported"); Table 3 gives cells
  for 250 W in 12 x 3.5-inch, so the twin follows Table 3 and the footnote
  and does not refuse on Table 1.
- That the A2 counts as a "PCIe card above 25 W" for the A3/A4 exclusion is
  the twin's reading (its slot class is 75 W; the card's draw was not read).
- The ASHRAE class a build claims (A2 whenever an exclusion applies) and the
  "what to change" ranking (highest limit, then least given up) are the
  twin's.
- Drive bay counts are read off the cage labels. The rear drive module's label
  gives none; the twin assumes the product page's "up to 2 x 2.5-inch" are both
  fitted (14 bays with 12 x 3.5-inch). Capacity per bay is not claimed.
- The block map's placement is a logical drawing; trace times are
  illustrative.

**Not read, or left out.**
- "Several drive configurations are limited to A3 support": the page did not
  say which in the extraction, so the twin does not model it.
- The PCIe and OCP generic rows (tier 5) and the network-card table are not
  part of the twin's builds; the 4th-gen rows other than 4509Y and 6414U, and
  the 128 GB+ DIMMs, are not offered.
- Altitude is not offered (sea level only), though the slopes are in the matrix.
- The spec sheet PDF was not read.
