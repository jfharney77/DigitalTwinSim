# zDP for PowerMax: takes a picture of a mainframe's disks every few minutes, and the closer together the pictures, the sooner the oldest is forgotten

- **Twin:** [`DellMainframeZDP/`](../DellMainframeZDP/README.md) · **Family:** resilience · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** the spec [`DellRecoverPointForVMs`](DellRecoverPointForVMs.md) keeps every write in a journal of fixed size, so a busy day shortens the past. Here the number of pictures is fixed, and a busy day changes nothing about it. What shortens the past is the wish to have it finer.

## The idea

A bank's mainframe posts payments all night. At 9:40 a faulty program begins to write wrong amounts. The disks are fine, the second site is fine, and both now hold the same wrong amounts. What helps is a picture from 9:30. zDP takes such pictures all day, every ten minutes, of all the disks that belong together and in the same instant. They need no disks of their own, only room for what has changed since. So one can go back to just before the fault, and little is lost. There is a limit of 1,024 pictures. Every ten minutes that is a week. If the bank wants to be more careful and takes one every five minutes, the week becomes three and a half days. A fault that crept in on Friday and is found on Wednesday is then in every picture there is.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Pictures are taken in a fixed cycle. At first 10 minutes was the shortest, and since version 8.3 it is 5 | read from Dell, summarised ([zDP essentials](https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials)) |
| At most 1,024 for each group of disks since 2019, before that 256. When the number is reached, the oldest is dropped | read in the same paper |
| Each picture is of all disks of the group at one instant, and can't be changed. To use it, one links it to other disks | read in the same paper |
| Pictures can be locked. Nobody can end those before their time. Some orders need two people | read in the same paper |
| Dell's own example: one every 12 minutes, 240 in all, which is 48 hours, and the first of every hour is locked | read from Dell, summarised ([best practices](https://www.delltechnologies.com/asset/fr-fr/products/storage/industry-market/h18472-dell-emc-powermax-vmax-zdp-best-practices.pdf)) |
| The room that the pictures take depends on how much changes. When the array is 90% full, no new ones are made, and those without a lock are given up first | read in the same paper |
| The fault at 9:40, and one locked picture an hour for two days | illustrative |

**Added up:** Dell's formula is minutes times number, divided by 60. 1,024 pictures at 10 minutes reach back 170.7 hours, which is 7 days and nearly 3 hours. At 5 minutes it is 85.3 hours, 3 days and 13 hours. One locked picture an hour for two days makes 48 locked ones and leaves 976. After two days at 10 minutes there are 288 pictures: 48 locked and 240 not.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerMax` twin for the array, if it is suitable, and a drawing of the strip of pictures. Do not copy anything.

## The map

At the bottom stands a row of disks that belong together, with one frame around all of them. **Above it runs a long strip with 1,024 fields, and in each field is a small picture with a time.** At the right end a new one is pushed in, and at the left end the oldest falls out. **A dial sets how many minutes lie between two pictures. When it is turned, the strip stays as long as it is, but the dates below it move closer together.** Some fields carry a small lock. One date below the strip is marked red, the day on which the fault began, and a second one marks the day on which it was found. **As long as the red mark lies under the strip, there is a way back.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `strip`. **Ledger:** 1,024 fields for pictures: ordinary, locked, empty. The total is 1,024 on every step.

| Step | What happens | Ordinary / locked / empty | Reaches back |
|---|---|---|---|
| 1 | The cycle is set to 10 minutes | 0 / 0 / 1,024 | 0 |
| 2 | Two days later | 240 / 48 / 736 | 2 days |
| 3 | The strip is full, and every new picture pushes an old one out | 976 / 48 / 0 | 7 days 2 hours |
| 4 | At 9:40 a program writes wrong amounts. The picture of 9:30 is linked, and ten minutes of work are done again | 976 / 48 / 0 | 7 days 2 hours |
| 5 | The bank wants to lose less and sets 5 minutes. Some days later the strip is full of these | 976 / 48 / 0 | 3 days 13 hours |

Step 4 makes the claim. Step 5 is the cost, and the ledger does not show it: the strip is as full as before. Only the last column has changed. Whoever halves the loss also halves the time for noticing.

## Components, builds and tour

- **Categories:** group of disks, cycle, number, locks, second person, room for changes, target disks, warning.
- **Builds:** Dell's own example with 240 pictures in 48 hours. The full strip at 10 minutes. The full strip at 5 minutes for a system that is watched very closely.
- **Signature step:** `half-the-gap-half-the-past`
- **Question:** The strip is full, and the bank changes the cycle from 10 to 5 minutes. What happens to the time that it reaches back? A: it doubles. B: it stays the same. C: it is halved. Answer: C.

## Tests that only this twin has

- Ordinary, locked and empty add to 1,024 on every step.
- The time it reaches back is always the number of pictures times the minutes between them.
- A locked picture is never pushed out before its time.
- A picture always shows all disks of the group at the same instant.

## Open questions

- What happens when locked pictures and the largest number get in each other's way? If too many are locked, there may be no field free for the next one. The papers advise an even number of days but were not seen to say what happens otherwise.
- After the change in step 5 the strip is mixed for some days, with old wide gaps and new narrow ones. A sixth step could show it.
- How does anyone notice the wrong amounts? That decides whether 3 or 7 days are enough, and it lies outside this product.
