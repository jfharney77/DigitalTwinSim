# DCI-260 Derive DellPowerEdgeR770's memory-training time from the DIMMs fitted: channels train in parallel and ranks one after another, so the trace's fixed 120 s becomes about 45 s for 16 single-rank DIMMs, 70 s for 16 dual-rank and 120 s for all 32 dual-rank, and a reboot that reuses saved training takes about 10 s, which is about 22 minutes a year per server on a monthly patch cycle (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The R770 trace's longest stage is DDR5 memory training: 120 s (from
92 s to 212 s), `cycle_cost` 6, "32 slots, ~120 s (illustrative)". It is
the same for every build, so the twin cannot say what a reader most
often asks: why does this server take so long to boot, and what would
make it faster?

This item replaces the constant with a small model built from the
memory population:

- The R770 has two sockets with eight DDR5 channels each and two slots
  per channel (32 slots; the README's 16 channels).
- Channels train in parallel; within a channel each rank is trained in
  turn.
- T_train = T_fixed + t_rank × (ranks per channel, worst channel).
- A warm reboot with unchanged memory can reuse saved training results
  (the memory reference code's fast path; the Dell BIOS setting name is
  to be confirmed), so T_train becomes T_fast.

With estimates T_fixed = 20 s, t_rank = 25 s, T_fast = 10 s, chosen so
that the trace's own case (32 dual-rank DIMMs, four ranks per channel)
gives its 120 s:

| Population | Ranks per channel | Training (s) |
|---|---|---|
| 16 × single-rank (1 DIMM per channel) | 1 | 45 |
| 16 × dual-rank (1 DIMM per channel) | 2 | 70 |
| 32 × dual-rank (2 DIMMs per channel) | 4 | 120 |
| any, warm reboot with saved training | n/a | 10 |
| any, after a DIMM change | as above | full |

On a monthly patch cycle (12 reboots a year), the full build trains for
24 minutes a year against 2 minutes with saved training: about 22
minutes per server, or about 180 server-hours a year across 500 servers.
A DIMM swap invalidates the saved results, which ties back to the twin's
inventory step: iDRAC10 identifying a changed module is what forces a
full training.

## Motivation

- It turns the trace's longest constant into a result that depends on
  the order, which is the twin's style elsewhere (the R6725's
  processor-picks-the-coolant).
- It answers a common operator question with a choice they control
  (population, fast-boot setting).
- It links two steps already in the trace: inventory and training.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeR770/backend/app/engine.py`: the `post` memory step at
  `elapsed_seconds` 212 after `poweron` at 92 (120 s), host 420 W,
  `cycle_cost` 6; the copy says "DDR5 training across 16 channels, 32
  slots, up to" and "~120 s (illustrative)".
- `DellPowerEdgeR770/backend/app/catalog.py`: memory options exist, but
  no population is an input to the trace.
- `GET /api/poweron` takes no query.

## Proposed design

1. **`backend/app/training.py` (pure):** `Population(dimms_per_channel,
   ranks_per_dimm, channels_filled)`; constants `T_FIXED_S`,
   `T_PER_RANK_S`, `T_FAST_S`, each tagged estimate;
   `training_seconds(pop, warm=False)`; a `DEFAULT` that reproduces 120 s.
2. **Engine:** `simulate(population=DEFAULT, warm=False)` computes the
   memory step's duration and every later `elapsed_seconds` from it; the
   default trace's numbers stay identical (golden unchanged).
3. **API:** `GET /api/poweron?dimms=16|32&ranks=1|2&warm=0|1`; unknown
   values are a 404, never a guess.
4. **Page:** a population picker on the power-on controls and a small
   table of the four cases; a "reboots a year" input that shows minutes
   saved by the fast path.

## Implementation steps

1. Look for Dell's R770 documents on memory population rules and any
   BIOS setting that keeps training results, and for Intel's published
   guidance on DDR5 training time; record what is found, keep the rest as
   estimates.
2. Write `training.py` with tests: the default gives 120 s; time rises
   with ranks per channel; warm is shorter than any cold case; half-filled
   channels do not reduce the worst channel's time below its own ranks.
3. Thread the duration through `simulate()`; assert the default trace is
   byte-identical to the golden.
4. Controls and table on the page; one tour line on "why big-memory
   servers boot slowly".

## Acceptance criteria

- The default trace and golden are unchanged.
- Every training time on the page derives from `training_seconds()`.
- The estimates are labeled as estimates on the page and in the API.

## Effort estimate with reasoning

M (about 4 to 5 hours): one pure function, a parameter threaded through
the engine's later timestamps, an endpoint query and a picker.

## Risks

- Real training time depends on platform firmware, speed bin and
  margining options, not only ranks; the model is a mental model and
  must say so.
- The fast path's name and behaviour on Dell's BIOS need confirming; the
  copy should not name a setting until it is found.
- Re-timing the later steps must not move any of the trust-before-power
  invariants; the tests already pin their order.

## Status history

- 2026-12-12: Proposed (20:00 ET slot). Step times read from
  `DellPowerEdgeR770/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); T_fixed, t_rank and T_fast are estimates fitted to the
  trace's 120 s; the yearly figures are this item's arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
