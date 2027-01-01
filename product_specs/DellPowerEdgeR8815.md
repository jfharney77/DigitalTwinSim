# PowerEdge R8815: holds 4.9 petabytes in one rack unit, so that one dead box is a day of copying

- **Twin:** [`DellPowerEdgeR8815/`](../DellPowerEdgeR8815/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR7725xd` shows that 24 fast drives read more than a network can carry. `DellPowerEdgeR5715` lets slow disks set the clock. Here nothing is slow. There is simply so much behind one lid that losing the lid is the event.

## The idea

Dell lists twenty long drives for this flat server, and each holds up to 245.76 TB. Together that is almost five petabytes in the height of a pizza box. A few years ago it was a row of cabinets. Everybody looks at the space that is saved. The other side shows on the day the box dies. In a storage cluster the others then make its data again, so that every piece has two homes. All of it has to go through network cables, and these have not grown a hundred times. At 400 gigabits a second it takes 27 hours. In that time a second fault would cost data. Twenty small boxes with the same content lose one, and are whole again in an hour and a half.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 1U, one 6th generation AMD EPYC processor with up to 256 cores, 16 memory slots, up to 3 PCIe slots of the sixth generation and one network slot | read from Dell, summarised ([product page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), stored copy of 2026-12-04, sold through Contact Sales) |
| Up to 20 drives of the long E3.L kind with 245.76 TB each, 4.91 PB in all. With the short E3.S kind 20 times 61.44 TB | read from the same page |
| Power supplies of 800 to 1,800 W, in pairs | read from the same page |
| A drive of this size reads 12,000 MB/s and writes 3,500, and may be written about 0.3 times a day in large pieces. 30 W | read from Kioxia, summarised ([LC9, E3.L](https://www.kioxia.com/en-jp/business/ssd/enterprise-ssd/lc9-e3l.html)). Which maker Dell uses was not found |
| The cluster keeps two copies of everything, and the others have room for one more | illustrative |
| 400 Gb/s are free for the copying | illustrative |

**Added up:** 20 x 245.76 is 4,915 TB. 400 Gb/s is 50 GB/s or 180 TB an hour, so 27.3 hours. A box with 246 TB takes 1.4 hours. To fill a single drive takes 245.76 TB / 3.5 GB/s = 19.5 hours, however fast the network is.

## The picture

- **Front, from the left:** [Dell's page](https://www.dell.com/en-us/shop/ipovw/poweredge-r8815), [the main picture](https://i.dell.com/assetlink/img/global/server-poweredge-r8815-black-left-hero-685x350-ng-dl12x5z9-original.psd?hei=350&wid=685).
- **Gallery:** [first picture](https://i.dell.com/assetlink/img/global/poweredge-r8815-gallery-1-dl12x4mw-original.psd?fmt=pjpg&pscan=auto&scl=1&hei=402&wid=1719&qlt=100,1&resMode=sharp2&size=1719,402&chrss=full).

The addresses come from Dell's page; the pictures were not looked at. Pair the drive bays and the control panels, and only with a view that has the bays open. Show them live from Dell (skill, step 8). Do not copy them.

## The map

The server from above: **twenty long drives that fill a good part of its depth**, fans, one processor between its memory, three slots and the network card at the back. **Each drive is a tank with a level.** From the back a cable goes out, drawn **to scale with the drives: a thin straw**. Beside it the rest of the cluster as grey boxes. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `rebuild`. **Ledger:** TB that were on this box: with two homes, with one. The total is 4,915 on every step. Beside it: hours since the fault.

| Step | What happens | Two homes / one home (TB) | Hours |
|---|---|---|---|
| 1 | A normal day | 4,915 / 0 | 0 |
| 2 | The box dies. Nothing is lost, and everything on it has one home left | 0 / 4,915 | 0 |
| 3 | A working day later | 1,440 / 3,475 | 8 |
| 4 | Done | 4,915 / 0 | 27.3 |
| 5 | The same data on twenty small boxes, and one of them dies | 4,669 / 246 | 0, and done after 1.4 |

Step 3 makes the claim: after a whole working day more than two thirds hang on one copy. The way out is not a smaller drive. It is more boxes than one would need for the space, or more copies.

## Components, builds and tour

- **Categories:** long and short drives, how full they may be, how often they may be written, network cards and slots, copies and parity, how many boxes a cluster needs, power for each petabyte, memory and cores.
- **Builds:** A film archive with twenty boxes, where one of them is a twentieth and the others share the work. A small firm that buys two because two hold everything, and has the worst case each time one restarts.
- **Signature step:** `one-lid-five-petabytes`
- **Question:** One of ten full R8815 dies. What makes the cluster whole again sooner? A: faster drives. B: more network. C: a faster processor. Answer: B.

## Tests that only this twin has

- The two figures add to 4,915 on every step.
- The time comes from the amount and the slowest of network, reading and writing, and the engine names which one it was.
- With twenty small boxes the part at risk is a twentieth.
- No step loses data as long as a second box does not fail.

## Open questions

- Whether a full set of long drives is on sale, and at which temperature and supply they are allowed. Dell's page gives sizes and no table.
- The network slot is given as a narrow one of the fourth generation. A 400 Gb/s card then has to go into one of the three wide slots. To check before the picture of the back is drawn.
- What the software really does. Storage programs with parity read from many boxes and need more network than this sum has.
