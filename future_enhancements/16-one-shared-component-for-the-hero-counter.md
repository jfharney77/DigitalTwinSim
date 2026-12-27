# 16. One shared component for the hero counter

- **Category:** Visual
- **Effort:** small (a day or two)
- **Status:** built 2026-12-03 — `HeroCounter`, `HeroCounterRow` and `TraceHeroCounters` are in `packages/twin-ui/src/components/herocounter/` and replace the hand-written hero rows in the counters panel of all twenty `Nvidia*` twins. Each twin declares its counters in `backend/app/viz.py` (`twinkit.viz.HeroCounterSpec`: field, expected value, meaning, counterfactual field), and the value, history and counterfactual are read from the trace. Left out: the Dell twins, and a counterfactual for the twelve NVIDIA twins whose trace steps carry no counterfactual field for the counter.

## Problem

The counter that "exists to be zero" is the centre of every newer twin, and each frontend draws it its own way: a table cell here, a bold number there. A reader moving between twins does not learn to look for it.

## Proposal

Add `HeroCounter` to `packages/twin-ui`: the value, its unit, a one-line statement of what it would mean if it were not zero, the counterfactual value beside it, and a sparkline over the trace.

## Design notes

- Props are data: `{label, value, expected, counterfactual?, history[]}`.
- When `value != expected` the component changes shape as well as colour, so it reads without colour vision.
- Adopt in the twenty NVIDIA twins first; they are the most uniform.

## Acceptance checks

- A gallery page in `packages/twin-ui` shows the zero, non-zero and counterfactual states.
- The counter has an accessible name that includes its value and what it means.

## Risks and open questions

- Some twins have two or three hero counters; the layout must take a short row of them.
