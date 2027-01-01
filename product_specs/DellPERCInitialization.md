# PERC fast initialization: hands over a new array after a minute, and goes on making it for days while you use it

- **Twin:** [`DellPERCInitialization/`](../DellPERCInitialization/README.md) · **Family:** storage · **Status:** built 2027-01-01. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPERC13` follows one write through a power cut, on an array that is long finished. The spec for `DellPERCPatrolRead` looks for bad places week after week. The spec for `DellPERCCapacityExpansion` makes an old array bigger. This one is about the first week of a new one.

## The idea

Eight disks become one large one, and one of the eight is always there for the case that another dies. For that to work, a sum has to stand on the disks that agrees with everything else on them. On new disks nothing agrees with anything. So somebody has to go once over every place and make it agree, and with large disks that takes days. There are two ways of dealing with it. The honest one is to lock the door, do the work, and open it when all is done. The other is to wipe the first page, say "ready" after a minute, let everybody in, and do the work at night between the guests' feet. That is what is chosen nearly every time, and with good reason, for who can wait a week for a server that has been paid for? But it ought to be known. The array says it is there, and it is there. It is slower than it will be, for days, and nobody who measures its speed in that first week measures the right thing.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A fast initialization takes about 30 to 60 seconds. It clears the start of the disk and the notes about the array, and writes no zeroes | read in a copy of Dell's guide to iDRAC8, summarised ([page 201](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=201)) |
| Five minutes afterwards a background initialization begins by itself | read in the same guide |
| A full initialization takes up to one to two minutes for each GB, and the server can't use the array while it runs | read in the same guide |
| If the server restarts during a full one, it stops, and a background one begins | read in the same guide |
| The background one can't be switched off for good. If someone cancels it, it is back after a few minutes | read in Dell's forum, summarised, a moderator's answer ([thread](https://www.dell.com/community/en/conversations/poweredge-hddscsiraid/perc-h710-slow-initialization/647f99aef4ccf8a8ded1bed8)) |
| One user with eight SAS disks had 4% after six hours. With the rate at 90% in place of 30% and a new start it was 20% after nine | read in the same thread. It also reports that the work slowed down again later |
| Servers come from Dell with the fast kind | read from Dell, summarised ([article 000064995](https://www.dell.com/support/kbdoc/en-ie/000064995/poweredge-perc10-full-initialization-silently-partially-initialize-a-virtual-disk)) |
| Two old firmware versions of the PERC 10 stopped the full kind too early on disks over 2 TB and said nothing | read in the same article |
| An array of 6,000 GB, looked at for its first week of 168 hours | illustrative |

**Added up:** 6,000 GB at one minute each are 100 hours, and at two minutes 200, which is more than the week has. 4% in six hours makes 150 hours for the whole. 20% in nine hours makes 45, and that is the best case, because the pace didn't last.

## The picture

No address of a picture was seen. Use a drawing of a shop that is open while the shelves are still being put up. Do not copy anything.

## The map

Eight disks stand side by side as tall columns, cut into the same thin rows. **A row whose sum agrees is green, and one that hasn't been looked at yet is grey.** A small worker goes along the rows from the top, one after the other. **In front of the columns is a door. In one build it is shut until the worker is at the bottom. In the other it stands open after a minute, and people run past him with parcels.** Each time one runs past, he waits. **Above the door hangs a sign that says "ready", and it says so in both builds, only on different days.** Beside it a needle shows the speed, and a thin line shows where it will stand next week. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `first-week`. **Ledger:** the 168 hours of the first week: door shut, open while the work goes on, open and finished. The total is 168 on every step.

| Step | What happens | Shut / open and working / finished | Agrees on day 2 |
|---|---|---|---|
| 1 | Full, at one minute for each GB | 100 / 0 / 68 | 48% |
| 2 | Full, at two minutes for each GB | 168 / 0 / 0 | 24% |
| 3 | Fast, and nobody touches the settings | 0 / 150 / 18 | 32% |
| 4 | Fast, with the rate raised to 90% | 0 / 45 / 123 | 100% |
| 5 | Full, and somebody restarts the server after 40 hours | 40 / 128 / 0 | 5% |

Step 3 makes the claim: the array opens in the first minute and is finished on the seventh day. Step 5 is the cost of impatience, for the forty hours behind the shut door were for nothing. The last column looks at hour 48 and leaves out the first six minutes. The rate in step 4 isn't free either, because what the worker gets is taken from the people with the parcels.

## Components, builds and tour

- **Categories:** disk, row, sum, worker, door, sign, rate, speed needle.
- **Builds:** The shut door. The open door. The open door with a high rate.
- **Signature step:** `open-before-it-is-done`
- **Question:** A new server is measured on its second day and is slower than promised. What is the first thing to look at? A: the network. B: whether the array is still being made. C: the processor. Answer: B.

## Tests that only this twin has

- The three figures add to 168 on every step.
- The door is never shut in a build that begins with a fast initialization.
- Cancelling the background work never ends it.
- The needle reaches its final place only when every row is green.

## Open questions

- What happens if a disk dies in the middle of the week? Rows that were never written hold nothing worth having. What the controller does with rows that were written before the worker came wasn't read, and the twin must not guess.
- Step 5 assumes that the background work begins again from the top. Dell says that it begins, not where.
- Times from the iDRAC8 guide are ten years old. Flash disks are far faster, and no figure for a PERC 12 or 13 was read.
