# IMP-031 DellExascale: draw the one layout question, and reverse the dots when the checkpoint writes

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** `DellExascale/backend/app/anatomy.py`, `DellExascale/frontend`

## Problem
The twin's idea is that metadata leaves the data path: the client asks once, then reads around the metadata server. At the mount and layout steps the engine lights `clients`, `fabric` and `metadata`, but no line joins client to metadata server, so the question and answer are invisible (`e2e/artifacts/DellExascale/tour-signature.png`). The flow paths in `anatomy.py` (around line 611) are all data hops between media, data servers, fan-out, fabric and clients. They have one fixed direction, and the legend under the map reads "File data (read direction drawn)" (`flow.png`), while the trace's checkpoint step writes new files to the same servers.

## Proposed change
A second, differently styled path: a thin dashed control line from the GPU compute racks up to the metadata server. At the layout step a single small envelope travels up it and a second comes back; on arrival the client block gains a small "layout held" tag listing four stripes, which stays for the rest of the trace. From the first stripe step the control line fades to a faint dashed trace with no markers, while the thick data dots run through the four servers. The absence on that line is the lesson.

At the checkpoint step the data dots run the other way, clients to media, and the legend reads "write direction drawn". Under reduced motion the control line shows static arrowheads in both directions at the layout step, and data lines show one arrowhead giving read or write. Dashed against solid separates control from data without colour.

## Implementation steps
1. In `anatomy.py`, add a `control` flow path client to metadata, routed above the fabric so it does not cross labels, and a reversed set of the data paths for writing.
2. In `PlatformView.tsx` and `App.tsx`, choose paths by step phase and show the tag when `layoutHeld` is true.
3. Update the legend label from the selected set.
4. Add backend tests that the control path touches no data server.

## Acceptance criteria
- The control path carries markers only on the mount and layout steps.
- The tag appears exactly when `layoutHeld` is true.
- At the checkpoint step every data path's first point is on the client side.
- `e2e/run_check.sh flowpath DellExascale` and `scripts/smoke.sh DellExascale` pass.

## Risks
The control line may crowd the gap between the clients and the metadata block; if it crosses the fabric label, shift the metadata block in the anatomy and recheck the tour cameras.
