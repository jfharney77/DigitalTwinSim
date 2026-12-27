# Dell PowerEdge XE8545: the GPU sets the room

A 4U, two-socket AMD EPYC 7003 server with four NVIDIA A100 SXM4 GPUs on
NVLink with no switch, cooled by air alone, announced on 15 March 2021. Dell
sold it with one of two GPU modules: 40 GB at 400 W or 80 GB at 500 W. The
twin's one idea: **twice the GPU memory costs seven degrees of room.** Dell's
Table 33 supports the 40 GB module across ASHRAE A2 (35 °C) and the 80 GB
module only to 28 °C, where iDRAC also moves its warning from 38 °C.

```bash
scripts/dev.sh DellPowerEdgeXE8545        # backend :8176, frontend :5349
```

## The trace: `GET /api/room`

One data hall with both builds in it (two EPYC 7763s each), seven moments:

| Phase | Hall | 40 GB build (160 GB) | 80 GB build (320 GB) |
|---|---|---|---|
| `two-orders` | 22 °C | 1,600 W of GPU heat | 2,000 W of GPU heat |
| `two-ceilings` | 22 °C | ceiling 35 °C (A2) | ceiling 28 °C (signature beat `twice-the-memory-less-room`) |
| `cool-hall` | 25 °C | in support | in support |
| `at-twenty-eight` | 28 °C | in support | at its ceiling; iDRAC warns, GPUs may lower power |
| `past-twenty-eight` | 30 °C | in support | out of support |
| `a2-edge` | 35 °C | at A2's maximum, no warning (38 °C) | out of support |
| `high-hall` | 26 °C at 1,800 m | ceiling 32 °C | ceiling 25 °C (slope assumed), out of support |

`POST /api/verdict` answers any GPU module, processor, inlet (10 to 45 °C)
and altitude (0 to 3,048 m): the ceiling and what sets it, Dell's cell text,
the margin, iDRAC's threshold, whether a warning is logged and whether Dell
says the GPUs may lower power, the GPU memory, the watts, and the other
module's ceiling in the same room. An unknown id is a 404; an inlet or
altitude out of range is a 422. `#build=<gpu>/<cpu>/<inlet>/<altitude>`
links one, for example `#build=80/7763/30/0`.

## Invariants (pinned in `backend/tests/`)

- At sea level the ceilings are 35 °C (ASHRAE A2 binds) and 28 °C (the
  500 W A100 80 GB row binds), and the 80 GB ceiling is exactly 7 °C below
  the 40 GB one at every altitude the twin accepts.
- The ceiling comes from `twinkit.restrictions.build_ceiling` over Table 33
  as a `Matrix` with four columns (A2, 30, 25, 20 °C); the matrix passes
  `assert_matrix_sourced`.
- Over every module, processor, inlet from 10 to 45 °C and four altitudes:
  in support means inlet at or below the ceiling; iDRAC warns from 28 °C
  with the 80 GB GPUs and 38 °C otherwise; "may lower power" is the 80 GB
  module at 28 °C or more; the 40 GB build is never warned while in support;
  the altitude slope is flagged as assumed exactly when it is applied to the
  28 °C cell (80 GB above 900 m).
- System watts = 4 x GPU TDP + 2 x CPU TDP + 450 W; every build is above one
  2,400 W supply, and the 400 W build with two 7763s is above ServeTheHome's
  "over 2.5kW". The 80 GB build adds exactly 400 W.
- The signature beat points at the `two-ceilings` step; the tour's one
  question comes on the beat before it and its answer is 28 °C.
- Engine and tour are pure (AST-checked); the trace is deterministic.

## Sourced, the twin's reading, estimated, not read

**Dell's Technical Guide, Rev. A02, December 2021** (the i.dell.com PDF,
downloaded and its text extracted on 2026-12-22):
- Table 1: two EPYC 7003, "Max TDP: 280 W", 8 channels at 2 DPC, up to 32
  DIMMs; "4x NVIDIA A100 SXM4 w/ NVLINK", "40 GB/400 W", "80 GB/500 W";
  "4 x 2400 W PSU", three redundancy policies (not redundant, PSU redundant,
  A/B grid redundant).
- Table 2: "NVIDIA A100 4-way SXM4 NVLINK GPU without switches"; 10 x 2.5-inch
  bays, up to 8 NVMe; up to 4 PCIe 4.0 slots, one OCP 3.0; 4U; 4 x 2400 W
  Platinum, 100 to 240 V.
- Table 3: twelve GPU fans at the front. Tables 17 and 18: the rear slots
  and which processor each hangs off.
- Table 7: the nine processors with cores and TDP. Table 10: 32 and 64 GB
  RDIMMs, 3200 MT/s at 1DPC and 2933 at 2DPC.
- Table 28: ASHRAE A2, 10 to 35 °C at or below 900 m, minus 1 °C per 300 m
  above. Table 29: 3,048 m maximum operating altitude.
- Table 33 and its notes: the 400 W A100 40 GB is Supported in every column;
  the 500 W A100 80 GB is Not supported at A2 and "Not supported (Max ambient
  support limit = 28 °C)" in the 30 °C column; "When the 80 GB GPUs are
  installed, the iDRAC sets the thermal warning threshold to 28 °C instead of
  the normal 38 °C"; at 28 to 32 °C "a warning message is logged. It is
  possible the GPUs may lower power consumption".
- Thermal air restrictions: "CPU TDP > 280 W are not supported"; "PCIe card
  TDP > 25 W is not supported" in A2; the 80 GB GPU "is not supported within
  ASHRAE A2. Maximum Ambient temperature supported is 28 °C".

**ServeTheHome review, 20 August 2021** (read as a summary): each GPU has
direct NVLink to the other three and a direct PCIe Gen4 link to a processor,
two per processor; six fans behind the drives and twelve at the front; four
2.4 kW Platinum supplies, the A/B advice and the 3+1 remark; "over 2.5kW
under load" with 400 W GPUs and two 7763s; 400 W at 35 °C and 500 W
needing a 28 °C data center. **StorageReview, 15 March 2021**: the
announcement date. **NVIDIA's A100 page**: "NVLink: 600 GB/s" per GPU, and
500 W only on the HGX A100-80GB custom thermal solution SKU.

**The twin's reading.**
- Table 32 is flattened in the extraction to one "Supported" beside seven
  processor rows; with Table 34 ("Supports all TDP") the twin reads it as no
  processor setting the room. Table 32 also lists a "64C 225W 2.05-2.15 GHz"
  part where Table 7 gives that clock as the 56-core 7663; the twin uses
  Table 7.
- Dell prints the altitude slope for A2 only. The twin gives the 30, 25 and
  20 °C columns the same 1 °C per 300 m, so at altitude the 80 GB ceiling is
  the twin's, and is labelled so wherever it binds.
- "Reaches 28 °C - 32 °C" is read as "28 °C or more" for the warning and the
  power note; iDRAC's 38 °C threshold is used for the 40 GB build.
- "A/B grid redundant" as two supplies per feed is ServeTheHome's advice, not
  a count Dell prints.

**Estimated.** The 450 W for everything but the GPUs and processors; the
inlet temperatures and times of the story; the use cases' model sizes and
rooms; the map's placement (after ServeTheHome's photographs).

**Not read, or left out.** Dell's spec sheet and Installation and Service
Manual (dell.com refused the fetch); the NVLink link count and bandwidth per
GPU pair; GPU performance when the GPUs lower power; PSU efficiency curves,
fan watts and acoustics; prices; the A3 and A4 classes (the guide gives only
A2); which PCIe cards draw more than 25 W.
