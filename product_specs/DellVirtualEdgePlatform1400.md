# Virtual Edge Platform 1400: becomes a router or a firewall by loading a program, and has sixteen cores for all of them together

- **Twin:** [`DellVirtualEdgePlatform1400/`](../DellVirtualEdgePlatform1400/README.md) · **Family:** edge · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellNativeEdge` sets up a new box without anyone there. The spec for `DellEdgeGateway3200` watches over a small box that does one thing. This one is about a box that has no trade of its own at all.

## The idea

A shop has a cupboard with three devices: one finds the way to head office, one keeps strangers out, and one makes the slow line seem faster. Each comes from another firm, has its own plug, and needs somebody to drive there when it is replaced. This box takes the place of all three. It is a small computer with network sockets, and what it is depends on what has been loaded. If the shop needs a firewall in the spring, head office sends one over the line, and nobody goes anywhere. In exchange, the three now live off the same sixteen cores. As long as things are quiet, that is plenty. On the day of an attack the firewall wants everything it can get, and then the line to head office becomes slow, though nobody has touched it. Three separate boxes could not have done that to one another.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Four sizes: 4, 4, 8 and 16 cores, with 8, 8, 16 and 32 GB of memory | read from Dell, summarised ([spec sheet](https://delltechnologies.com/asset/en-us/products/networking/technical-support/dell-virtual-edge-platform-1400-specsheet.pdf)) |
| Six sockets for 1 Gb/s and two for 10 Gb/s, four of 1 Gb/s on the smallest | read on the same sheet |
| The largest draws 40 watts typically and 50 at most. The smallest has no fan | read on the same sheet |
| Comes with software from Versa, which may be removed. Others that were tested are from Adtran and VMware | read on the same sheet |
| Routing, firewall, load balancing and making a line faster run on it as programs, from dozens of makers | read from Dell, summarised ([overview](https://www.delltechnologies.com/asset/da-dk/products/networking/briefs-summaries/dell-emc-vep-solution-overview.pdf)) |
| Dell calls it an open platform for a customer's site and gives no price | read from Dell, summarised ([shop](https://www.dell.com/en-us/shop/povw/virtual-edge-platform-1400)), in a copy from 2026-12-29 |
| That it replaces three devices | inferred. Dell speaks of replacing old routers and gives no number |
| How many cores each program takes | illustrative |

**Added up:** 4 cores for the way to head office, 6 for the firewall and 4 for the faster line are 14 of 16. In the attack the firewall asks for 10. With the other two that would be 18, and two are missing. Three devices of 25 watts would be 75 watts against 40, but the 25 are a guess.

## The picture

Dell's shop shows the box at `https://i.dell.com/is/image/DellContent//content/dam/images/products/networking/vep-1485/dellemc-vep1485-ff-bk.psd?qlt=95&fit=constrain,1&hei=350&wid=500&fmt=jpg`. The address comes from Dell's page; the picture was not looked at. Pair it with a drawing of the cupboard with three devices. Show it live from Dell (skill, step 8). Do not copy it.

## The map

On the left the old cupboard with three boxes, three plugs and three stickers. On the right a single box with the lid off. **Under the lid is a board with sixteen seats, and small figures in three colours sit on them.** Through the wall comes the line from head office, and **along it a program travels like a parcel and unpacks itself into more figures.** **When a crowd presses at the outer door, the figures in the firewall's colour push the others from their seats.** Next to each colour is a gauge for how well it is doing its work. In front stands a car that isn't needed. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `load`. **Ledger:** the 16 cores: way to head office, firewall, faster line, free. The total is 16 on every step.

| Step | What happens | Way / firewall / line / free | Cores asked for |
|---|---|---|---|
| 1 | The box is plugged in at the shop and is nothing yet | 0 / 0 / 0 / 16 | 0 |
| 2 | It gets its first program and finds head office | 4 / 0 / 0 / 12 | 4 |
| 3 | A firewall is sent over the line. Nobody has gone there | 4 / 6 / 0 / 6 | 10 |
| 4 | The third program follows | 4 / 6 / 4 / 2 | 14 |
| 5 | Somebody attacks. The firewall takes what it can get | 3 / 10 / 3 / 0 | 18 |

Step 3 makes the claim: a new device has come into the shop, and it came through the cable. Step 5 is the cost. More is asked for than there is, and the two that have nothing to do with the attack do their work with a quarter less.

## Components, builds and tour

- **Categories:** box, cores, memory, sockets, router program, firewall program, line program, layer that shares the cores, head office, technician.
- **Builds:** The largest for a shop with three programs. The smallest without a fan for a kiosk with one. A shop with fixed shares, where the firewall can never take more than its six.
- **Signature step:** `it-came-through-the-cable`
- **Question:** Three programs share one box, and one of them suddenly needs much more. What do the others notice? A: nothing. B: they get slower. C: they stop at once. Answer: B.

## Tests that only this twin has

- The four figures add to 16 on every step.
- With fixed shares, no program ever loses a core to another.
- The number of trips to the shop stays at one, however many programs are loaded.
- When more is asked for than there is, "free" is 0.

## Open questions

- Is the series still being sold to new customers? The page is there, without a price, and the processors are from 2017.
- How are the cores shared in practice, fixed or by need? It depends on the layer beneath, and both should be shown.
- What does it cost with all three licences? The box may be the cheapest part.
