# PowerEdge Smart Flow: gives up the two best drive bays so that its processors can breathe

- **Twin:** [`DellPowerEdgeSmartFlow/`](../DellPowerEdgeSmartFlow/README.md) · **Family:** server · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR660` keeps a ledger of watts for the same server and shows the fans' share growing. Here the watts are fixed and the front of the server is what changes: a place is either for a drive or for air.

## The idea

The front of a flat server is the only place where cold air comes in, and it is also the only place for the drives. Both want the same few centimetres. As long as processors were modest, the drives got nearly all of it, and the air squeezed past them. Two processors of 350 watts need more. Dell's answer is a second kind of front. In the middle, where drives would sit, there is a grille with nothing behind it but the way to the processors. It looks like something is missing, and something is: two drives fewer on an R660. In return the hottest processors run on air, where Dell says they would otherwise need liquid. So the most useful part of this server's front is the part that holds nothing.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The Smart Flow front replaces storage slots in the middle with an air inlet. It is made for customers who need the strongest processors and more memory but fewer drives | read from Dell, summarised ([InfoHub article](https://www.dell.com/en-us/infohub/articles/improved-poweredge-server-thermal-capability-with-smart-flow)) |
| Dell shows it for four servers: R660, R760, R6625 and R7625 | read in the same article. The gain in air for each stands only in its pictures and was not read |
| It lets air cool processors that would otherwise need liquid | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/save-money-with-innovative-air-cooling-for-your-servers/)), in a copy from 2026-10-30 |
| The order system picks this front by itself from what is ordered | read in the same blog |
| On the R660 the grille takes the space of two 2.5-inch bays | read in a review, summarised ([ITPro, R660](https://www.itpro.com/hardware/dell-poweredge-r660-review-power-to-the-rack)) |
| With it the R660 carries processors of 350 W at 30 °C and of 300 W at 35 °C, with 8 TB of memory | read in the same review |
| Dell claims 15% more air than with ten drives, and about 20% less fan power than a standard eight-bay R660 | read in the same review as Dell's claims. How they were measured is not said |
| On the R760 the grille takes the place of the middle cage with eight bays | read in a review, summarised ([ITPro, R760](https://www.itpro.com/infrastructure/server-storage/370368/dell-poweredge-r760-review)) |
| A bay with a closed cover lets hardly any air through | inferred |

**Added up:** The R660 has ten places at the front, and the grille takes two, so eight remain. That is one drive in five given up. On the R760 it is eight of 24, one in three. Two processors of 350 W are 700 W, and at 35 °C the same front carries 600 W.

## The picture

Dell shows the two fronts side by side: `https://i.dell.com/assetlink/img/en/dell-poweredge-smart-flow-config-vs-standard-config-dl12qr4v-original.png`. The address comes from Dell's blog; the picture was not looked at. Pair it with the front view of the drawing. Show it live from Dell (skill, step 8). Do not copy it.

## The map

The server is seen from above and stands open. At the lower edge is its front with ten places side by side. **In the two middle places there are no drives but a grille, and from there a broad blue stream runs straight to the two processors.** To the left and right of it stand four drives each, and between them only thin blue threads come through. Behind the drives stands the row of fans, behind that the processors under their heat sinks, and at the top the air leaves, now red. **Two drives without a place lie beside the server on a table.** A thermometer for the room hangs at the lower edge, because it decides what the blue stream is worth. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `front`. **Ledger:** ten places at the front of an R660: holding a drive, open for air, closed and empty. The total is 10 on every step.

| Step | What happens | Drive / air / closed | What each processor may draw on air |
|---|---|---|---|
| 1 | Ordered with ten drives and two processors of 350 W | 10 / 0 / 0 | less than 350 W: it needs liquid |
| 2 | Two drives in the middle are left out, and covers close the holes | 8 / 0 / 2 | still less than 350 W |
| 3 | The Smart Flow front takes the place of the covers | 8 / 2 / 0 | 350 W in a room of 30 °C |
| 4 | It is summer, and the room warms to 35 °C | 8 / 2 / 0 | 300 W |
| 5 | The owner wants two more drives | 8 / 2 / 0 | 300 W. The two drives have no place |

Step 3 makes the claim, and step 2 is there to make it honest: leaving drives out is not enough, the place has to be open. Step 5 is the cost. Whoever buys this front has decided for years how many drives the server will hold, and it was the order system that made the choice.

## Components, builds and tour

- **Categories:** front, grille, drive cage, fans, heat sinks, processors, memory, room temperature.
- **Builds:** A computing server with two 350 W processors and few drives. A database server with ten drives and smaller processors, where the ordinary front is right. An R760 that gives up its whole middle cage.
- **Signature step:** `the-gap-is-the-part`
- **Question:** A server gets too warm. Is it enough to pull out the two middle drives and close the holes with covers? A: yes. B: no, because a closed hole lets no air in. C: it helps only in winter. Answer: B.

## Tests that only this twin has

- Drives, open places and closed places add to 10 on every step.
- 350 W is allowed on air only where at least two places are open for air and the room is no warmer than 30 °C.
- Closing a place never raises what a processor may draw.
- No step has more than eight drives while the grille is fitted.

## Open questions

- What does the ordinary front allow? Dell's thermal tables in the technical guide list it, and step 1 should then show a number in place of "less than 350 W". It is the first thing to look up before building.
- Can a server be rebuilt later from one front to the other? The backplane is different, so probably not in the field, but no statement was found.
- Is the front still offered on the next generation, the R670 and R770? Nothing on this was read, and their guides should be checked first.
