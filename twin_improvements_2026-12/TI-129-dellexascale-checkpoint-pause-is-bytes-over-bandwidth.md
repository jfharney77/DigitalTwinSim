# TI-129 DellExascale: a checkpoint pause is bytes divided by write rate, and the trace's 60-second stage at 4.5 TB/s would write 270 TB
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The checkpoint step states a rate, a duration and a model size that cannot
all be true. Carry the checkpoint's size as data, derive the duration from
it, and show the division.

## Current state
- `DellExascale/backend/app/engine.py` step 5: `throughput_gbps=36000` (4.5
  TB/s), `elapsed_seconds=90`, `cycle_cost=5`.
- Step 6 starts at `elapsed_seconds=150`, so the checkpoint lasts 60 s.
- 4.5 TB/s for 60 s is 270 TB. The step's own prose says "a trillion-parameter
  model's state is terabytes". A 12 TB state (10^12 parameters, 12 bytes each
  with optimizer state, an estimate) takes about 2.7 s at 4.5 TB/s.
- The 6 TB/s on step 4 is attributed to Dell as a read figure. The 36,000
  Gbps write figure is given no source in the step or in `catalog.py`.
- `elapsed_seconds` is described as seconds since the job attached, so a
  reader can do the subtraction.

## Proposed design
- Engine constants `CHECKPOINT_TB` (12, illustrative) and
  `CHECKPOINT_WRITE_GBPS` (labelled illustrative unless a Dell write figure is
  found). Duration is `bytes * 8 / rate`, rounded up to whole seconds, plus
  an illustrative quiesce and commit allowance that is its own named constant.
- Optional fields on the checkpoint state only: `checkpoint_tb`,
  `checkpoint_seconds`.
- Later steps keep their order; `elapsed_seconds` is recomputed from the
  stage durations.
- `DataCounters` shows "12 TB / 4.5 TB/s = 2.7 s" on that step, and the same
  state written at 0.5 TB/s (a single-controller style figure, labelled a
  comparison, not a product) = 24 s.
- `cycle_cost` stays: it is UI dwell. Its comment and the test that calls the
  checkpoint "the longest stage" are reworded to say dwell, not seconds.
- Copy at all five levels says the pause is short because the write fans out,
  and keeps the point that it is overhead while it runs.

## Implementation steps
1. Add the constants and compute steps 5 to 7 from them.
2. Add the identity test.
3. Update step text, tour beat if it names a duration, `README.md` and
   `CLAUDE.md`.
4. Accept the golden change with this reason.

## Acceptance criteria
- A test asserts `throughput_gbps / 8 / 1000 * write_seconds >= checkpoint_tb`
  and that the excess is under one second of writing.
- Changing `CHECKPOINT_TB` changes the step's duration and the later
  `elapsed_seconds`, and nothing else.
- Every phase, region set and tour `trace_cursor` is unchanged.
- No prose names a duration that differs from the field.

## Sources to confirm
- Any Dell statement of Lightning File System write throughput per rack or
  per rack unit. If none, the write rate is labelled an estimate in the
  catalog as well.
- The bytes-per-parameter figure depends on precision and optimizer; state
  the assumption beside the number.

## Risks
- Real checkpoint pauses are often dominated by gathering state from GPUs and
  by metadata, not by the storage write. The twin should say the figure is
  the storage write alone.
- `Learn/course.js` may quote the step's numbers; search it and run
  `pytest Learn`.
