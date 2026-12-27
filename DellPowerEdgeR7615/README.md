# Dell PowerEdge R7615: the 6400 MT/s DIMM that runs at 4800

A 2U, one-socket server for 4th-generation AMD EPYC. Dell's configurator
fills its twelve DIMM slots with 5600 MT/s modules and offers 6400 MT/s ones,
and Dell's own manual says the processor runs every one of them at 4800. The
twin shows what that costs in peak bandwidth, then walks two double-width
GPUs through the manual's GPU kit rules until the build is legal.

```bash
scripts/dev.sh DellPowerEdgeR7615        # backend :8138, frontend :5311
```

## The trace: `GET /api/assemble`

Eight steps, one per phase:

| Phase | What happens |
|---|---|
| `default-build` | The product page's default build: EPYC 9124, 12 x 64 GB 5600 MT/s, 16 x 2.5-inch, riser Config 2 |
| `memory-trains` | The DIMMs run at 4800 MT/s: 12 x 4.8 GT/s x 8 B = 460.8 GB/s peak |
| `upgrade-6400` | 6400 MT/s DIMMs: still 4800, still 460.8 GB/s; 153.6 GB/s of the label (614.4) is never used. The signature tour beat, `the-label-is-not-the-speed`, points here |
| `per-core` | 28.8 GB/s per core on 16 cores, 3.6 on 128 |
| `gpu-chassis` | Two H100s in the 12 x 3.5-inch chassis: refused by the chassis rule |
| `gpu-fans` | The same in 16 x 2.5-inch, riser RC 3-2: refused for the fans |
| `gpu-legal` | Six HPR Gold fans, L-type heat sink and shroud: legal |
| `gpu-third` | A third double-width GPU: refused by the count rule |

## A DIMM fails: `GET /api/assemble?scenario=dimm-fails`

Six steps (`#scenario=dimm-fails` in the UI, picked under Story; `GET
/api/scenarios` lists both stories, an unknown id is a 404). The default trace
is unchanged and the tour does not use this one.

| Phase | DIMMs fitted / in use | Memory, peak |
|---|---|---|
| `all-twelve` | 12 / 12 | 768 GB, 460.8 GB/s |
| `dimm-errors` | 12 / 12 | 768 GB, 460.8 GB/s |
| `mapped-out` | 12 / 11 | 704 GB, not published |
| `run-or-pull` | 12 / 11 | 704 GB, not published |
| `remove-failed` | 11 / 11 | 704 GB, not published |
| `restored` | 12 / 12 | 768 GB, 460.8 GB/s |

The manual allows an odd count, so no healthy partner is pulled (healthy
modules removed stays 0). Emptying one would give ten channels and 640 GB,
still unbalanced. The R6715-style drop to ten DIMMs is not built, because the
R7615 page does not ask for it.

`POST /api/verdict` judges any build the reader picks (ids from
`GET /api/options`; an unknown id is a 404): the speed its DIMMs run at, its
peak bandwidth, and the first GPU rule it breaks, quoted with its page.

## Invariants (pinned in `backend/tests/`)

- Every DIMM label (4800, 5600, 6400) runs at 4800 MT/s, and peak bandwidth
  never depends on the label; run bandwidth plus the unused part equals the
  label's bandwidth.
- The 6400 upgrade step's peak bandwidth equals the default step's.
- The GPU walk meets the rules in order: chassis, fans, legal, count.
- Over every combination of chassis, rear drives, riser, GPU, count, fans and
  heat sink, a legal GPU build always has HPR Gold fans and the L-type heat
  sink, never the 12 x 3.5-inch chassis or rear drives, and at most two
  double-width (eight single-width) cards.
- Every rule names the page it came from (`ISM, GPU kit`).
- The signature tour beat points at the `upgrade-6400` step, and its script
  quotes that step's unused bandwidth; the tour's one question comes on the
  beat before it.
- Every count from 1 to 12 is allowed and only 12 is balanced; an unbalanced
  step carries the manual's sentence and no bandwidth, a balanced one
  channels x MT/s x 8 / 1000; the last failure step equals the first.
- Engine and tour are pure (AST-checked); the trace is deterministic.

## Sourced, illustrative, unpublished

**Sourced (dell.com, read 2026-12-10).**
- The product page: 4th-generation EPYC; default EPYC 9124 (16 cores, 200 W,
  DDR5-4800); default 64 GB 5600 MT/s RDIMMs with a 6400 MT/s option; the six
  front chassis; default riser Config 2; NVIDIA A2 as the only GPU listed;
  default High Performance fans x6 and Standard Heatsink V2; "Starting at"
  $10,098.99.
- ISM, Memory specifications: 12 sockets; 16 to 256 GB; 3,072 GB maximum;
  rated 6400 MT/s; "The speed of 6400 MT/s will be clocked down to match the
  system CPU max DDR frequency (1 DPC) at 4800 MT/s."
- ISM, System memory guidelines: "twelve channels per processor", one DIMM per
  channel, 4800 MT/s at 1 DPC.
- ISM, GPU kit: two double-width or eight single-width GPUs; R1P and R4P take
  double width, RC 5-2 only slot 7, RC 10-2 only slot 2; L-type heat sink and
  GPU shroud for every GPU; six HPR Gold (VHP) fans; power cables per model;
  "12 x 3.5-inch and rear drive configuration systems do not support GPU card."

**Sourced (dell.com, read 2026-12-12).**
- ISM, General memory module installation guidelines: sockets A1 to A12 for one
  processor, "Odd amount of DIMMs per processor allowed"; unbalanced or odd
  configurations lose performance and may not identify modules; at least four
  equal modules recommended; capacities are not mixed. No figure for the loss.

**Assumed for `dimm-fails`.**
- That the BIOS maps the failed module out at the next restart (no Dell page
  read says so), that it is the one on channel C, that the owner removes it
  before the part arrives, and every time.
- "Balanced" means all twelve channels filled alike. Repair features such as
  post-package repair are not modelled.

**The twin's reading (not Dell's words).**
- 8 bytes per transfer per channel (DDR5's 64 data bits); peak bandwidth is a
  ceiling, not what a program gets.
- Which NVIDIA cards are single or double width (A2 single; A40 and H100
  double) is the twin's, not the kit page's.
- The order the rules are checked in (chassis, count, slots, fans, heat sink)
  is the twin's; Dell lists them, it does not order them.
- Riser Config 2, the page default, is not in the kit's table, so the twin
  gives it no double-width position.
- The block map's placement of the risers, fans and DIMMs is a logical drawing.
- Trace times are illustrative.

**Not read, or not recorded.**
- The 128-core processor's model and TDP were not recorded from the page; the
  twin uses only its core count.
- The R7615's thermal restriction matrix and ambient limits were not read; the
  twin makes no thermal claim, and the GPU rules are held as named rules
  rather than on `twinkit.restrictions.Matrix`.
- Whether the R7615 takes 5th-generation EPYC: neither page read mentions it.
- The technical guide PDF was not read.

## What it leaves out

Achieved bandwidth (STREAM and the like), NUMA settings (NPS), rank and
capacity effects on speed, PCIe lanes, power supply sizing for GPUs, and
cooling. The single-width count limit is checked; single-width slot positions
are not.
