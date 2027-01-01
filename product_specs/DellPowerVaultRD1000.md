# PowerVault RD1000: holds a copy that is newest while it is plugged in, and safe only when it isn't

- **Twin:** `DellPowerVaultRD1000` · **Family:** storage · **Status:** proposed
- **Nearest twin:** `DellPowerProtect` keeps a copy behind a gap that opens for a short time, in a large firm. The spec for `DellPowerVaultML3` leaves tapes on a robot's shelf. Here the gap is a bag, and a person is the robot.

## The idea

A dentist's practice has one server and nobody for computers. In the evening the server copies its data to a disk in a hard shell, about as big as a cassette. While the disk is in its slot, it has everything up to today, and whatever attacks the server can reach it as well. Once somebody pulls it out and takes it home, no fire and no virus can touch it, but from that moment it grows old. It can't be both at once. So the practice has two or more of them, and one is always out of the house. How much is lost on a bad day depends on neither the disk nor its speed. It depends on when somebody last changed them over.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A slot, inside the server or beside it, and disks in a case that can be taken out | read from Dell, summarised ([older brochure](https://i.dell.com/sites/doccontent/business/smb/en/Documents/powervault-rd1000-customer-ready.pdf)) |
| Disks of 320 GB to 2 TB, without compression | read from Dell, summarised ([spec sheet, October 2015](https://i.dell.com/sites/doccontent/shared-content/data-sheets/en/Documents/FY16Q3_398_Dell_PowerVault_RD1000_SpecSheet_100115.pdf)) |
| Up to 80 MB/s in the outer slot with USB 3.0, and 35 MB/s in the inner one | read from the same sheet |
| Single files can be fetched directly, without winding | read from the same brochure |
| Dell's US shop lists disks of 1 TB and 2 TB, by way of its sales people | read from Dell, summarised ([page for the disks](https://www.dell.com/en-us/shop/povw/dell-rd1000-media), December 2026) |
| In Canada the 2 TB disk is listed at CA$1,410.81 | read from Dell, summarised ([shop page](https://www.dell.com/en-ca/shop/p/apd/440-bbfo/)) |
| The slot's own US page led to the home page | seen on the day of reading. So it may be off sale |
| Ten working days, and a full copy every evening | illustrative |

**Added up:** at 80 MB/s 1 TB takes 3.5 hours and 2 TB take 6.9. In the inner slot 2 TB take 15.9 hours, which is too long for one night. With a change every Friday, on the second Thursday the disk at home holds the first 5 days. The one in the slot holds 4 more, and today's work has no copy yet. 5 + 4 + 1 = 10.

## The picture

The address that Dell's Canadian page gives for the disk leads to a logo, not to a photograph. The brochure has pictures, and none has an address of its own. Use a drawing of the slot, the disk and the bag, and say that it is drawn. Do not copy anything.

## The map

A small practice on the left, a house on the right, a road between them. In the practice stands the server with a slot. **A disk sits in the slot, and a red line runs from the server right through it. On the kitchen table in the house lies a second disk, and no line leads to it.** On the road somebody walks with a bag. **On each disk stands a date. In the slot it changes every evening, and on the table it stands still.** A calendar with ten days hangs above. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `swap`. **Ledger:** the work of the last ten days: on a disk outside the house, only on the disk in the slot, on neither. The total is 10 on every step.

| Step | What happens | Outside / only in the slot / no copy |
|---|---|---|
| 1 | Thursday of the second week. The disks were changed on Friday | 5 / 4 / 1 |
| 2 | An attacker locks the server and the disk in its slot | 5 / 0 / 5 |
| 3 | The same Thursday in a practice that changes them every evening | 9 / 0 / 1 |
| 4 | The same attack there | 9 / 0 / 1 |
| 5 | Holidays. Nobody has changed anything for two weeks | 0 / 9 / 1 |

Step 4 makes the claim: a day lost and not a week, with the same two disks. Step 5 is the cost. The device works perfectly, a copy is made every evening, and there is nothing outside the house. No lamp says so.

## Components, builds and tour

- **Categories:** slot, disk, case, date on the disk, server, bag, calendar, person, program that makes the copy.
- **Builds:** A practice with 600 GB and a careful receptionist. A shop with 5 TB, which doesn't fit on one disk and needs something else.
- **Signature step:** `newest-or-safe`
- **Question:** The copy ran every evening without a fault, and the disk was never taken out. A virus locks everything. What is left? A: all of it but today. B: half. C: nothing. Answer: C.

## Tests that only this twin has

- The three figures add to 10 on every step.
- A disk that is outside never gets newer.
- An attack never reaches a disk that isn't in a slot.
- Without a person no day ever moves to "outside".

## Open questions

- Is the slot itself still sold? The disks are listed, and the page for the slot leads away.
- How many times can a disk be plugged in, and how long does it keep its data on a shelf? The sheets read don't say.
- Can the disk be encrypted? It is carried through the street, so the twin should answer that.
