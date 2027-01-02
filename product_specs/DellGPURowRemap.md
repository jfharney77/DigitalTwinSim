# PowerEdge GPU row remapping: has spare rows for bad memory, puts them in only at a reset, and throws the card out with 504 of them unused

- **Twin:** `DellGPURowRemap` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellFaultResilientMemory` keeps a part of a server's memory twice. `DellPERCPatrolRead` finds bad spots on disks while others can mend them. `NvidiaA100` is about how such a card calculates. This one is about the few rows that lie in reserve, and about the moment at which one may use them.

## The idea

The memory on a large graphics card is so dense that a cell breaks now and then. So the makers have built in spare rows, a few in each part. If a row goes bad, the card notes it: in future, whoever asks for this row gets that one. It is an elegant repair, without a screwdriver, and it lasts for the life of the card. But it doesn't happen at once. In the middle of work the addresses can't be moved. The card writes the repair down and waits for somebody to reset it. If the error was a bad one, the job has died anyway. Now it depends on what one does next. Most people start the job again. It runs, and the bad row is still there. It may be hit in the next hour or never. Whoever gives the card a minute's rest first has a sound one. And someday there is no spare left in just that part, and then the many elsewhere are of no use.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Each part of the memory has spare rows, and up to 512 rows can be replaced on a card | read at NVIDIA, summarised ([page](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/row-remapping.html)) |
| "The process of row-remapping requires a GPU reset to take effect". Then it holds for the life of the card | quoted from the same page |
| Before this, older cards could leave out only 64 places, and by software | read in the same page |
| A card is a case for exchange if a part that already has eight rows replaced after bad errors needs another, or if 512 is reached. NVIDIA's own test has the last word | read at NVIDIA, summarised ([page](https://docs.nvidia.com/deploy/a100-gpu-mem-error-mgmt/rma-policy-thresholds-for-row-remapping.html)) |
| On the newest kind, Blackwell, a whole spare channel can step in | read in the same page |
| On the XE8640, XE9640 and XE9680 with H100 cards one of the error counts could show an absurdly large number. It was a mistake in counting and not a sign of bad memory, and a newer driver cures it | read from Dell, summarised ([article 000317812](https://www.dell.com/support/kbdoc/000317812/nvidia-h100-gpu-nvidia-smi-output-reports-incorrect-aggregate-sram-correctable-value?lang=en)) |
| One bad row, and later eight in the same part | illustrative. It is a rare misfortune and not the usual course |

**Added up:** 512 less 1 is 511. With eight in one part 512 less 8 is 504, and for the ninth in that part there is still no place.

## The picture

No address of a picture was seen. Use a drawing of a theater with folding seats at the end of each row. Do not copy anything.

## The map

A theater, seen from above, with many blocks of seats. **At the edge of each block stand eight folding chairs with a ribbon round them, and they belong to this block alone.** In the middle of one block a seat is broken, and a spring sticks out. **At the entrance hangs the seating plan. Somebody has already written on it in pencil: for seat 17 take folding chair 1.** **But the performance is on, and during the performance the plan isn't changed.** People come and go, and now and then somebody steers towards seat 17. At the door stands an usher with a hand on the light switch. If they turn the light on for a minute and everybody leaves, the chair is moved. In the last drawing one block has no folding chairs left, and in all others the ribbons are untouched. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `written-in-pencil`. **Ledger:** the 512 possible replacements of a card: in use, noted and waiting for a reset, free. The total is 512 on every step.

| Step | What happens | In use / waiting / free | Is a known bad row still being used? |
|---|---|---|---|
| 1 | The card is new | 0 / 0 / 512 | no |
| 2 | A row fails badly. The job dies, and the card notes the repair | 0 / 1 / 511 | yes |
| 3 | The job is started again at once | 0 / 1 / 511 | yes |
| 4 | The card is reset between two jobs | 1 / 0 / 511 | no |
| 5 | Years later eight rows in the same part have been replaced, and a ninth fails | 8 / 0 / 504 | yes, and for good |

Step 3 makes the claim: the repair has been found, paid for and written down, and the card works on with the bad row. Everything is running and nothing is in order. What is missing is a minute in which nobody calculates. For a job over a thousand cards that minute is dear, and so it is put off. Step 5 has the harder arithmetic. 504 spares are left, and the card is a case for exchange. A reserve that is spread out evenly covers bad luck that is spread out evenly. If misfortune always strikes in one place, it is used up there and nowhere else.

## Components, builds and tour

- **Categories:** theater, block, seat, folding chair, seating plan, pencil note, usher, light switch.
- **Builds:** A reset after each error. Jobs started again at once. Eight errors in eight parts. Eight errors in one.
- **Signature step:** `the-plan-is-right-and-not-in-force`
- **Question:** After a memory error a graphics card has noted a replacement row. What does it need before it uses that row? A: a new driver. B: a reset. C: a technician. Answer: B.

## Tests that only this twin has

- The three figures add to 512 on every step.
- A note becomes a replacement only through a reset.
- No replacement is ever undone.
- Eight errors in eight different parts leave the card in service.

## Open questions

- Does the card itself keep jobs off the bad row until the reset? NVIDIA's software can set aside a page in the meantime, from memory. If so, step 3 is less dangerous than it is told here, and the sentence has to be softened.
- How many parts does such a card have, and how many spares in each? The eight come from the rule for exchange and not from a data sheet.
- What does Dell show of it in the server's own management? A line there that says "reset me" would be a good thing for the map. It should be looked up.
- The wrong count on the H100 is about another kind of memory on the card. The twin must not name that count as a sign for bad rows.
