# PowerEdge power budget: can't read its fans any more, reckons them at full speed, and declares a good spare supply useless

- **Twin:** `DellFanPowerBudget` · **Family:** server · **Status:** proposed
- **Nearest twin:** `DellMatchedPowerSupplies` turns off a supply that doesn't match. The spec for `DellPowerLossThrottle` slows a server while a cord is out. `DellPowerEdgeR860` loses its spare at a weak wall socket. Here all the hardware is sound, and the server does a sum with a wrong number in it.

## The idea

A server with two power supplies can lose one and run on. But that is only true if the other can carry everything alone. So the server keeps a budget: so much for the processors, so much for the memory, so much for the fans. If the sum is below what one supply gives, it says that it has a spare. After an update of its management chip one server couldn't read its fans. They turned as before, and the chip wasn't allowed to ask them. What does a careful bookkeeper do with a figure that is missing? They put in the largest one it could be. So the book had every fan at full speed, and the sum went over the edge. The server reported in red that its spare was gone and that it needed more power than it had. Two healthy supplies were in it, and the meter at the wall hadn't moved.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| With iDRAC10 in the versions 1.30.40.51 or 1.30.60.5x the message can come that the redundancy of the supplies is lost, and another that the needed power is above what is there | read from Dell, summarised ([article 000521854](https://www.dell.com/support/kbdoc/en-mk/000521854/idrac10-rdu0012-and-pwr1007-events-after-firmware-update?lang=en)) |
| All supplies are connected and sound when it happens | read in the same article |
| The part that plans the power lacks the permission to read the list of fans. So it puts each at its greatest power, and the sum becomes too large for one supply | read in the same article |
| It concerns servers of the 17th generation that have the rule for two separate feeds switched on and run close to their budget | read in the same article |
| Until the repair Dell advises switching the rule to "not redundant". The repaired version was planned for October 2026 | read in the same article |
| 1,500 W a supply, 1,200 W for the server, 150 W for the fans and 400 W at full speed | illustrative. Dell gives no figures |

**Added up:** 1,200 and 150 are 1,350, and one supply of 1,500 can carry that. 1,200 and 400 are 1,600, and it can't. Two supplies together have 3,000, so 1,650 are free in the first case and 1,400 in the second.

## The picture

No address of a picture was seen. Use a drawing of a bookkeeper and a locked engine room. Do not copy anything.

## The map

An office over an engine room. At a desk a bookkeeper writes a sheet with two entries, and at the bottom is the sum. **Through a window in the floor they used to see the fans and read their dials. Since yesterday a blind hangs in front of it.** Below, the fans turn quietly, as they always have. **On the sheet, in the line for the fans, a small number is crossed out and a large one stands beside it.** At the wall two equal barrels are drawn, and a mark shows how much one of them holds. **The sum is above the mark, and a red lamp burns.** Outside, at the cable from the street, hangs a meter, and its needle is where it was last week. Somebody with a new barrel on a trolley is already coming up the stairs. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `the-largest-it-could-be`. **Ledger:** the 3,000 W of both supplies, as the server has them in its book: for the server, for the fans, free. The total is 3,000 on every step.

| Step | What happens | Server / fans / free | Needed from one supply of 1,500 W |
|---|---|---|---|
| 1 | The server runs, and its book is right | 1200 / 150 / 1650 | 1,350, and it is enough |
| 2 | After an update the fans can't be read. The book takes the worst case | 1200 / 400 / 1400 | 1,600, and red alarm |
| 3 | Somebody measures at the wall. It is 1,350 W as before | 1200 / 400 / 1400 | 1,600 in the book, 1,350 in truth |
| 4 | By Dell's advice the rule for the spare is switched off, and the alarm stops | 1200 / 400 / 1400 | not asked any more |
| 5 | The repaired version can read the fans again, and the rule goes back on | 1200 / 150 / 1650 | 1,350, and it is enough |

Step 2 makes the claim: not one watt has changed, and a server that was safe yesterday calls itself unsafe. The bookkeeper has done nothing foolish. If one doesn't know, the largest figure is the careful one. It only happened that the careful figure and the alarm stood so close together. Step 4 buys quiet at a price, for from then on a real loss of the spare wouldn't be reported in the same way either. So somebody has to remember to do step 5. A new power supply, which is the first thing one thinks of, would have cost money and changed nothing.

## Components, builds and tour

- **Categories:** office, sheet, window in the floor, blind, fan, barrel, mark, red lamp, meter at the street.
- **Builds:** Everything read. Fans unread in a server near its limit. Fans unread in a server with plenty to spare. The rule switched off.
- **Signature step:** `the-blind-is-down`
- **Question:** After a firmware update a server reports that one supply can't carry it. Both are sound, and the measured power is as before. What should one suspect? A: a broken supply. B: a wrong figure in the server's own budget. C: a power cut. Answer: B.

## Tests that only this twin has

- The three figures add to 3,000 on every step.
- The measured power is 1,350 W on every step.
- The alarm depends on the book and never on the meter.
- With a server budget of 1,000 W the same missing figure raises no alarm.

## Open questions

- Did the repaired version come out in October 2026 as planned? It should be looked up, and the page needs a date.
- Does the server also slow itself down because of the false sum? One of the messages speaks of degraded performance. If it does, the fault costs more than a red lamp, and step 2 should show it.
- Do the fans really stay quiet? The article speaks of power that is assigned to them and not of their speed.
- What is left switched off at step 4? Dell's article names the setting. Whether a supply that really fails is still reported wasn't read.
