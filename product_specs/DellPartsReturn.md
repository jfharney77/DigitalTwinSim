# Dell parts return: sends the new part first, on trust, and makes the dead one worth its full price if it is forgotten on a shelf

- **Twin:** `DellPartsReturn` · **Family:** lifecycle · **Status:** proposed
- **Nearest twin:** `DellKeepYourHardDrive` is the paid right to keep one kind of dead part. `DellTechDirect` orders a part in three minutes. `DellLogisticsOnlineInventory` keeps new parts on your own shelf. All of them end when the machine runs. This one begins there, with a box that nobody needs any more.

## The idea

A fan in a server has died, and the contract covers it. Dell could say: send us the old one, and we will see. Then the server would stand still for a week. So it is done the other way round. The new one comes first, on trust, and the server runs by noon. In the box lies a label for the way back. That is the second half of the bargain, and it has a date: ten days. From this moment the old fan is an odd object. For the one who has it, it is rubbish. For the one who waits for it, it counts as a fan. If it doesn't come back, Dell may ask for the price of a new one. So a worthless thing on a shelf carries a debt, and it is never greater than on the day when one is glad that all is well again. In a large company with many such boxes nobody is careless. The one who changed the part thinks that the post room will do it, and the post room waits for somebody to tell it.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| In the US a defective part goes back "within 10 days of receiving the replacement", unless Dell says otherwise | quoted from Dell, summarised ([article 000178919](https://www.dell.com/support/kbdoc/en-us/000178919/returning-service-parts-to-dell-us-only)) |
| If it doesn't, Dell may suspend the warranty service or charge "the then-current standard price for the part" | quoted from the same article |
| The packing slip says whether Dell wants the part back at all | read in the same article |
| The old part travels in the box of the new one, with a prepaid label. A lost label can be replaced | read in the same article |
| The terms of the basic warranty say the same. A part that is sent ahead isn't charged if the old one is returned in time, and a suspension doesn't make the warranty last longer | read from Dell, summarised ([warranty terms](https://www.dell.com/en-us/legal/lp/art-limited-hardware-warranties)) |
| Data should be saved and removed from a part before it goes back | read in the first article |
| 20 parts in a quarter, and how many are late | illustrative |

**Added up:** Of 20 parts, 16 come back in time and 4 don't. Three of the four are found and sent late, which makes 19, and one is gone. 19 and 1 are 20.

## The picture

No address of a picture was seen. Use a drawing of a shelf with open cartons and a wall calendar. Do not copy anything.

## The map

A workshop with a door to the corridor. On the bench lies a server with its lid open, and a new fan is turning in it. **Beside it stands the carton in which the fan came, open, with a label for the way back stuck inside the lid.** **On the label is a small clock, and it has already started.** The old fan lies next to the carton. It would take two minutes to put it in. **Along the wall is a shelf with a dozen such cartons, some closed, some with a cup on top, and above each one floats a thin thread that leads out of the window.** The threads end at a far warehouse, where somebody has a list with empty boxes to tick. At the end of the shelf, behind a printer, is one more carton with a layer of dust. **From its thread hangs a price tag.** By the door is a trolley for the post, and it is empty. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-second-half`. **Ledger:** the 20 parts that fail in a quarter: not failed yet, old part still here in time, sent back, here too long. The total is 20 on every step.

| Step | What happens | To come / here in time / sent back / too long | Machines standing still |
|---|---|---|---|
| 1 | The quarter begins | 20 / 0 / 0 / 0 | 0 |
| 2 | Eight parts have failed. Eight new ones came, and all machines run | 12 / 8 / 0 / 0 | 0 |
| 3 | Somebody takes time for the trolley once a week | 5 / 4 / 11 / 0 | 0 |
| 4 | The quarter is over, and that somebody was on holiday for the last two weeks | 0 / 0 / 16 / 4 | 0 |
| 5 | Three cartons are found and sent late. The fourth is gone | 0 / 0 / 19 / 1 | 0 |

Step 4 makes the claim: the last column has been zero all the time. Nobody's work has suffered, no lamp is on, and four old parts have turned into four debts. There is no fault that could remind anyone. The bargain is a good one. It saves days of standing still, twenty times a quarter. What it costs is a habit: the server isn't repaired when it runs, but when the carton is on the trolley. Dell may be lenient about the three late ones or may not. About the fourth there isn't much to discuss.

## Components, builds and tour

- **Categories:** bench, carton, label, clock, old part, shelf, thread, price tag, trolley.
- **Builds:** Each carton closed on the spot. A trolley once a week. A forgotten shelf. A company with the paid right to keep its drives.
- **Signature step:** `everything-runs-and-four-are-owed`
- **Question:** A replacement part has arrived and works. Dell wants the old one back within ten days. What may happen if it stays on the shelf? A: nothing, since it is broken. B: Dell may charge the price of the part. C: the new part stops working. Answer: B.

## Tests that only this twin has

- The four figures add to 20 on every step.
- No machine waits for an old part to arrive at Dell.
- A part whose packing slip says "not wanted" is never counted as too long.
- A suspended warranty ends on the same day as before.

## Open questions

- The ten days and the label are for the US. Dell's article gives nothing yet for other countries, and the page has to say so.
- How strict is Dell in practice? The text says "may". No story from the forum was read, and a twin that only threatens would be unfair.
- Do larger contracts for servers have other terms? In many cases a technician takes the old part along. Then half of the trace falls away.
- What exactly is to be done about data on a drive that no longer answers? That is the subject of `DellKeepYourHardDrive`, and a link is enough.
