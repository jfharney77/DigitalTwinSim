# XC Core XC770: keeps a machine's data in the server where it runs, and lets it follow when the machine moves

- **Twin:** [`DellXCCoreXC770/`](../DellXCCoreXC770/README.md) · **Family:** server · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellVxRail` also turns the disks of several servers into one store, and shows how such a group is born. `DellPowerEdgeR770` is the same box without the software. Neither asks on which server a given piece of data lies.

## The idea

In a group of servers with common storage a virtual machine can run anywhere, and its data can lie anywhere. That sounds free and has a price: most reads go over the network. Nutanix, whose software runs on this server, does it another way. What a machine writes goes first to the disks of its own server, and a copy goes to another one for safety. So it reads at home. When the machine moves to another server, the data does not move with it. It would take too long. Only what the machine asks for is fetched, once, and stays. After some days the part it works with is all at home again, and the old years are still where they were. Moving is quick, and settling in is not.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The XC770 is a PowerEdge with two Xeon 6 processors in 2 rack units, up to 245 TB. With XC Core you bring your own licence from Nutanix | read from Dell, summarised ([XC page](https://www.dell.com/en-us/dt/converged-infrastructure/xcseries/index.htm), stored copy of 2026-12-10) |
| Every write goes to the server where the machine runs, and a copy to another | read from Nutanix, summarised ([data locality](https://www.nutanix.com/blog/how-nutanix-gains-performance-and-scalability-with-data-locality)) |
| After a move, data is brought over when it is read, and not before. This spares the network | read in the same article |
| What is never read is never brought over | read on a site for learners, summarised ([study guide](https://open-exam-prep.com/study-guides/nutanix-nca/ch-04-storage-fabric/data-locality-ilm)) |
| The second copies are spread over the other servers | read from Nutanix in the article above |
| 1,000 GB for one machine, four servers, and how much it reads | illustrative |

**Added up:** the copies lie spread over three other servers, so after a move a third is there by chance: 333 GB. The machine reads 200 GB on the first day, and two thirds of that, 133 GB, have to be fetched: 333 + 133 = 466.

## The picture

- **Servers of the family:** [Dell's page](https://www.dell.com/en-us/dt/converged-infrastructure/xcseries/index.htm), [the picture](https://i.dell.com/is/image/DellContent/content/dam/ss2/page-specific/franchise-page/hci-franchise/dell-xc-nutanix-hci-nodes-1792x600.png?fmt=png-alpha&wid=1792&hei=600).

The address comes from Dell's page; the picture was not looked at. Pair the drives in front and the label. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Four servers side by side, each with a shelf. The machine is a small figure that sits in one of them. **Its data are bricks in its own colour, a full set on the shelf at home and a second set scattered over the others.** When the figure moves, the bricks stay. **A thin line fetches a brick each time the figure reaches for one that is not there.** Old, grey bricks stay behind. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `settling-in`. **Ledger:** the 1,000 GB of one machine: at home, only elsewhere. The total is 1,000 on every step.

| Step | What happens | At home / elsewhere |
|---|---|---|
| 1 | The machine has always run on server A | 1,000 / 0 |
| 2 | It moves to B in a minute. A third of its data is there by chance | 333 / 667 |
| 3 | After a day of work | 466 / 534 |
| 4 | After a month. What is missing are old years that nobody opens | 700 / 300 |
| 5 | Server B breaks down. The machine starts on C, and settling in begins again | 333 / 667 |

Steps 1 to 4 make the claim. Step 5 is the cost: the first hours after a move are slower, and a group that keeps shifting its machines about never gets to step 4.

## Components, builds and tour

- **Categories:** server, drives, the storage helper that runs on each server, copies and how many, network between them, moving by hand and by itself, breakdown, adding a server, licence and who helps with what.
- **Builds:** A company with 200 machines that rarely move. A lab that shifts everything every hour to save power, and gets little from this.
- **Signature step:** `the-data-comes-after`
- **Question:** A machine has moved to another server. When is all of its data there too? A: at once. B: after a day. C: possibly never. Answer: C.

## Tests that only this twin has

- The two figures add to 1,000 on every step.
- Without a read nothing moves.
- A new write is always at home, wherever the machine is.
- At every moment there are two copies of each piece on two servers, except right after a breakdown.

## Open questions

- Whether the scattered copies count as "home" when the machine comes to live beside them. The sum above assumes it.
- Nutanix also works with storage outside the servers, among them Dell's PowerStore. Then this idea falls away, and the page must say so.
- How many servers a group needs at least. A data sheet of the generation before names one, two or three, depending on the model.
