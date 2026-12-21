# IMP-124 DellPowerMax: run the InfiniBand fabric to the drive enclosure, which today it stops short of

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellPowerMax/frontend`

## Problem
The twin's one idea is that drives hang off an InfiniBand fabric and not off a director's bus. The map draws the opposite of a connection. In `backend/app/anatomy.py` the `fabric-bus` region is 45 units wide starting at x 26, so it ends at the cache blocks, and the drive enclosure `dme` occupies x 0 to 9. In `e2e/artifacts/DellPowerMax/poweron-step-last.png` the green bar between the two directors stops well short of the drives, with the fans and vault in between. The bar is 1.6 units high, too thin for `ChassisView.tsx` to print its label, so "Dynamic Fabric" appears nowhere on the page's map. At the step "DME discovery, drives on the fabric" the enclosure and the two InfiniBand blocks light with nothing between them.

## Proposed change
Draw one line from the right edge of `dme` to the left end of `fabric-bus`, at the bar's own height. The gutter between the upper and lower director (about y 25 to 27) is empty across that whole stretch, so the line crosses nothing. Add a short tick from each `InfiniBand` block to the bar, so the bar is visibly joined to the fabric cards and only passes by the cache, processor and port blocks.

The line has three states: dashed and dim before `fabric` (cabled, not up), solid once the bar has been lit, and solid with the accent colour on the steps where `dme` is lit. Print "Dynamic Fabric" in small text in the gutter, above the new line.

## Implementation steps
1. Derive the line and the ticks in `ChassisView.tsx` from the `dme`, `fabric-bus`, `fabric-a` and `fabric-b` regions; draw them under the regions.
2. Pass a `fabricUp` flag computed from the trace: true from the first step that lights `fabric-bus`.
3. Let the line fade with the fainter of its two ends during the tour peel.
4. Check the battery-aging and Metro scenarios, which share the view.

## Acceptance criteria
- The line's ends touch `dme` and `fabric-bus` exactly, at every camera position.
- It is dashed at steps 0 to 6 and solid from step 7.
- It crosses no region and no label.
- Region ids and geometry are unchanged, so goldens and tour cameras do not move; `scripts/smoke.sh DellPowerMax` passes.

## Risks
One line stands for dual-ported, redundant cabling. The region text already says so; the line's title should read "drawn once, cabled redundantly" and claim no port count.
