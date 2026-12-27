# IMP-029 NvidiaTriton: draw each request as a token in the queue, the batcher and the GPU, in both lanes

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** L
- **Scope:** `NvidiaTriton/frontend`

## Problem
The page says requests wait a little so they can ride together. In `e2e/artifacts/NvidiaTriton/step-2.png` one request is queued in the batched lane and one is executing in the unbatched lane, yet "Scheduler queue", "Dynamic batcher", "Model instance" and both lower boxes are empty. The trace carries `queued`, `executing`, `batchOnGpu`, `singleQueued`, `singleExecuting` on every step; `PipelineView.tsx` draws none of them.

## Proposed change
A request is a small square. In the top lane, queued squares stack inside the scheduler queue; at the dynamic batcher they sit in a tray of eight slots (the twin's maximum batch size), with a thin ring around the tray showing how much of the 2 ms delay has passed for the oldest one; executing squares move into the model instance as one joined group with an outline around it, so a batch of 1 and a batch of 8 look clearly different. In the lower lane, the same squares queue and enter the instance one at a time.

Counts beyond what fits are written as "+19". Served requests collect as a number at the right of each lane. On the burst step the top lane shows groups of eight leaving while the lower queue stands tall, which is the comparison the page argues for.

Squares slide between stations between steps, 250 ms; under reduced motion they jump. Lanes are told apart by position and their existing labels, not colour.

## Implementation steps
1. In `PipelineView.tsx`, accept a `load` prop with the queued, executing, batch and served figures for both lanes.
2. Add a pure layout helper for stacking squares in a rectangle with overflow count.
3. Derive the ring from the step's batcher hold time if the state has it for the current request; otherwise omit the ring rather than inventing it.
4. Apply to the compare view as well, which reuses the component.

## Acceptance criteria
- At every step, squares plus overflow in each station equal the matching trace fields.
- A batch on the GPU is one outlined group of `batchOnGpu` squares.
- Empty stations at step 0 and after drain.
- `scripts/smoke.sh NvidiaTriton` and `--keyboard` pass.

## Risks
`maxBatcherHoldUs` is a running maximum, not the current wait, so the ring may need a new engine field and a golden update. The queue-overflow scenario has a queue limit; its limit line belongs on the queue box and should be checked for collision.
