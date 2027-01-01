# Precision 7960 Tower: keeps the project on drives that slide out of the front, so the work can be locked in a safe and the workstation left on the desk

- **Twin:** [`DellPrecision7960Tower/`](../DellPrecision7960Tower/README.md) · **Family:** client · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellThinClient` holds nothing of yours because the work is elsewhere. Here the work is local and fast, and then it leaves.

## The idea

Some work may not stay in the room overnight: film before release, designs under contract. A thin client solves that by keeping the work in a data centre. The Precision 7960 solves it with a front bay whose drives can be pulled while the machine runs. By day the project is on local NVMe at full speed. At night it is in a safe, and what is left on the desk is a very good computer with nothing on it.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| One Xeon W-3400 processor, up to 56 cores | from memory |
| 16 DDR5 slots, 8 channels | from memory |
| Front bays for hot-swap NVMe drives, with a lock | to check with Dell before building |
| Up to four double-width graphics cards | to check with Dell before building |
| Supplies up to 2,200 W | to check with Dell before building |

## The picture

Service manual: front view, and the inside from the side with the drive bays. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **front NVMe bays**, **internal drive (operating system)**, processor, memory, graphics cards, fans, supply, front lock. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `day`. **Ledger:** Project data: in the workstation, in the safe. The total is the project.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Morning: two drives go in | all / 0 |
| 2 | A day's work at local speed | all / 0, and larger |
| 3 | The project is closed and the drives released | all / 0, not in use |
| 4 | The drives go in the safe | 0 / all |
| 5 | What stayed behind | temporary files and previews, if nobody moved them |

## Components, builds and tour

- **Categories:** processors, memory, graphics, front drives, internal drives, encryption, power, management.
- **Builds:** A visual effects house under contract. An engineer whose files are on a server already, who does not need the bays.
- **Signature step:** `the-project-goes-in-the-safe`
- **Question:** The drives are locked away. What may still be on the workstation? A: nothing at all. B: temporary files the software left. C: the whole project. Answer: B.

## Tests that only this twin has

- In the machine plus in the safe is the project on every step.
- A drive is released before it is pulled.
- The last step lists what stayed, and is not empty.

## Open questions

- Whether the front bays are hot-swap as sold, and with which drives. The whole idea rests on it.
- The current name of the product line, since Dell has renamed its workstations.
