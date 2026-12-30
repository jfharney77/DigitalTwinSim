# Live Optics: adds up the same minute on every server, and asks for a quarter of what everybody's worst minutes add up to

- **Twin:** [`DellLiveOptics/`](../DellLiveOptics/README.md) · **Family:** management · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerEdgeR9825` checks a sum before thirteen servers move into one. It takes the sum as given. This one is about how to add. `DellCloudIQ` watches machines that are already there.

## The idea

Before you buy storage somebody has to say how much work it will get. The quick way is to ask each server for its busiest moment and add them all up. It looks careful, and it is wrong. The mail server is busiest at nine, the payroll on the last day, the backup at night. They never meet. Live Optics is a free program of Dell's that watches all of them at the same time and lays the curves over each other. Then it adds minute by minute. In an example of Dell's with 344 virtual machines the quick way gives 4,454 operations a second and the other 1,219. The rest would have been bought for a moment that never comes. The catch is that it can only add what it has seen.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| 344 virtual machines: 4,454 IOPS when their peaks are added, and 1,219 when the curves are added first and the 95th percentile is taken. Dell gives this as 73% lower | read from Dell, summarised ([KB 000299135](https://www.dell.com/support/kbdoc/en-ae/000299135/live-optics-optical-prime-vmware-guest-vm-performance)) |
| "The more servers that are participating, the more inaccurate" the adding of peaks becomes | read from the same page |
| At least 24 hours are advised, so that the backups are in it. 4 hours are "the bare minimum" | read from the same page |
| It looks every 2 minutes, for 7 days at most | read from Dell, summarised ([questions and answers](https://www.dell.com/support/kbdoc/en-ie/000296715/live-optics-optical-prime-faq)) |
| It runs in memory, is not installed and changes nothing on the servers | read from Dell, summarised ([basics](https://www.dell.com/support/kbdoc/en-us/000297861/live-optics-basics-optical-prime)) |
| It is free | from memory. Check before building |
| How the 1,219 are spread over the day, the backup at 2 AM and a month's end that needs 2,000 | illustrative |

**Added up:** 4,454 - 1,219 = 3,235, which is 73%. The 95th percentile leaves out one minute in twenty. In a day that is 72 minutes, and in a week 8.4 hours.

## The picture

This is a program, and its pictures are screens.

- **Starting a run:** [Dell's page](https://www.dell.com/support/kbdoc/en-us/000230658/live-optics-complete-optical-prime-collection), [the first of eight screens](https://supportkb.dell.com/img/ka06P000000ojNoQAI/ka06P000000ojNoQAI_en_US_1.jpeg).

The address comes from Dell's page; the screens were not looked at. Pair the list of servers, the choice of duration and the button that starts. Show them live from Dell (skill, step 8). Do not copy them.

## The map

On the left the servers, each with **its own curve over one day**. In the middle the curves lie over each other, and above them runs **the sum, minute by minute**. A second line, far higher and flat, is **the sum of the peaks**. On the right the array that would be bought for each of the two. A grey strip at the edge shows the time that was not watched. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `add-up`. **Ledger:** operations a second in the quick sum: needed, bought for nothing. The total is 4,454 on every step.

| Step | What happens | Needed / for nothing |
|---|---|---|
| 1 | Every server names its worst minute, and all are taken as needed | 4,454 / 0 |
| 2 | Four hours are watched, on a Tuesday morning. The sum is small, and the backup is not in it | 700 / 3,754 |
| 3 | A whole day, the same minute on every server, one minute in twenty left out | 1,219 / 3,235 |
| 4 | The array is bought for that. On the last day of the month everybody is busy together | 2,000 / 2,454 |
| 5 | The run is done again over seven days with the month's end in it, and all minutes count | 2,000 / 2,454 |

Step 3 makes the claim. Steps 2 and 4 are its price: a sum over a time is worth as much as the time. The page should not end on "a quarter is enough". It should end on "which week did you watch?"

## Components, builds and tour

- **Categories:** the collector, how often it looks, how long it runs, peaks and the 95th percentile, reads and writes, delays, how full the disks are, what leaves the house and what does not.
- **Builds:** A county office with 40 servers whose old array is up for renewal. A shop whose year is decided in one week of November, for which a run in May is worse than none.
- **Signature step:** `the-same-minute-everywhere`
- **Question:** Three servers peak at 100, 200 and 300. What does storage for all of them need? A: 600. B: 300. C: nobody can say from these numbers. Answer: C.

## Tests that only this twin has

- The two figures add to 4,454 on every step.
- The sum of the curves is never above the sum of the peaks and never below the largest peak of one server.
- More servers make the distance larger, as long as their peaks fall apart. The test also has a case in which all peak together, and there the two sums are equal.
- A shorter run never shows a higher peak than the longer one it lies in.

## Open questions

- Dell's example compares two things at once, the way of adding and the leaving out of 5%. The twin should show how much each one does, and Dell's page does not.
- Whether more than a week can be watched now. The FAQ read says no, so a month's end has to be met on purpose.
- What the program sends to Dell. The page should say it in one line, from Dell's own text.
