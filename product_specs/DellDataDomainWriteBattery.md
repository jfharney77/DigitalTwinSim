# PowerProtect DD3300 cache battery: slows down a whole backup night when a small battery tires, and uses the same alarm for a health check

- **Twin:** `DellDataDomainWriteBattery` · **Family:** resilience · **Status:** proposed
- **Nearest twin:** `DellPERC13` keeps the last writes through a power cut. The spec for `DellCoinCell` has a clock battery that takes a server's memory of its settings along. The spec for `DellPowerProtectDD3300` sends a night's backup over a thin line. Here no power has failed at all, and a battery that nobody is using makes the night too short.

## The idea

A small backup store has a card that receives the data and passes it on to the disks. The card has a fast memory. As soon as something lies in it, the card says "done", and the sender goes on. That is a promise, because the data isn't on the disks yet. The card can give it since it has a battery. If the power failed, the battery would keep the memory alive. So it is a battery that does nothing, year after year, except to make a promise honest. When it gets weak, the card does the decent thing. It stops promising. From now on it says "done" only when the disk has it, and that takes much longer. No data is in danger, and nothing is broken, and at six in the morning more than half of the backups aren't finished. People look at the network, at the disks, at the program. The card did write it down. But it writes the same words four times a year, when it tests the battery, and then they mean nothing.

## What is known

"Summarised" means the page was read on 2027-01-02 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| On the DD3300 a tired battery on the disk card makes the whole system noticeably slower. The card goes over from "write back" to "write through" | read from Dell, summarised ([article 000038067](https://www.dell.com/support/kbdoc/en-us/000038067/faulty-perc-battery-on-dd3300)) |
| In the one case a write is done when it lies in the memory, in the other when it is on the disk | read in the same article |
| The server's log says that the policy was changed to "Write Through" and that the battery is low or has failed | read in the same article |
| "Battery failed" during a learn cycle is normal and can be ignored. Outside of one it means that the battery must be replaced at once | read in the same article |
| The card tests the battery every 90 days. A full cycle takes about seven hours | read from Dell, summarised ([article 000141687](https://www.dell.com/support/kbdoc/en-us/000141687/dell-perc-controller-learn-cycle-mode)) |
| The whole card with its battery is exchanged | read in the first article |
| 10 TB a night, a window of 10 hours, and 0.4 TB an hour without the memory | illustrative. Dell gives no figure for the loss |

**Added up:** With the memory 1 TB an hour for 10 hours is 10 TB. Without it 0.4 for 10 hours is 4, and 6 are left over at six in the morning.

## The picture

No address of a picture was seen. Use a drawing of a receiving desk with a small night lamp behind it. Do not copy anything.

## The map

The receiving hall of a storehouse, in the evening. Carts arrive one after another. At the counter stands a clerk with a broad table behind them. **Each parcel is put on the table, the clerk stamps "received", and the cart drives off at once.** From the table helpers carry the parcels to the shelves at the back. **Over the table hangs a small lamp with its own battery. It isn't lit. It is there so that nobody loses a parcel if the light goes out.** **In the second picture the battery has a gray face, the table is empty and roped off, and the clerk carries each parcel to the shelf before stamping.** In front of the door stands a long row of carts, up to the street. **On the desk lies a book. On one page stands "battery failed" and beside it a small tick, "test". On the next page stands "battery failed", and beside it nothing.** At the back somebody is measuring the width of the street. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `stamped-only-when-shelved`. **Ledger:** the 10 TB of a night, at six in the morning: saved, left over. The total is 10 on every step.

| Step | What happens | Saved / left over | What the log says about the battery |
|---|---|---|---|
| 1 | An ordinary night | 10 / 0 | nothing |
| 2 | A night with the test that comes every 90 days | 10 / 0 | failed, and minutes later healthy |
| 3 | Months later the battery is really tired | 4 / 6 | failed |
| 4 | The next night. People are looking at the network | 4 / 6 | failed |
| 5 | Somebody has read the log and looked at the date. The card has been replaced | 10 / 0 | nothing |

Step 3 makes the claim: a part that has never done anything stops being able to, and the store loses six of ten terabytes a night. Nothing has been saved wrongly. What was given up is speed, and it was given up so that the promise stays true. That is the right order, and it doesn't look like it at six in the morning. Steps 2 and 3 have the same word in the log. They differ by what comes afterwards: in the one case "healthy" within minutes, in the other nothing more. Whoever has learned to overlook the first will overlook the second as well. The battery is a wearing part, and it costs less than one lost night to ask about its age.

## Components, builds and tour

- **Categories:** counter, clerk, table, stamp, shelf, lamp, battery, cart, log book.
- **Builds:** A good battery. The test every 90 days. A tired battery. A power cut with a good one.
- **Signature step:** `honest-and-slow`
- **Question:** A small backup store has suddenly become slow. Network and disks are fine, and the log says that the write policy was changed to "Write Through". What should one look at? A: the color of the cable. B: the battery on the disk card. C: the clock. Answer: B.

## Tests that only this twin has

- The two figures add to 10 on every step.
- No data is lost on any step, a power cut included.
- The same alarm during a test and outside of one leads to different advice.
- With an exhausted battery the card never stamps before the shelf.

## Open questions

- How much slower does the DD3300 really get? Dell says "noticeable". The 0.4 is made up, and a measured figure would carry the whole twin.
- Does the store slow down during the test itself? On older cards it does. On this one Dell's article says that the test has no effect on speed, and step 2 follows that.
- Is the DD3300 still on sale, and do its successors use a card with a battery or one with a capacitor? If the second, the idea holds only for this model and the older servers with the same card.
- Does the Data Domain's own screen show the alarm, or only the server underneath? The article points to the server's log. That would explain why nobody reads it.
