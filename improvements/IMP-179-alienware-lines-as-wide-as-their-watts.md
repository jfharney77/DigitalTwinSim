# IMP-179 DellAlienware: make each power line as wide as its watts, and stop clipping "AC mains"

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellAlienware/frontend/src/components/PowerPathView.tsx`, `styles.css`

## Problem
The power-path picture exists to show a budget: the adapter gives so much, the system takes so much, and the battery covers the rest. Every line in it is the same 0.7 units wide (`.pp-flow-on` in `styles.css`). In `e2e/artifacts/DellAlienware/powerpath.png` a 3 W trickle at plug-in is drawn exactly as a full-load feed is. Only a small number beside the line differs, so hybrid supplement, where two thick feeds should meet in one thicker one, has no shape.

The same screenshot has a plain defect. "AC mains" is centred at x 3.5 in a view box that starts at 0, so its first letter is cut off at the left edge of the map.

## Proposed change
Line width follows watts on one scale for all four flows: adapter to charger from `acW`, charger to system from `systemW`, charger to battery from `chargeW`, battery to charger from `batteryW`. The scale's top is the larger of the biggest adapter rating and the biggest `systemW` in the trace, mapped to 3 units. Any live flow has a 0.4-unit minimum. Direction stays with the moving dashes, plus a fixed arrowhead that survives reduced motion.

During hybrid supplement the adapter and battery lines together are then as wide as the system line. The mains label is left-aligned at x 1.

## Implementation steps
1. Add a pure `flowWidth(watts, maxWatts)` helper and pass `watts` to `Flow`.
2. Scale the dash pattern with width, so thick lines do not look solid.
3. Fix the text anchor of the mains label.
4. Move the watt labels clear of the widest line.
5. Unit-test the helper at 0, minimum and maximum.

## Acceptance criteria
- All text lies inside the view box.
- Width ratios equal watt ratios above the minimum.
- A flow of 0 W draws only the dim base line.
- The watt labels do not touch a line at full load in barrel-jack or USB-C scenarios.
- `scripts/smoke.sh DellAlienware` and its `reduced_motion` check pass; no golden changes.

## Risks
Conversion loss and standing draw may mean the in-flows and out-flows do not add exactly; check the engine before writing a caption that says they do. DCI-305 changes the charge watts, which only changes widths. The frontend has no test folder yet, so the helper's test needs one added to the standard script.
