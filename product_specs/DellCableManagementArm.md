# PowerEdge Cable Management Arm: lets a running server be pulled out and opened with its cables on, and then stands in the way of everything behind it

- **Twin:** [`DellCableManagementArm/`](../DellCableManagementArm/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeHS5610` counts the walks to the back of the rack, and its server is switched off before it comes out. Here the server never stops, and what is counted is the cables.

## The idea

Two equal servers sit in a rack, one above the other, each with ten cables at the back. In both, a fan has to be changed, and the fan is under the lid. The first server has a folding arm behind it, like the arm of a desk lamp, and the cables lie in it. When someone pulls the server out at the front, the arm unfolds, the cables come along, and the server goes on working. The second has no arm. Its ten cables have to come off first, so it has to be switched off, and afterwards each cable has to find its own hole again. That is what the arm is for. But for the rest of its life it hangs behind the server, 129 millimetres deep, just where the power supplies come out. On the day a power supply is broken, the server without an arm is the easier one.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The arm is an optional part on the back of the rails. With it, a fully cabled server can be drawn out into a service position | read from Dell, summarised ([rail and rack matrix](https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf)) |
| With the arm, nobody has to switch off or unplug anything for this. Without it, the server has to be powered down and all cables taken off | read from Dell, summarised ([cabling paper for the R730](https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf)). The paper is for an older server |
| It fits sliding rails only, on the left or the right, without tools | read in both |
| The rails of an R760 are 766 mm deep without the arm's brackets and 895 with the arm | read in the matrix, summarised |
| The arm can block power strips at the back of the rack. In some racks the rear door does not close over it, or needs an extension | read in the matrix, summarised |
| The left side is recommended. On the right, the outer power supply comes out only after both parts of the arm and a bracket have been unhooked | read in the cabling paper, summarised |
| Too much slack in the arm lets cables stick out, jam and get damaged | read in the cabling paper, summarised |
| The sliding rails for the R760 cost 119 dollars, and the arm is a separate part | seen in [Dell's shop](https://www.dell.com/en-us/shop/p/APD/770-BFGM/), in a copy from 2026-12-24. No price was seen for the arm |
| The fans of an R760 can be changed while it runs | the `DellPowerEdgeR760` twin says so |
| Ten cables on each server | illustrative: two for power, one for management, seven for the network |

**Added up:** 895 less 766 leaves 129 mm behind the server. Two servers with ten cables each make 20. Whoever unplugs ten cables also plugs in ten, so the second server costs 20 moves of the hand for one fan.

## The picture

Dell's shop shows the rails at `https://snpi.dell.com/snp/images/products/large/en-us~770-BFGM/770-BFGM.jpg`. The address comes from Dell's page; the picture was not looked at. It is of the rails and not of the arm. Pair it with a drawing of the arm, folded and unfolded. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The rack from above, with the front below and the back above, and the two servers next to each other instead of one over the other. **Behind the left one lies the arm in three pieces, folded flat, with ten coloured lines in it that run from the plugs to the side of the rack.** Behind the right one the same ten lines hang free. **When a server is drawn down out of the rack, the arm opens and the lines stay whole. At the right-hand server they end in the air, each with a small number.** At the very back stand the power strip and the rear door, drawn to scale, so that the 129 mm can be seen. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `pull`. **Ledger:** the 20 cables: plugged in at the server with the arm, plugged in at the one without, unplugged. The total is 20 on every step.

| Step | What happens | With arm / without / unplugged | Servers running |
|---|---|---|---|
| 1 | Both are in the rack and working. In each a fan has failed | 10 / 10 / 0 | 2 |
| 2 | The first is pulled out, the lid comes off, the fan is changed | 10 / 10 / 0 | 2 |
| 3 | The second has to be switched off and freed of its cables before it can come out | 10 / 0 / 10 | 1 |
| 4 | All ten are back in, each in its own hole | 10 / 10 / 0 | 2 |
| 5 | A year later each needs a new outer power supply. At the first, the arm is in the way and has to be unhooked | 9 / 9 / 2 | 2 |

Step 2 makes the claim: a server stands open in the aisle and not one of its cables is loose. Step 5 is the cost. Both servers give up one cord and keep running on the other supply, but at the first one, four pieces have to come off before the hand gets there: the tray, both parts of the arm and the bracket.

## Components, builds and tour

- **Categories:** arm, brackets, tray, straps, sliding rails, fixed rails, cables, power supplies, fans, power strip, rear door.
- **Builds:** The arm on the left, as Dell recommends. The arm on the right, where the outer supply is behind it. Fixed rails, where no arm fits and the server can't come out at all.
- **Signature step:** `open-and-still-running`
- **Question:** Which job is easier on a server without the arm? A: changing a fan. B: changing a power supply. C: neither. Answer: B.

## Tests that only this twin has

- The three figures add to 20 on every step.
- A server is never drawn out with a cable that is neither in an arm nor unplugged.
- With fixed rails, the step that pulls the server out does not exist.
- Changing a supply never takes off more than one cord at a server.

## Open questions

- What does Dell say about the arm in the newest guides? The steps were read in a paper for a server from 2014.
- Does the arm hold back the warm air? Neither document says anything about it, and people in server rooms often do.
- How many cables fit? No figure was found. A server with thick power cords and many network cables may be too much for it.
