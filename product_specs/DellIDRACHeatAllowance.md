# iDRAC inlet temperature history: gives a server 876 warm hours a year, and counts how many of them are used

- **Twin:** [`DellIDRACHeatAllowance/`](../DellIDRACHeatAllowance/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR360` shows how long a server lasts when the cooling of its cupboard fails on one day. `DellPowerEdgeR660xs` shows what the height above the sea takes away. `DellPowerEdgeR760xd2` lists the parts that aren't allowed in a warm room. Here the limit isn't a temperature but a number of hours, and it is added up over a year.

## The idea

A server may stand in air of up to 35 degrees all the time. It can also stand in warmer air, only not for long. That sounds vague, and in Dell's papers it isn't. For most of the really warm range it is one hour in ten over a year, and for the hottest part one in a hundred. Whoever cools a hall with outside air lives on this. In most places there are only a few weeks that are too warm, so why buy a cooling machine for them? But nobody can feel how much of the allowance has been used. A hot Tuesday harms nothing, and neither does the next one. What harms is the sum. So the management chip in each server keeps a book. It writes down every hour of the last twelve months in which the air at the front was too warm. At eight tenths of the allowance it gives a warning, and when it is used up it calls it critical. The server doesn't stop, and nothing has broken. One has only lived beyond one's means, and it is written down for seven years.

## What is known

"Summarised" means the page was read on 2026-12-30 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| For a PowerEdge R760 of class A4: up to 35 °C without a limit, from 35 to 40 °C for 10% of the yearly running time, from 40 to 45 °C for 1% | read in Dell's R760 manual at a manuals site, summarised ([page 39](https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=39)) |
| The management chip records the temperature at the inlet and says what share of the time was above two lines, 42 and 47 °C. That is 40 and 45 with 2 degrees for the sensor's error | read in Dell's guide to iDRAC8 at a manuals site, summarised ([page 105](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=105)) |
| 10% above the first line over 12 months and 1% above the second are allowed. Hours above the second count for the first as well | read in the same guide |
| A warning comes at 8% and at 0.8%, and a critical event at 10% and at 1% | read in the same guide |
| It counts only while the server is on, keeps up to seven years, and can't be wiped by the owner | read in the same guide, [page 104](https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=104) and page 105 |
| Reading the history needs an Enterprise licence | read on page 104 |
| In 2011 Dell put the same thing as 900 hours at 40 °C and 90 hours at 45 °C a year | read at [InfoWorld](https://www.infoworld.com/article/2272567/dell-warranties-servers-for-fresh-air-cooling-2.html), summarised |
| The weather of the year in the trace | illustrative |

**Added up:** A year has 8,760 hours. 10% are 876, or 36 and a half days. 1% is 88 hours, or not quite four days. The warnings come after 701 hours and after 71.

## The picture

No address of a picture was seen. Use a drawing of a thermometer with an hour counter beside it. Do not copy anything.

## The map

On the left is a hall with a window that is open to the street, and a row of servers behind it. **At the front of one of them a small thermometer sticks out into the air. Two lines are drawn on it, one at 42 and one at 47 degrees.** From it runs a paper strip with a square for each day of the last year. **Beside the strip stand two glasses. The large one holds 876 drops, and the small one 88.** Each hour above the first line lets a drop fall into the large one, and above the second line into both. **On each glass a mark shows eight tenths.** An hour that is older than a year leaves the glass again below. The cooling machine stands in a corner, unplugged. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `warm-year`. **Ledger:** the last 8,760 hours: below 42 °C, between 42 and 47, above 47. The total is 8,760 on every step.

| Step | What happens | Below / between / above | Share above 42 °C |
|---|---|---|---|
| 1 | A year with the cooling machine | 8760 / 0 / 0 | 0% |
| 2 | It is turned off, and June is over | 8260 / 500 / 0 | 5.7% |
| 3 | The end of July. A warning is written | 8059 / 701 / 0 | 8.0% |
| 4 | A heat wave with some hours above the second line | 7980 / 740 / 40 | 8.9% |
| 5 | September. The allowance is used up | 7884 / 805 / 71 | 10.0% |

Step 5 makes the claim: no single hour was forbidden, and the year was. The same step is the cost. The message comes when nothing can be done about it any more, except to wait until the hours of last June are more than a year old.

## Components, builds and tour

- **Categories:** thermometer at the inlet, two lines, twelve months, two allowances, warning at eight tenths, event log, licence, cooling with outside air.
- **Builds:** A hall with a cooling machine. One with outside air in a cool town. The same in a hot town, where the allowance is gone in June.
- **Signature step:** `no-hour-was-forbidden`
- **Question:** A server stood in air of 43 degrees for 20 hours last August. Nothing else happened that year. What does the chip report? A: a critical event. B: nothing, since 20 hours are far below the 701 at which it warns. C: that the server was damaged. Answer: B.

## Tests that only this twin has

- The three figures add to 8,760 on every step.
- An hour above 47 °C always counts for both allowances.
- The warning never comes before 8% or 0.8%, and always before the critical event.
- An hour that is older than twelve months no longer counts.

## Open questions

- The two papers don't fit together. The R760 allows one hour in ten from 35 to 40 °C, and only one in a hundred above 40. The chip in the older guide allows one in ten above 42. An older tower, the [T640](https://www.manualowl.com/m/Dell/PowerEdge-T640/Manual/593072?page=12), runs at up to 40 without a limit and above that for 1%. The twin must take one server and its own chip.
- Does the present chip, the iDRAC10, still keep this book? The page read about it shows only the current temperatures.
- What follows from a used-up allowance? Whether Dell refuses a repair because of it wasn't read anywhere, and the twin mustn't say so.
