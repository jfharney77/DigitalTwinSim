# Unity XT 480: moves busy data to faster drives overnight, so today's speed is a bet on yesterday

- **Twin:** `DellUnityXT480` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerStore`, which has one kind of drive and nothing to move. This is the hybrid answer.

## The idea

A Unity XT hybrid array can mix flash, fast disks and big slow disks in one pool. It watches which pieces of data are busy. On a schedule it moves the busy pieces up and the quiet ones down. Nobody chooses where a file lives. The catch is time: the move follows the work by hours, so a new hot spot is slow until the next one.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| Two storage processors, block and file from one pool | from memory |
| Hybrid models can mix three tiers | from memory |
| Data is tracked and moved in 256 MB pieces | from memory |
| Moves run on a schedule | from memory |
| A flash cache can cover the gap | from memory |

## The picture

Hardware manual: front view of the processor enclosure, rear view, and the inside of a storage processor. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **flash drives**, **fast disks**, **large disks**, SP A, SP B, cache on each, back-end ports, supplies. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `tiers`. **Ledger:** 256 MB pieces by tier: flash, fast disk, large disk. The pool's total never changes.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Monday: everything where it landed | a share in each tier |
| 2 | Some pieces are busy | same places, more reads from slow disks |
| 3 | Monday night | busy pieces up, quiet ones down; equal numbers when flash is full |
| 4 | Tuesday | most reads answered from flash |
| 5 | A new project starts at noon | its pieces are on slow disks until tonight |

## Components, builds and tour

- **Categories:** drive tiers, tiering policy, flash cache, controllers, host links, file services, data reduction, management.
- **Builds:** A company with a few busy volumes and years of quiet files. A database whose hot data changes hourly, which should be all flash.
- **Signature step:** `warm-data-climbs-at-night`
- **Question:** A project becomes busy at noon. When does its data reach the flash tier? A: at once. B: at the next scheduled move. C: never. Answer: B.

## Tests that only this twin has

- Pieces are conserved: no step makes or loses one.
- No tier holds more than it can.
- A move changes places only inside the window.
- With flash full, pieces up equals pieces down.

## Open questions

- Dell's current default schedule and policy names.
- Whether the 480 is still sold as a hybrid. Say so on the page if it is not.
