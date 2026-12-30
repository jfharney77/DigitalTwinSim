# SRDF/A for PowerMax: throws away half a parcel, so that the far copy is a little old and never torn

- **Twin:** [`DellSRDFAsynchronous/`](../DellSRDFAsynchronous/README.md) · **Family:** resilience · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerMax` shows two arrays that confirm each write together and mentions this mode in one sentence. The specs for `DellPowerStore1200T` and `DellConnectrixMP7850B` are about nearby sites and shorter journeys. Here the other side is too far away to be waited for.

## The idea

A bank keeps a second copy of its data two thousand kilometres away. If each booking had to wait for the answer from there, everything would be slow. So bookings are collected for fifteen seconds, and the parcel is then sent as a whole. That means that the copy is always a little behind. How far isn't the clever part. It is what happens when the first site burns down with a parcel on the road. Half of it has arrived. One would like to use that half, for it is newer. But in it there may be a sum that was added to one account and not yet taken from the other. So the far side throws the half parcel away and stands on the last whole one. Twenty seconds of bookings are lost, and all the rest is right to the cent.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Writes are collected in sets and sent in cycles. A dot changed several times in a set is sent once | read from Dell, summarised ([paper on SRDF with VMware](https://www.dell.com/en-us/infohub/articles/implementing-dell-srdf-sra-with-vmware-live-site-recovery)), in a copy from 2026-11-23. It speaks of tracks, not of dots |
| If the first site is lost during a transfer, the partial set is thrown away, to keep the copy consistent | read in the same paper |
| At most two cycles are lost | read in the same paper |
| The other mode, which waits for each write, is for sites less than 200 km apart | read in the same paper |
| 15 seconds for a cycle by default | read from Dell, summarised ([support article on the VMAX3](https://www.dell.com/support/kbdoc/en-in/000064045/vmax3-srdf-a-falling-behind-and-unable-to-keep-up-with-minimum-cycle-switch-time)). This is the older array. To check for today's PowerMax |
| If too much is written, the cycles get longer and the copy falls further behind | read in the same article, as a fault that it describes |
| 100 bookings a second | illustrative |
| A set counts as safe when it has arrived completely, after one more cycle | assumed for the twin, to have one clear rule |

**Added up:** 100 a second are 1,500 in a cycle and 6,000 in a minute. At second 50, two sets with 3,000 bookings are safe. A third with 1,500 is on the road, and 500 have not left. 2,000 are lost, which is 20 seconds. The worst case is 30 seconds or 3,000, two cycles, as Dell says. Light needs about 20 milliseconds there and back over 2,000 km, and with waiting each booking would take at least that long.

## The picture

No address of a picture was seen for this software. Use the picture of the array from the `DellPowerMax` twin at both ends of the road. Do not copy anything.

## The map

Two houses far apart with a road between them. **In front of the left one stands an open box into which slips fall, and over it a clock that goes round once in 15 seconds.** **On the road drives a van with a closed box.** **At the right-hand house there is a gate with a scale: only a box that is complete is let in and emptied into the big book.** Beside the gate stands a bin. **Above the right-hand house a number shows how old the book is.** A thin line in the sky shows the other way, on which each slip flies there and back by itself. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `cycle`. **Ledger:** the 6,000 bookings of one minute: safe at the far side, not safe there yet, not made yet. The total is 6,000 on every step.

| Step | What happens | Safe / not yet safe / not made | Second |
|---|---|---|---|
| 1 | The first set is full and leaves | 0 / 1,500 / 4,500 | 15 |
| 2 | It has arrived whole. The second leaves | 1,500 / 1,500 / 3,000 | 30 |
| 3 | The second has arrived. The third leaves | 3,000 / 1,500 / 1,500 | 45 |
| 4 | The first site burns. A third of the third set has arrived | 3,000 / 2,000 / 1,000 | 50 |
| 5 | The far side throws that third away and opens | 3,000 / 2,000 / 1,000 | some minutes later |

Step 5 makes the claim, and it is easy to miss, because no number changes. 500 bookings lay there, newer than all others, and were given up. The 2,000 are the cost of the distance. Their owners have a receipt, and the bank knows nothing about them.

## Components, builds and tour

- **Categories:** near array, far array, sets, cycle, line, cache, consistency, takeover, the mode that waits.
- **Builds:** 2,000 km with this mode. 50 km with the mode that waits, where nothing is lost and each booking takes longer. A line that is too thin, where the cycles grow and the number over the right-hand house climbs.
- **Signature step:** `half-a-parcel-in-the-bin`
- **Question:** Half of a set has arrived when the first site fails. What does the far side do with it? A: it keeps it, because it is newer. B: it throws it away. C: it waits for the rest. Answer: B.

## Tests that only this twin has

- The three figures add to 6,000 on every step.
- What is safe is always a multiple of 1,500.
- After a failure, never more than 3,000 bookings are lost as long as the line keeps up.
- In the far book, no booking is there without all that were made before it.

## Open questions

- Is it still 15 seconds on today's arrays, and can it be set lower? Newer papers would say.
- When exactly does a set count as safe? The real rule has more stages than the twin.
- How does the owner of a lost booking find out? That isn't a question for the array, but it is the one people will ask.
