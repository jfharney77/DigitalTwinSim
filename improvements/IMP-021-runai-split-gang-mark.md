# IMP-021 NvidiaRunAI: replace the unreadable "a gang here spans servers" line with a linking mark

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `NvidiaRunAI/frontend`

## Problem
In `e2e/artifacts/NvidiaRunAI/step-6.png` all four node boxes carry the same caption, "a gang here spans servers", at the bottom edge. It is drawn at `fontSize={1.05}` map units (`NvidiaRunAI/frontend/src/components/PoolView.tsx`, around line 260), touches the GPU cells above it and is not legible at the screenshot's size. Repeated four times, it also fails to say which cells belong to which split job: the dashed outlines around cell groups look alike.

## Proposed change
Remove the per-node sentence. Each job split across servers gets one bracket under the node row: a thin line in the project's colour running from the node holding its first part to the node holding its last, with a short upright tick into each part. Brackets for different jobs stack in separate lanes in the space between the node boxes and the "Shared storage" bar. The job's GPU count is printed once at the middle of its bracket ("8 GPUs, 2 servers"). A job held by one server has no bracket, so switching "Placement by server" to "Best fit by server" visibly makes brackets vanish.

Hovering or focusing a bracket brightens that job's cells and dims the others. Project colour is backed by the printed count, so colour is not the only carrier. Nothing moves.

## Implementation steps
1. In `PoolView.tsx`, group the step's GPU cells by `jobId` and node, and keep jobs present on more than one node.
2. Assign lanes greedily by node span; draw bracket, ticks and count.
3. Delete the `gang-split-label` text and its style; keep the sentence as the bracket's accessible name.
4. If more than two lanes are needed, lower the storage bar in `backend/app/anatomy.py` or cap the lanes and note "+N more".

## Acceptance criteria
- Number of brackets at each step equals the number of jobs whose GPUs sit on two or more nodes (test over the trace for each placement setting).
- No text on the node row is below 1.3 map units.
- A placement with no split jobs draws no bracket.
- `scripts/smoke.sh NvidiaRunAI` and `--keyboard` pass.

## Risks
The placement alternatives are served separately from the trace; confirm each one carries per-GPU node assignments in the shape the trace uses before relying on the same grouping code.
