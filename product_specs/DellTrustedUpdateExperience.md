# Dell Trusted Update Experience: holds a finished repair back until the second Tuesday, so that it comes together with all the others

- **Twin:** [`DellTrustedUpdateExperience/`](../DellTrustedUpdateExperience/README.md) · **Family:** management · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellOpenManageEnterprise` brings servers to a baseline at a time that somebody has chosen. The spec for `DellRepositoryManager` packs updates for servers without a line. This one is about PCs, and about the calendar itself.

## The idea

A PC has a dozen parts whose programs want updating, and each has its own maker. If every repair came on the day it was ready, a laptop would ask for a restart twice a week, and people would press "later" every time. Many do that anyway. So Dell collects. Once a month everything comes at once, tested together on the model it is for, and IT knows the date a year ahead. That is a good bargain on most days. It has one weak spot. A repair that is finished the day after the date lies in a drawer for a month, and the hole it closes stays open for as long. For the worst ones Dell breaks its own calendar.

## What is known

"Summarised" means the page was read on 2026-12-28 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| New versions appear on Dell's support site on the second Tuesday of each month, and in the update programs generally on the second Friday | read from Dell, summarised ([release schedule](https://www.dell.com/support/kbdoc/000197092)) |
| Dell may bring out updates at any time when something is a serious risk | read from the same page |
| The catalogue for companies follows generally on the fourth Tuesday | read from the same page |
| Months for functions and months for security take turns. Updates are checked against each model | read from Dell, summarised ([white paper](https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-trusted-update-experience-white-paper.pdf)) |
| Half of the people asked put updates off, and most of them see no harm in it (Kaspersky, 2021) | quoted by Dell in the same paper |
| It can be used for all Dell PCs that are still supported | read from Dell, summarised ([blog](https://www.dell.com/en-us/blog/a-simplified-way-to-update-pcs/)) |
| The number of hours of testing | not found |
| A repair waits for the date when it is ready earlier | inferred from the calendar. How long one really lies is not published |
| A hole that becomes known on day 10, a repair that is finished on day 14 | illustrative |

**Added up:** from one second Tuesday to the next are 28 or 35 days. In a month with 35, a hole that is known on day 10 stays open for 25 days until the support site has the repair, and 28 until the program brings it on the Friday. Of those, 21 days pass after the repair is finished. 10 + 28 = 38.

## The picture

There is nothing to photograph. The release schedule is a table on Dell's page, and that is the best picture of it. Draw a calendar, and say that it is drawn. Do not copy anything.

## The map

A calendar on the wall with **one day in each month marked in red, and all parcels in a heap on it**. On the left a dozen small workshops, one for each part, that finish their work on different days and **put it into a drawer with a date on it**. Beside the drawer a side door with a seal, for emergencies. On the right a laptop with one single request on its screen: restart now? In the background a hole in a fence, with the number of days it has been open. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `month`. **Ledger:** 38 days, from one date to the Friday after the next: no hole known, hole open, hole closed, still to come. The total is 38 on every step.

| Step | What happens | None known / open / closed / to come |
|---|---|---|
| 1 | Day 10. A hole in the program of the wireless card becomes known | 10 / 0 / 0 / 28 |
| 2 | Day 14. The repair is finished and lies in the drawer | 10 / 4 / 0 / 24 |
| 3 | Day 35, the second Tuesday. It is on the support site, with eleven others | 10 / 25 / 0 / 3 |
| 4 | Day 38, Friday. The update program brings all twelve, and there is one restart | 10 / 28 / 0 / 0 |
| 5 | The same story with a hole that is judged dangerous. The repair goes out through the side door on day 14, with a restart of its own | 10 / 4 / 24 / 0 |

Step 4 makes the claim, twelve repairs for one restart, and it shows the cost in the same line: 28 days. Step 5 is the exception, and somebody at Dell has to decide what is one.

## Components, builds and tour

- **Categories:** parts and their makers, test on the model, calendar, support site, update program, catalogue for companies, side door, restart.
- **Builds:** An authority that tests every change on ten PCs first and needs to know the day. A single person with one laptop, for whom two restarts a week would be fine.
- **Signature step:** `twelve-parcels-one-restart`
- **Question:** A repair is finished one day after the second Tuesday. When does a PC normally get it? A: the next day. B: within a week. C: about a month later. Answer: C.

## Tests that only this twin has

- The four figures add to 38 on every step.
- Outside the side door, a repair is never delivered before a second Tuesday.
- The number of restarts never exceeds the number of dates and emergencies.
- The program is never earlier than the support site.

## Open questions

- Does Dell really keep finished repairs for the date, or are most of them finished shortly before it?
- How often was the side door used in 2026?
- Microsoft hands out drivers too, step by step. What does a PC do that hears from both?
