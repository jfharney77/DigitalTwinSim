# DCI-016 Draw the roofline in the GPU twin's Counters panel

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-04

## Summary

The GPU twin's Roofline card prints intensity, ridge point and regime, and its
own help text says "This page does not draw the graph." Draw it: a small log-log
chart with the sloped memory roof, the flat compute roof, the ridge, the
current workload as a dot, and faint dots for the other tile sizes, so the
learner sees tiling slide the dot up the roof instead of reading two numbers.

## Motivation

The roofline is a picture by nature; the whole lesson is where a point sits
relative to a bend. The card already explains the picture in words at three
reading levels and then apologises for not showing it. Three existing features
would read better on a chart than as text:

- Tiling (spec_03/04): shrinking T lowers arithmetic intensity, so the dot
  slides left down the memory roof.
- Tensor mode (spec_23): the compute roof rises and the ridge moves right by
  the dtype multiplier, while the dot stays put ("only tiling moves the dot").
- LLM decode (spec_26): the per-token intensity falls as the KV cache grows and
  crosses the ridge; a moving dot makes the regime flip visible.

## Current state

- `GPU/frontend/src/components/Counters.tsx` (662 lines). The "Roofline
  (illustrative)" heading (around line 388) carries an `InfoDot` whose novice,
  standard and expert texts each say the page does not plot the roofline. Below
  it: the `regime` stat, a tensor-mode note ("The ridge point moved right
  ×{tensorMult}; only tiling moves the dot") and `joules/MAC`.
- The data is already on the wire: `Summary` in `GPU/backend/app/models.py`
  carries `arithmetic_intensity`, `ridge_point`, `regime`, `bytes_moved`,
  `load_cycles_total` and `compute_cycles_total`; `analyze()` in
  `GPU/backend/app/engine.py` derives the ridge as
  `effective_macs_per_cycle / bytes_per_cycle`.
- The LLM decode read-out (`llm.intensity`, lines 299 to 343) already compares
  per-token intensity with `summary.ridgePoint` in text.
- `GPU/spec_15_measured_roofline.md` anticipates a chart: it says to draw a
  dashed "measured" roof "if a roofline chart exists by then". None exists.
- `main` has the same card in `frontend/src/components/Counters.tsx` (spec_04
  only, no tensor or decode notes).
- Checked against `future_enhancements/10`, `14` and `24` (Sankey, cost-wide
  timeline, drawn trace numbers) and `physics_specs/VISUAL_IMPROVEMENTS*.md`:
  none draws a roofline. DCI-005 (autotuner) sweeps tile sizes but draws no
  chart; this item can reuse its sweep.

## Proposed design

Chart, about 300 × 180 px, inside the Roofline card, above the stats:

- Axes: x = arithmetic intensity I (MACs per byte), y = attainable throughput
  P (MACs per cycle), both log2. Range fixed per profile: x from I_min/2 to
  4 × ridge, y from P_min/2 to 2 × compute roof, so the frame does not jump
  while the user drags the tile slider.
- Roofs: `P(I) = min(macs_per_cycle_eff, bytes_per_cycle × I)`. A solid
  polyline in the profile's accent token. The ridge gets a small tick and the
  label "ridge {ridgePoint}".
- Current workload: a filled dot at `(I, min(roof))`, coloured by regime
  (memory or compute token from the shared palette), with a 200 ms ease when it
  moves.
- Other tile sizes: hollow dots for each tile size the Controls slider offers,
  labelled "T=2", "T=4" and so on; the selected one is the filled dot. These
  need the intensity per tile size, which the frontend cannot compute without
  duplicating `analyze()`. Add a pure `roofline_points(profile, workload) ->
  list[RooflinePoint]` in `engine.py` (each point is `analyze()` at one tile
  size; N is at most 64 so this is trivial), returned as an optional
  `Summary.tile_points`. If DCI-005 lands first, reuse its sweep instead.
- Tensor mode: draw the scalar compute roof as a faint dashed line under the
  raised tensor roof, so "the ridge moved right ×k" is literally visible.
- LLM decode: a small trail of the last per-token dots, fading, so the
  crossing of the ridge reads as motion.
- spec_15 hook: when a `stream_gbps` measurement exists, a dashed "measured"
  memory roof, as spec_15 asked for.
- Copy: rewrite the three InfoDot texts so they describe the chart instead of
  apologising for its absence. Keep "illustrative" in the heading.
- Accessibility: `role="img"` with an `aria-label` that states the regime and
  the numbers, matching `future_enhancements/17`'s pattern.

## Implementation steps

1. Backend: add `RooflinePoint` (`tile_size`, `arithmetic_intensity`,
   `attainable_macs_per_cycle`) and optional `tile_points` on `Summary`; write
   `roofline_points()` as a pure function in `engine.py`.
2. Tests in `GPU/backend/tests/test_bandwidth.py`: one point per offered tile
   size; the point at the selected tile size equals `analyze()`'s intensity;
   intensity is non-increasing as T shrinks; every point lies on or under the
   roof; tensor mode leaves intensities unchanged and only raises the roof.
3. Mirror the types in `GPU/frontend/src/types.ts` (camelCase check by hand,
   per CLAUDE.md's alias gotcha).
4. Add `RooflineChart.tsx` beside `Counters.tsx`; render it in the card.
5. Rewrite the InfoDot copy at all three levels.
6. Port the minimal version (roofs, ridge, one dot) to `main`'s
   `frontend/src/components/Counters.tsx` only if John wants `main` kept in step.
7. `npm run build`, then the GPU smoke route.

## Acceptance criteria

- The chart's dot sits exactly on the roof at `summary.arithmeticIntensity`,
  and on the sloped part if and only if `regime` is memory.
- Dragging the tile size moves the filled dot along the hollow-dot row; the
  frame does not rescale.
- Tensor mode moves the ridge right by `tensorMult` and leaves every dot's
  x position unchanged.
- In LLM decode the per-token dot crosses the ridge on the same token where the
  text read-out says the regime flipped.
- Old requests without `tile_points` still render (chart without hollow dots).
- The backend suite and the GPU frontend build pass.

## Effort estimate with reasoning

M (about 4 to 6 hours). One pure backend function with tests, one SVG
component of perhaps 150 lines, and copy edits at three reading levels. The
maths is already in `analyze()`; the work is layout and keeping the axes stable.

## Risks

- `GPU/frontend/src/` is inside the in-flight Visual set's no-touch zone
  (CLAUDE.md, "In flight right now"). Build after that work lands, and use the
  palette and legend tokens from `future_enhancements/22` rather than new
  colours.
- The units are illustrative; the chart must not suggest real TFLOPS. Keep the
  axes in MACs per cycle and MACs per byte, never FLOP/s.
- Adding a field to `Summary` touches a shared response model; keep it optional
  so persisted requests and the compare pane (spec_11) stay valid.

## Status history

- 2026-12-04: Proposed.
- 2026-12-04 20:00 ET check: still Proposed. The Visual set landed on `add-ai-factory-twins` (`aef1dbd`, merged at `41255e5`) without building this item, so any wait on it is lifted. twin-ui now has chart components (`packages/twin-ui/src/components/charts/`, from `future_enhancements/24`); draw the roofline with them.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `GPU/frontend/src/components/RooflineChart.tsx`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: No "measured" dashed roof: the profiles carry no figure to convert honestly.
