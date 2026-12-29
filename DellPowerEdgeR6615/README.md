# Dell PowerEdge R6615: twelve slots, one decision

A 1U, one-socket server for 4th-generation AMD EPYC. The processor has twelve
memory channels and the board has twelve DIMM slots, one on each. Filling them
fixes the bandwidth ceiling at 460.8 GB/s, from 192 GB to 3 TB, so module size
is the only capacity choice. The price is growth: a full board has no slot to
add to, so doubling it means taking all twelve modules out.

```bash
scripts/dev.sh DellPowerEdgeR6615        # backend :8173, frontend :5346
```

Its siblings tell other stories. `DellPowerEdgeR6715` has two slots per channel
and slows when the second is used. `DellPowerEdgeR7615` has the same memory
layout and is about the speed printed on the DIMM; this twin mentions that once
and is about size and growth.

## The traces: `GET /api/populate`

| Phase | Board | Capacity | Ceiling |
|---|---|---|---|
| `one-module` | 1 x 16 GB | 16 GB | 38.4 GB/s |
| `half-the-channels` | 6 x 64 GB | 384 GB | 230.4 GB/s |
| `twelve-small` | 12 x 16 GB | 192 GB | 460.8 GB/s |
| `twelve-default` | 12 x 64 GB | 768 GB | 460.8 GB/s |
| `twelve-dense` | 12 x 128 GB | 1,536 GB | 460.8 GB/s |
| `twelve-largest` | 12 x 256 GB | 3,072 GB | 460.8 GB/s |
| `cores-share` | the same, 128 cores | 3,072 GB | 3.6 GB/s a core |
| `beside-the-successor` | 12 x 128 GB | 1,536 GB | R6715: 499.2 or 384.0 |

The signature tour beat, `capacity-has-one-knob`, points at `twelve-largest`.
The trace is a sequence of builds, so it carries no clock.

Two more stories take the same 768 GB server to 1,536 GB (`?scenario=<id>`,
`#scenario=<id>`; `GET /api/scenarios` lists them, an unknown id is a 404):

| Scenario | Bought as | Until it grows | To grow |
|---|---|---|---|
| `outgrow` | 12 x 64 GB | 460.8 GB/s | all 12 modules out, 12 in |
| `room-to-grow` | 6 x 128 GB | 230.4 GB/s | 6 in, none out |

`POST /api/board` answers for any board the reader picks: capacity, ceiling,
share per core, the least work that doubles it, and the heat sinks Dell's page
allows. `GET /api/contrast` is the chart's data: every full board here and on
the R6715.

## Invariants (pinned in `backend/tests/`)

- The ceiling depends on how many modules are fitted and never on their size;
  it is 460.8 GB/s for all six sizes at twelve.
- `twelve-largest` has sixteen times the capacity of `twelve-small` and the
  same ceiling.
- The table in the specification this twin was built from is checked by hand.
- Both growth stories start at 768 GB and end at 1,536 GB and 460.8 GB/s; one
  removes twelve modules, the other none.
- Growth reaches exactly twice the capacity, or says it cannot, for all 72
  boards; modules come out only when the empty slots cannot hold the addition.
- The R6715's figures are read from that twin's engine in a separate
  interpreter, and the test fails if either side moves.
- The smaller heat sink is offered only at 240 W or less.
- Every cell of Dell's thermal matrix matches a second, separate transcription.
- No 240 W or 300 W processor ever needs liquid; every 400 W one does in the
  ten-drive SAS cage.
- A module size that was not read today says so in the API and on the page.
- Engine, product data and tour are pure (AST-checked).

## Sourced, derived, quoted, unread

**Read on dell.com, 2026-12-19, through a summarising fetch** (the US and India
shop pages): the twelve slots, the 3 TB maximum, 4800 MT/s, the 16, 32 and 64
GB modules at 5600 MT/s with a 6400 option, 21 processors with cores and watts,
the two heat sinks and the 240 W line, the fans, drive bays, PCIe slots, power
supplies, size and weight.

**Arithmetic.** The ceiling is channels with a module x 4800 MT/s x 8 bytes.
The time to read everything once is capacity over ceiling. Neither is a
measurement. The 256 GB module is 3 TB over twelve slots.

**From a search engine's excerpt of Dell's manual.** An odd number of DIMMs is
allowed, and an uneven board loses performance by an amount it does not give.
The twin therefore shows the arithmetic ceiling of an uneven board as an upper
bound, with that warning. (The R7615 twin shows no figure at all for one.)

**Quoted, not read again.** The 96 and 128 GB modules, the rule that all
modules must be the same size, and the "3076 GB" in Dell's memory table come
from the specification, whose author read the manual on 2026-12-12. Twelve 256
GB modules are 3,072 GB, which is what the twin shows.

**The thermal restriction matrix, read as drawn** (dell.com, opened in a
browser 2026-12-29). `backend/app/thermal.py` holds Tables 2 and 3 on
`twinkit.restrictions.Matrix`: 19 processor rows and 6 module sizes against 10
drive arrangements, and the GPU table. `GET /api/thermal` serves the table and
`POST /api/thermal` answers for one processor, module size, cage and GPU
choice: an inlet limit, "needs direct liquid cooling" or "not supported", with
the part that decides. Three things to know: a row is Dell's cTDP band, above
the shop page's watts; the page prints 21 cores for the EPYC 9274F where the
shop page says 24; and it gives no temperature for a build that needs liquid.
The separate rules for 40 °C and 45 °C rooms are quoted, not modelled.

**The twin's own.** Where the blocks sit on the map, the order slots are filled
in (A1 upward), the two growth stories, and the year, 2023, which no page read
states.

**Two figures that differ.** Dell's US page lists the EPYC 9754 at 360 W. The
manual's matrix lists it in its 400 W rows, a configurable limit.

## What it leaves out

Measured bandwidth, NUMA settings, module rank, prices, GPUs, drive and network
throughput, and power sizing.
