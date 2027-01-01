# PowerVault ME5284: keeps 84 drives in two drawers, and changing one means pulling out 42 that are still working

- **Twin:** [`DellPowerVaultME5284/`](../DellPowerVaultME5284/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `PhysicsME5`: the arithmetic of RAID on this family. This is about the box.

## The idea

Eighty-four large drives fit in five shelves because they stand upright in two drawers. To change one, a drawer is pulled out with everything in it running. Forty-two drives slide forward on moving cables and none of them stops. It should not stay open for long: with the drawer out, air no longer goes where it should.

## What is known

No page was opened for this spec. "From memory" means the author's knowledge of Dell's published figures.

| Fact | How it is known |
|---|---|
| 5U, 84 x 3.5-inch drives in two drawers | from memory |
| Two controllers, active-active | from memory |
| ADAPT spreads data and spare space over many drives | from memory |
| How long a drawer may stay open | to check with Dell before building |
| Only one drawer open at a time | to check with Dell before building |

## The picture

Service manual: enclosure front view, drawer open view, rear view. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Front to rear, or outside in: **upper drawer, 42 bays**, **lower drawer, 42 bays**, drawer cables, controllers A and B, fans, supplies. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `drawer`. **Ledger:** Drives: working in the closed drawer, working in the open one, being changed. The total is 84.

| Step | What happens | Ledger |
|---|---|---|
| 1 | Two drawers shut | 42 + 42 + 0 |
| 2 | One drive fails | 42 + 41 + 1 |
| 3 | The drawer comes out | the same numbers, with 41 working in the open |
| 4 | The drive is changed and the drawer shut | 42 + 42 + 0, rebuild running |
| 5 | Left open | temperature climbs; the count is still 84, for now |

## Components, builds and tour

- **Categories:** drives, protection, controllers, host links, expansion, power, management.
- **Builds:** A video archive measured in petabytes. A small office, which wants twelve drives it can reach from the front.
- **Signature step:** `forty-two-move-and-none-stop`
- **Question:** The drawer slides out to change one drive. What do the other drives in it do? A: stop. B: keep working. C: move to the other drawer. Answer: B.

## Tests that only this twin has

- The three rows add to 84.
- Opening a drawer changes no count.
- The rebuild starts after the drawer shuts.

## Open questions

- Dell's time limit for an open drawer and what happens after it.
- The rebuild time for one large drive under ADAPT, or leave it out.
