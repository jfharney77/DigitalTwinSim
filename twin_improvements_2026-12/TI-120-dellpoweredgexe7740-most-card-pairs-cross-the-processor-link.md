# TI-120 DellPowerEdgeXE7740: eight cards sit four to a processor, so sixteen of the twenty-eight card pairs talk across the link between processors
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The twin teaches what the slot choice does to power and air. It also decides which
cards are neighbours. Dell wires slots 21 to 28 to processor 0 and 29 to 36 to
processor 1. Full with eight double-wide cards, 16 of 28 pairs are on different
processors; with sixteen single-wide cards, 64 of 120. Four double-wide cards in
slots 21 to 27 have none. A buyer running one model across several cards needs
this, and it is only a sentence in a region description today.

## Current state
- `DellPowerEdgeXE7740/backend/app/anatomy.py`: descriptions state the slot to
  processor split; `ChassisView.tsx` draws no wiring (a search for processor or
  CPU finds nothing).
- `engine.py` `PopulationSpec.slots` lists the slots per population; `usecases.py`
  has a half population in slots 21 to 27.

## Proposed design
- Pure `topology.py`: `processor_of(slot)`, `pair_counts(slots) -> (same, cross)`.
- Anatomy payload: `processor` on each slot region.
- Map toggle "Wiring": tint slots by processor, draw one trunk per processor and
  the single link between them. Picking two cards lights their path.
- A job-size picker (2, 4, 8 cards) that places the job and counts crossing pairs.
- NIC slots coloured the same way, so a card and its nearest NIC are visible.
- Draw no PCIe switch and no NVLink bridge topology: neither is published.
- Power trace unchanged.

## Implementation steps
1. Re-read the manual's expansion card table for every slot's processor,
   including NIC slots.
2. Module, tests, anatomy field, toggle, leveled caption.

## Acceptance criteria
- DW full: 12 same, 16 cross. SW full: 56 same, 64 cross.
- Slots 21, 23, 25, 27: 6 same, 0 cross.
- A job of up to 4 DW or 8 SW cards can always be placed with 0 cross pairs.
- With the toggle off the SVG is byte-identical to today's.

## Sources to confirm
Slot to processor wiring is Dell's manual, already cited. Bridge groups and any
switch in the path are unpublished and shown as unknown. No bandwidth is quoted.

## Risks
A PCIe switch fabric, if present, could let same-processor pairs or even all pairs
talk without the processors. The counts are of attachment, not of measured paths;
the caption must say "attached to different processors".
