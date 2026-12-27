# IMP-026 DellProMaxPlus: fill the 64 GB memory block as the weights cross, and keep them there

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellProMaxPlus/frontend`

## Problem
The title of the trace page is "The weights never move". In `e2e/artifacts/DellProMaxPlus/tour-signature.png` the "64 GB dedicated AI memory" block is a flat purple rectangle and the NVMe block holding the model looks the same before and after. The trace has `weightsResidentGb` (0 until load, then the model size on every later step) and `linkGbps` (non-zero in exactly one step), as the docstring of `backend/app/engine.py` explains. The map uses only `linkBusy` to thicken the link (`DeviceView.tsx`, line 113).

## Proposed change
Inside the NVMe block, a small solid tile labelled "model, 61 GB" sits from the first step. Inside the 64 GB block, the area is a fill gauge: at load it fills to 61 of 64 of the block's height in a solid tone labelled "weights 61 GB", leaving a visible thin band at the top labelled with the remainder. During the load step a train of small squares runs from the NVMe tile across the PCIe column into memory. On every later step the fill stays exactly as it is while the NPU blocks light and the link draws dashed and empty, with "0 Gb/s" printed on it. The stored copy stays on the SSD, since loading copies the file rather than moving it.

Under reduced motion there are no squares: the load step shows one static arrow with "61 GB". The map is dark in both themes, and the fill is bounded by a line so it does not rely on colour.

## Implementation steps
1. In `DeviceView.tsx`, accept `residentGb`, `memoryGb` and `linkGbps` from `App.tsx`.
2. Draw the fill behind the existing region label, then the SSD tile and the link value.
3. Read the memory size from the anatomy or catalog field that already states 64 rather than typing it in the view.
4. Add a unit test for fill height at each step.

## Acceptance criteria
- Fill height over block height equals `weightsResidentGb / 64` at every step.
- The fill never decreases across the trace.
- The "0 Gb/s" label appears on every step where `linkGbps` is 0 after load.
- `scripts/smoke.sh DellProMaxPlus` passes.

## Risks
TI-015 questions whether the model size the twin quotes fits in 64 GB under its own size-per-weight figure. This drawing shows whatever the engine says, so settle that item first or expect to redraw the number.
