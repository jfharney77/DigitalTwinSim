# PowerStore performance policy: ranks volumes as high, medium or low, and changes nothing until somebody agrees to be low

- **Twin:** `DellPowerStorePerformancePolicy` · **Family:** storage · **Status:** proposed
- **Nearest twin:** The spec for `DellUnispherePowerMax` gives each rank a time of its own, and there the lowest rank is held back even in an empty house. This one is the opposite. It has only an order and no limits, and in an empty house it isn't there at all.

## The idea

On an array live the bookings, the web shop and the tests of the development team. When it gets crowded, the bookings should go first. So somebody sets them to "high", and that is right. The web shop hears of it and asks for the same, and with good reason. The developers have a deadline. After half a year everything is "high", and each has a mail in which it was approved. On the next crowded day all are as slow as before anyone had thought of ranks. The array has done nothing wrong. A rank isn't speed, it is a place in a queue, and if all stand in front, nobody does. The only setting that ever gave anybody anything is the one that nobody asks for. The bookings get faster on the day when the tests become "low". On all other days nobody notices, for as long as there is enough for everyone, the array doesn't look at the ranks.

## What is known

"Summarised" means the page was read on 2026-12-31 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Each volume has one of three ranks. If nobody chooses, it is medium | read from Dell, summarised ([best practices](https://www.dell.com/en-us/infohub/articles/dell-powerstore-best-practices-guide)) |
| The ranks only count when there isn't enough for all. Otherwise all volumes are treated alike | read from Dell, summarised ([paper on SQL Server](https://www.dell.com/en-us/infohub/articles/dell-powerstore-microsoft-sql-server-best-practices-1)) |
| If all have the same rank, all get the same, as fast as the system can | read in the same paper |
| It has no effect unless some are low while others are medium or high | read in the best practices |
| When it is crowded, high gets more than medium, and medium more than low | read in a copy of Dell's guide for the 1000X, summarised ([page 18](https://www.manualowl.com/m/Dell/PowerStore-1000X/Manual/593368?page=18)). This and the row above don't quite agree |
| Since PowerStoreOS 4.0 there are real limits as well, in requests or megabytes a second. They are something else and can be used together with the ranks | read in the best practices |
| How much more the higher rank gets | not known |
| An array that can do 100,000 requests a second. The bookings want 40,000. The others want 30,000 on a quiet day and 100,000 on a crowded one | illustrative |

**Added up:** On the crowded day 140,000 are wanted and 100,000 are there. If all are equal, each gets five sevenths of its wish, the bookings 28,600. If the others are low and wait until the bookings have had theirs, the bookings get all 40,000 and the others 60,000, which is 11,400 fewer.

## The picture

No address of a picture was seen. Use a drawing of a counter with a queue in which all hold the same ticket. Do not copy anything.

## The map

A counter with one clerk, and before it people from three houses, each in the colour of their house. **Each holds a ticket on which stands "high", "medium" or "low".** A lamp hangs over the counter. **As long as nobody has to wait, the lamp is off, and the clerk looks at no ticket.** When the queue gets longer than the rope, the lamp comes on. **Now he looks. If all tickets are alike, he puts them down again and goes on as before.** If some say "low", he waves the others forward. **Beside the counter is a machine from which one can draw tickets, and the pile of "high" is nearly used up. The pile of "low" is as thick as on the first day.** On the wall hangs a chart with three bars. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `counter`. **Ledger:** the 100 thousand requests a second that the array can do: bookings, all others, unused. The total is 100 on every step.

| Step | What happens | Bookings / others / unused | Is the lamp on? |
|---|---|---|---|
| 1 | A quiet day, everything medium | 40 / 30 / 30 | no |
| 2 | A quiet day, and the others have become low | 40 / 30 / 30 | no |
| 3 | A crowded day, everything medium | 28.6 / 71.4 / 0 | yes |
| 4 | A crowded day, everything high | 28.6 / 71.4 / 0 | yes |
| 5 | A crowded day, the bookings high and the others low | 40 / 60 / 0 | yes |

Step 4 makes the claim: everybody has been promoted, and nothing has moved. Step 5 is what it was meant for, and its cost stands in the middle, for somebody had to say yes to "low". That the higher rank gets all it wants is the simplest assumption. Dell doesn't say how the shares are reckoned.

## Components, builds and tour

- **Categories:** volume, ticket, clerk, lamp, queue, limit, bookings, tests.
- **Builds:** Nobody has chosen. Everybody is high. One has agreed to be low.
- **Signature step:** `everybody-is-high`
- **Question:** The bookings are too slow on Mondays. They are already set to high. What helps? A: a higher rank. B: setting something else to low. C: setting them to high again. Answer: B.

## Tests that only this twin has

- The three figures add to 100 on every step.
- With the lamp off, no change of rank changes a figure.
- If all have the same rank, it doesn't matter which.
- What one gains on a crowded day, the others lose, to the last request.

## Open questions

- Does "high" gain anything over "medium" if nobody is low? One of Dell's papers says no, and the older guide says yes. The twin mustn't choose before that is settled for today's version.
- The guide with the page number is for a model that is no longer sold. The two papers are newer.
- With limits, which came in 4.0, one could hold the tests back even on a quiet day. That is a second scenario, and it shows the difference between a rank and a ceiling.
