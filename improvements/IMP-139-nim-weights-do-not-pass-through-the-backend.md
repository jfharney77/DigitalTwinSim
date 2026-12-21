# IMP-139 NvidiaNIM: route the download and GPU-read arrows around the inference backend, not through it

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `NvidiaNIM/frontend`

## Problem
At the twin's longest step, `e2e/artifacts/NvidiaNIM/phase-select.png` shows a heavy yellow arrow from "Model download" to "Model cache" running straight down through "Inference backend (vLLM) on loopback :8001", over the digits of the port number, while that box says "not started". The picture says the weights pass through a server that is not running. The restart step has the same fault on the other side: in `phase-restart.png` the GPUs-to-selector arrow runs up through the backend and over the word "Inference", and through the "ON THE HOST" heading.

Both come from `flows()` in `StackView.tsx`, where `d-c` and `g-s` are straight vertical lines between boxes that have the backend between them. The label "model files" is also centred on the network edge strip and printed across its borders.

## Proposed change
Give the arrows elbows in gutters that are already empty.

- **Download to cache:** right out of the downloader below the incoming arrow, down the gap between the container and the network edge (about x 71), left into the side of the cache.
- **GPUs to selector:** left out of the GPU box, up the gap between the proxy and the container (about x 26), right into the side of the selector.

Print "model files" inside the registry block at the arrow's start, where there is room. The arrow from the cache up into the backend stays as it is: that one really does end there.

## Implementation steps
1. Extend the `arrow()` helper in `StackView.tsx` to take a list of points and put the head on the last segment.
2. Compute both routes from region edges, so a moved region keeps them clear.
3. Place the label relative to the registry region.
4. Add a unit test that no flow segment enters a region other than its two ends.

## Acceptance criteria
- On every step of every scenario, no arrow crosses the `backend` region unless it starts or ends there.
- No arrow or flow label overlaps a region label or an outline heading.
- Which arrows appear on which step is unchanged.
- `scripts/smoke.sh NvidiaNIM` passes.

## Risks
The request arrow from the proxy to the backend also uses the gap at x 26. The code already draws the GPU arrow only when the client is dark, so they should never meet, but the another-host step lights many regions and needs checking. The container's dashed outline is crossed by both routes, which is accurate: the cache is a mounted host folder.
