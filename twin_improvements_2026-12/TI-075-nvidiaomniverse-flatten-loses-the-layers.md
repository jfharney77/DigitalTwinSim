# TI-075 NvidiaOmniverse: flattening the stage keeps today's values and throws away the ability to change them back or update beneath them
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
Teams hand off a "single USD file". The scenario flattens the composed stage at the
`resolve` step and then repeats the trace's last two moves against the flat file. Muting
the review no longer brings 1.5 m/s back, and the CAD tool's re-export no longer changes
the mass from 250 to 262 kg. Flattening is the one operation that breaks the twin's
promise that nobody's opinion is destroyed.

## Current state
`NvidiaOmniverse/backend/app/anatomy.py` (around line 590) says in prose that a stage
can be written to one flattened file and that doing so discards what the twin is about.
`engine.py` has `overwrite_counterfactual` and `exchange_counterfactual`; `scenarios.py`
is a missing reference; `variants.py` covers variants and payloads. No code flattens
anything, so the sentence is never demonstrated.

## Proposed design
Add `flatten(disk, root, muted) -> Layer` to a new pure module `flatten.py`: for every
prim on the composed stage, write each attribute's winning value as a local opinion in
one layer with no sublayers, references or variant sets. A scenario `flattened-handoff`
on the existing scenario route:
1. The happy path up to `resolve` (0.5 m/s).
2. `flatten`: a new file appears; its owner is whoever ran it.
3. Mute the review: the layered stage returns 1.5, the flat stage stays 0.5.
4. CAD re-exports 2.5 m/s and 262 kg: layered reads mass 262, flat reads 250.
Each step carries both readings. A counter `opinionsDiscarded` counts authored opinions
on the composed prims minus values kept. The map draws the flat file as a box with no
stack under it. Default trace unchanged.

## Implementation steps
1. Read OpenUSD's `UsdStage::Flatten` page and note what it keeps (it flattens arcs;
   variant sets and unloaded payloads are not carried).
2. Implement `flatten` over the engine's `resolve`.
3. Add the scenario, leveled copy and `tests/test_flatten.py`.
4. Where OpenUSD is installed, extend `tests/test_usd_parity.py` to compare with
   `Stage.Flatten()`.

## Acceptance criteria
- Before any edit, the flat stage and the layered stage agree on every attribute of
  every prim.
- After mute, speed reads 1.5 layered and 0.5 flat.
- After the update, mass reads 262 layered and 250 flat.
- `opinionsDiscarded` equals the count recomputed in the test, and is above zero.
- No source layer's digest changes by the act of flattening.

## Sources to confirm
OpenUSD's documentation for flatten behaviour is to be confirmed, as is how each
Omniverse application exposes it. File names, values and times stay illustrative.

## Risks
The resolver is a subset, so a flatten over it omits inherits, specializes and time
samples; say so. Do not imply flattening is wrong: it is the right choice for a frozen
delivery, and the last step should say when.
