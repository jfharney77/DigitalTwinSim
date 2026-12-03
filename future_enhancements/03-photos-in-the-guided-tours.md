# 03. Photos in the guided tours

- **Category:** Real images
- **Effort:** medium (about a week)
- **Status:** built 2026-12-03 — 38 tours show a credited photo. `assert_tour_invariants` takes `photo_regions` (each twin's `app.tour.PHOTO_REGIONS`) and requires it as soon as a step shows a photo; negative cases and the mutation test cover the rule. Five tours built before this spec still show their picture on the first beat (PowerStore, R760, PowerFlex, SN6000, CyberDetect), against the risk note below. Most NVIDIA photos are of a predecessor or sibling part, and their captions say so.

## Problem

`twinkit.tour` has carried `TourPhoto` and `TourStep.photo_id` since the tour was built, and the shared `TourPlayer` renders them, but almost no tour uses one. The tour is the place a real image helps most: the camera is already pointed at one part.

## Proposal

For each twin with at least one licensable image, attach a photo to the tour beat that introduces the part it shows, and to the signature step where one exists.

## Design notes

- Depends on the fetch pipeline (spec 01) for files and credits.
- `assert_tour_invariants` already requires photos to be local and credited; add a check that a step's photo illustrates a region that step lights.
- Start with the twenty twins `RESEARCH_ASSETS.md` marks as having interior photos or official diagrams.

## Acceptance checks

- At least twenty tours show a credited photo on one or more beats.
- No tour step shows a photo whose region is not in that step's `regions`.
- The 2–6 minute duration invariant still holds for every tour.

## Risks and open questions

- A photo can pull attention from the diagram; show it as an inset, never full-screen, and never on the first beat.
