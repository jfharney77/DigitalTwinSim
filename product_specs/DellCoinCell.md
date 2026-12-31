# PowerEdge coin cell: keeps the clock while the plugs are out, and since a firmware update an empty one is a note in a log and no longer an alarm

- **Twin:** `DellCoinCell` · **Family:** server · **Status:** proposed
- **Nearest twin:** The spec for `DellChassisIntrusion` needs this cell to watch the lid. `DellPowerEdgeR760` has it as a dot on its map. The spec for `DellSupportAssistBusiness` sends for somebody before anything breaks. Here is a part for the price of a coffee, and the question is who hears of it when it is empty.

## The idea

In every server, however large, there is a cell of the kind that is also in a kitchen scale. As long as the plugs are in, it has nothing to do. When they are out, it alone keeps the time. So nobody misses it when it is empty, since a server's plugs are never out. For years the server complained all the same. An amber light came on, an alarm went out, and somebody took a large machine out of service to change a cell that was of no use at that moment. That was a nuisance, and Dell changed it. With the newer firmware the cell has disappeared from the list of parts that are watched, and only a line in the log says that it is empty. That is sensible, and it has a price. On the day when the whole building really has no power, the servers with an empty cell come back and think that it is some other year. And everything that depends on the date, a certificate or a log, is wrong at the very moment when one wants to find out what happened.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| The cell keeps the clock and the watch on the lid when the mains is gone | read from Dell, summarised ([article 000227413](https://www.dell.com/support/kbdoc/en-us/000227413/poweredge-coin-cell-cmos-battery-changes)) |
| Since August 2024, on servers of the 14th generation with new firmware, the cell isn't watched any more. It has gone from iDRAC and from every interface through which one could ask | read in the same article. The 15th and 16th followed |
| Instead, one line of the kind "information" is written when the server starts, and the question that had to be answered with a key is gone | read in the same article |
| Another such line says that the watch on the lid may not work until the cell is changed | read in the same article |
| On Intel servers, taking the cell out used to erase the BIOS settings. With the new BIOS it doesn't. On AMD servers it never did | read in the same article |
| It is a CR2032, and a server runs without it | read in Dell's forum, summarised, a moderator's answer about a T420 ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/the-cmos-battery-has-failed/6692a4c02239c86d6a4e8498)) |
| iDRAC took its time from the BIOS clock, and with that clock five hours out, the log was five hours out, in spite of a time server | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/poweredge-hardware-general/where-does-idrac-get-its-time-from/65f227cfa91d187ccb8de2c8)) |
| To reach it, the air shroud and the card risers may have to come out | read from Dell, summarised ([article 000234357](https://www.dell.com/support/kbdoc/en-aw/000234357/poweredge-how-to-replace-cmos-battery?lang=en)) |
| That the old alarm turned the light on the front amber, and that the clock lives off the mains as long as it is there | from memory |
| How long a cell lasts | not known, Dell gives no figure in what was read |
| 100 servers, ten with an empty cell | illustrative |

**Added up:** If changing a cell takes a server out of service for half an hour, ten cells are five hours. If nobody changes them and nothing happens, it is none. If the power goes, ten servers come back with a wrong date.

## The picture

No address of a picture was seen. Use a drawing of a large machine with a very small clock in it. Do not copy anything.

## The map

A server from above, and in it, small beside a processor, a round cell. **From the cell leads a thread to a tiny clock and a second one to a switch under the lid.** Thick cables come from the mains. **As long as they are there, the threads hang slack, and the clock is fed by them.** The visitor pulls the cables. **If the cell is full, the thread goes tight, and the clock runs on. If it is empty, the hand falls to the first of January.** On the front there is a lamp. **In the old build it glows amber for an empty cell. In the new one it stays dark, and in a thick book a line is written that nobody has open.** A row of 100 such servers stands behind. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `small-clock`. **Ledger:** 100 servers: cell good, empty with an alarm, empty with only a line in the log. The total is 100 on every step.

| Step | What happens | Good / alarm / line in the log | Clocks that are right |
|---|---|---|---|
| 1 | All are new | 100 / 0 / 0 | 100 |
| 2 | Some years later, with the old firmware | 90 / 10 / 0 | 100 |
| 3 | The new firmware is installed | 90 / 0 / 10 | 100 |
| 4 | A weekend without power, and Monday morning | 90 / 0 / 10 | 90 |
| 5 | The ten cells have been changed and the clocks set | 100 / 0 / 0 | 100 |

Step 3 makes the claim: ten alarms are gone, and not one cell is better. Step 4 is the cost. The first two figures are as they were, and only the last column has moved.

## Components, builds and tour

- **Categories:** cell, clock, lid switch, mains, lamp, log, time server, certificate.
- **Builds:** Old firmware. New firmware. New firmware with a time server that sets things right after the start.
- **Signature step:** `ten-alarms-gone-and-no-cell-better`
- **Question:** After a power cut three of 100 servers have a date years ago. What was wrong before the power cut? A: nothing. B: the cell was empty, and it was in the log. C: the clock was broken. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With the mains on, a clock is right whatever the state of its cell.
- The firmware never changes the number of empty cells.
- Without mains and with an empty cell, the lid isn't watched either.

## Open questions

- When exactly is the line written? The article names the start of the server for one of the two. A server that isn't restarted for two years might say nothing for two years.
- Does a server of the 17th generation behave in the same way? It isn't named.
- Whether a time server puts everything right depends on the system. The forum's case shows that for iDRAC's log it didn't.
