# DCI-020 Settle the eight NVIDIA traces their own sources undercut

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

The November re-verification of the twenty NVIDIA twins left eight twins
playing a trace that their own `VERIFICATION.md` undercuts, each with copy that
admits it. CLAUDE.md calls rebuilding them "an open decision". This item turns
that open decision into eight explicit verdicts (rebuild, relabel, or show
both), records them in one table, and carries them out, so no twin's headline
number rests on a figure its sources contradict without saying which one the
learner should believe.

## Motivation

A twin's value is that its trace is the mental model. When the copy says
"NVIDIA's own figure is different", a learner gets two models and no guidance.
Fixing the copy one twin at a time has already happened; what is missing is a
decision per twin and a test that keeps the decision. It is cheaper now, while
`VERIFICATION.md` is fresh (2026-11-27), than after more labs and course pages
quote the current numbers.

## Current state

From CLAUDE.md on `add-ai-factory-twins` ("Read before trusting an NVIDIA
twin's numbers"), each with its own `VERIFICATION.md`:

| Twin | What the trace does | What its sources say |
|---|---|---|
| `NvidiaJetsonAGXThor` | Closes its control loop only with one developer's 41 ms figure | NVIDIA's own figures are 92 ms and 35.6 ms (`VERIFICATION.md` cites Isaac GR00T's deployment README: 92 ms on Thor, 31 ms on RTX 5090) |
| `NvidiaReflex` | Sums latency stages | NVIDIA says the stages overlap |
| `NvidiaGSync` | Uses a 48 Hz variable-refresh floor | The shipped Pulsar monitors do not behave that way |
| `NvidiaConnectX8` | 1.5 s memory registration | NVIDIA says "up to milliseconds" |
| `NvidiaGraceCPU` | Shows a memory module swap | NVIDIA claims the memory needs no field service |
| `NvidiaDLSS` | Frame-generation cost | Below NVIDIA's published figures |
| `NvidiaBlueField3` | Zero Trust reset | Not drawn |
| `NvidiaVeraRubinNVL72` | Tray layout | Differs from the OCP MGX rack and tray specification rev 1.2.0 |

- `future_enhancements/42` (built for the NVIDIA twins 2026-11-27) did the
  re-verification and the copy fixes, not the trace decisions.
- `future_enhancements/26` (failure scenarios for the NVIDIA twins, proposed)
  adds scenarios; it does not revisit existing traces.
- DCI-015 checks that the same product has the same number across twins; this
  item is about a twin's trace against its own sources. No overlap.

## Proposed design

For each twin, choose one verdict and record why:

- **Rebuild**: change the trace to the primary source's figure. Right when
  the source is NVIDIA's own and the twin's lesson survives the change.
- **Relabel**: keep the trace, but name it as a scenario ("one developer's
  setup", "an older monitor") on screen, in the hero counter's caption, and in
  the tour, not only in an InfoDot.
- **Both**: play the primary-source trace by default and the current one as a
  counterfactual toggle, using the pattern `future_enhancements/12`
  (side-by-side counterfactual) introduces.

Suggested starting verdicts, for John to confirm or change:

| Twin | Suggested verdict | Reason |
|---|---|---|
| Jetson AGX Thor | Both | NVIDIA's 92 ms breaks the loop the lesson is about; showing why is the lesson |
| Reflex | Rebuild | Summing overlapping stages is a model error, not a scenario |
| G-SYNC | Relabel or Both | Depends whether any shipped monitor uses the 48 Hz floor |
| ConnectX-8 | Rebuild | 1.5 s against "milliseconds" is three orders off |
| Grace CPU | Relabel | A module swap is a counterfactual against NVIDIA's claim; say so up front |
| DLSS | Rebuild | Use NVIDIA's published cost |
| BlueField-3 | Rebuild (draw the reset) | Missing beat, not a contradiction |
| Vera Rubin NVL72 | Rebuild | OCP rev 1.2.0 is a primary document |

Record the final table in `docs/NVIDIA_TRACE_DECISIONS.md` (one row per twin:
verdict, source, date, who decided), and link each twin's `VERIFICATION.md`
to its row.

## Implementation steps

1. Re-read each of the eight `VERIFICATION.md` files and the cited primary
   sources; write the decision table with the suggested verdicts.
2. Ask John for the eight verdicts (the table is the question).
3. For each Rebuild: change the engine constants, update pinned tests,
   recompute labs, tours and `Learn/` pages that quote the number.
4. For each Relabel: move the caveat into the hero caption and the first tour
   beat.
5. For each Both: add the counterfactual input (default = primary source).
6. Add a test per twin that reads its decision row and asserts the trace's
   headline figure matches the decided source.
7. Root `pytest`, the frontend builds, the smoke routes for the eight twins.

## Acceptance criteria

- `docs/NVIDIA_TRACE_DECISIONS.md` has a row per twin with a verdict John
  chose.
- No twin's default trace uses a figure its `VERIFICATION.md` marks as
  contradicted by a primary source, unless its row says Relabel and the
  screen says so above the fold.
- The CLAUDE.md "Read before trusting an NVIDIA twin's numbers" paragraph can
  be reduced to a pointer to the decision table.

## Effort estimate with reasoning

L (1 to 2 days). Eight twins, each a small change, but each rebuild moves
pinned tests, labs and possibly course pages, and the Jetson and G-SYNC cases
need reading the sources again to decide. The decision step is short but waits
on John.

## Risks

- Rebuilding Jetson Thor may make its loop fail to close, which is the point
  of the Both verdict; do not tune other constants to rescue it.
- Some NVIDIA frontends and `main.py`/`models.py` files are in the in-flight
  Visual set's no-touch zone (spec 24 added a `viz` field); sequence after it.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `docs/NVIDIA_TRACE_DECISIONS.md`, each twin's `trace_decision.json`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built, verdicts await the owner. Differs from this spec or still missing: Six rebuilt (Jetson Thor, Reflex, ConnectX-8, DLSS, BlueField-3, Vera Rubin), two relabelled (G-SYNC, Grace). Each verdict is the spec's suggestion, carried out. The eight verdicts are the spec's suggestions, carried out, and still await John's confirmation.
