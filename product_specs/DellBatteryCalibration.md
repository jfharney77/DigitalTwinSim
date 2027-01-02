# Dell laptop battery calibration: runs the battery empty once so that the gauge learns the truth, and gives not one minute more

- **Twin:** `DellBatteryCalibration` · **Family:** client · **Status:** proposed
- **Nearest twin:** `DellLongLifeBattery` has more left in its third year. `DellExtendedBatteryService` pays for a new battery. `DellPeakShift` uses the battery at the dear hours. They are all about how much is in it. This one is about the needle, and about the difference between having less and being told less.

## The idea

Nobody can look into a battery. What a laptop shows as sixty percent is a calculation: so much was in it when it was full, so much has gone out since, so this much must be left. The second number is measured. The first one is remembered. A battery holds a little less each month, and the memory lags behind, above all if the laptop is nearly always on the plug and never gets down to the bottom. So the sum is done properly with a wrong beginning. It goes well for a long time. At forty percent all is fine. At twenty the battery is empty, and the laptop goes dark in the middle of a sentence, since it had planned its warning for ten. The cure is odd. One fills it up and runs it down to the last drop. At the top and at the bottom there is nothing to calculate, and the laptop sees how much really lay between. After that the needle is right. The battery is as tired as before, but now it says so.

## What is known

"Summarised" means the page was read on 2027-01-01 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Dell describes a calibration cycle for laptops whose battery empties quickly or whose percentage "drops suddenly", for example from 20% to 6% | read from Dell, summarised ([article 000205559](https://www.dell.com/support/kbdoc/en-us/000205559/how-to-perform-a-battery-calibration-cycle-on-a-dell-laptop)) |
| One cycle: set charging to Standard in the BIOS, charge to 100%, pull the plug, work until it turns itself off, and charge to 100% without a break | read in the same article |
| It may take several hours, and Dell recommends up to three cycles | read in the same article |
| Somebody with a used Precision 5550 tells of sudden darkness at 30 to 40%, though the battery's health was called excellent. People in the forum suspect weak cells | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/precision-mobile-workstations/dell-precision-5550-shuts-down-unexpectedly-at-3040-battery/6a4f51e27644bf78af16bc30)) |
| With a three-year-old battery that held about a third, calibrating didn't help | read in Dell's forum, summarised ([thread](https://www.dell.com/community/en/conversations/latitude/dell-latitude-re-calibration-problem/672c3e114dde7f56591b4de2)) |
| The gauge counts what flows out and sets it against a remembered full charge | from memory |
| A battery of 60 Wh that holds 48, and a laptop that uses 12 W | illustrative |

**Added up:** The gauge reckons with 60 Wh and there are 48, so 12 exist only in the book. When all 48 are used the gauge shows 12 of 60, which is 20%. At 12 W, 48 Wh last four hours, before the cure and after it.

## The picture

No address of a picture was seen. Use a drawing of a water butt with a float gauge beside it. Do not copy anything.

## The map

A tall tank with thick walls, and nobody can see in. Beside it is a dial with a needle, and a small clerk turns it. **The clerk has a slip on which stands "sixty when full", in old ink.** At the tap is a meter, and for each liter that goes out the clerk moves the needle on a little. The clerk is exact. **In a cut through the wall one sees what the clerk can't see: at the bottom a thick layer of chalk has settled, and above it there is less room for water than there once was.** **The needle stands at twenty, and from the tap comes a last drop.** At the edge hangs a calendar with three long days marked. On the last one the tank is filled to the brim and then emptied altogether. **Beside it lies a new slip: "forty-eight when full".** The layer of chalk is as thick as before. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `dark-at-twenty`. **Ledger:** the 60 Wh that the gauge reckoned with at first: used, really there, only in the book, struck off. The total is 60 on every step.

| Step | What happens | Used / there / only in the book / struck off | On the screen |
|---|---|---|---|
| 1 | The battery is full, and the plug is pulled | 0 / 48 / 12 / 0 | 100% |
| 2 | Two hours of work | 24 / 24 / 12 / 0 | 60% |
| 3 | Two more hours. The laptop goes dark without a warning | 48 / 0 / 12 / 0 | 20% |
| 4 | A calibration cycle. Full, and then empty to the end, and the gauge has seen both | 48 / 0 / 0 / 12 | 0% |
| 5 | Full again | 0 / 48 / 0 / 12 | 100% |

Step 3 makes the claim: the calculation was right at every point, and its first number was three years old. Step 5 looks like step 1, and that is the whole trick. The screen shows 100% both times, and the laptop runs four hours both times. What has changed is the end. It now comes at the place where it is written, with a warning ten minutes before, and the file is saved. The cure costs half a day on which the laptop is of little use. It also costs the battery a full charge of its life, so one doesn't do it each month. And if the needle jumps again a week later, it isn't the needle.

## Components, builds and tour

- **Categories:** tank, chalk, tap, meter, dial, clerk, old slip, new slip, calendar.
- **Builds:** A new battery. An old one with an old slip. The same after calibration. One with a cell that gives up early.
- **Signature step:** `twenty-percent-of-nothing`
- **Question:** After calibration a laptop no longer goes dark at 20%. What has changed? A: the battery holds more. B: the gauge knows how little the battery holds. C: the laptop uses less. Answer: B.

## Tests that only this twin has

- The four figures add to 60 on every step.
- The running time is the same before the calibration and after it.
- With a new battery, calibration changes nothing.
- The screen never shows less than what was used would make it show.

## Open questions

- Does a modern Dell laptop learn the full charge by itself on ordinary days? Many gauges do so bit by bit, from memory. Then the cure is for laptops that always stay on the plug, and the page should say that.
- Does the laptop go dark at the cells' limit without any warning, as in step 3? Two people in the forum tell of it. Dell's article speaks only of a sudden drop.
- Forum stories of darkness at 30% often end with a bad cell. The twin needs the fourth build, so that nobody calibrates a battery that should be changed.
- A swollen battery must not be run through such a cycle. `DellSwollenBattery` tells of that, and a link to it belongs on the page.
