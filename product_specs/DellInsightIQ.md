# InsightIQ: remembers for years how high the peak was, and forgets after a day how long it lasted

- **Twin:** [`DellInsightIQ/`](../DellInsightIQ/README.md) · **Family:** storage · **Status:** built 2026-12-30. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellCloudIQ` turns a reading into a warning. The spec for `DellLiveOptics` is about adding up busy minutes of many servers. `DellPowerScaleMetadataIQ` lists files. This one is about memory: what is left of a minute when a year has gone by.

## The idea

A storage cluster is measured all the time, on every node and every drive. Nobody can keep all of that for years. So InsightIQ keeps the fine readings for a day, and then it presses every ten minutes into one entry. A plain average would be the end of any peak: a drive that choked for a minute and a half looks fine in a mean over ten. So the program also keeps the highest and the lowest reading. Next month you can still see that something bad happened between ten past nine and twenty past. What you can't see is whether it was one bad moment or nine bad minutes. And that is just the question somebody asks when the complaint arrives, which is usually later than a day.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| Readings older than 24 hours are pressed together, and each entry then stands for 10 minutes. The lowest and the highest value are kept | read from Dell, summarised ([guide to the figures](https://www.dell.com/en-us/infohub/articles/powerscale-beginner-s-guide-to-powerscale-kpi-performance-metrics), page of October 2026, written for version 4.1) |
| "Averages can hide the most important information" | read from the same guide |
| Its example: on average fewer than 1 request was waiting per drive, and on one drive it was 42.9 | read from the same guide |
| It advises looking at 24 or 48 hours for close work, and at a week for the overview | read from the same guide |
| The newest version is 6.4 | read from Dell, summarised ([list of documents](https://www.dell.com/support/kbdoc/en-au/000220129/powerscale-insightiq-info-hub), September 2026) |
| When the store is full, the oldest history goes by itself | read in a user's post from 2021 ([Dell community](https://www.dell.com/community/en/conversations/isilon/insightiq-datastore-retention/647f965ef4ccf8a8de924956)). To check with Dell before building |
| A reading every 30 seconds, and a peak of 90 seconds | illustrative |

**Added up:** ten minutes are 600 seconds, or 20 readings. Three of them show 42 waiting requests and 17 show 0.5. The mean is (126 + 8.5) / 20 = 6.7. After a day three figures are left: 0.5, 42 and 6.7. From them one can guess at 90 seconds, but only on the assumption that there was nothing in between.

## The picture

The product is a program, and its pictures are curves. No picture address was seen on the pages that were read. Draw the same ten minutes twice, once as 20 dots and once as one bar with a line in it, and say that it is drawn. Do not copy anything.

## The map

A long shelf that runs from right to left, from today into the past. **At the right stand twenty thin cards side by side, one for each reading. At a line on the floor marked one day stands a press. Behind it there is one thick card, with three figures on it and nothing else.** Far to the left the shelf ends at a bin. In front of the shelf stands somebody with a letter of complaint, dated last week. A lamp shines on the card of that hour. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `remember`. **Ledger:** the 600 seconds of one entry: surely busy, surely quiet, nobody can say. The total is 600 on every step.

| Step | What happens | Busy / quiet / nobody can say |
|---|---|---|
| 1 | The same afternoon. All 20 readings are there | 90 / 510 / 0 |
| 2 | Two days later. Highest, lowest and mean are left, so one reading was surely high and one surely low | 30 / 30 / 540 |
| 3 | A report for the month draws only the mean, 6.7 | 0 / 0 / 600 |
| 4 | Another time somebody saved the fine readings on the same day | 90 / 510 / 0 |
| 5 | The store is full, and the entry has fallen off the end | 0 / 0 / 600 |

Step 2 makes the claim, and it cuts both ways. The peak isn't lost, which it would be with a mean alone. Its length is. Step 4 shows the only cure, and it has to be thought of in time.

## Components, builds and tour

- **Categories:** readings, nodes and drives, press, entry with three figures, store, reports, saving by hand, oldest entry.
- **Builds:** A film studio that complains the same day. A hospital where complaints come in once a month in a meeting.
- **Signature step:** `how-high-but-not-how-long`
- **Question:** A user says that the storage was slow for a while last Tuesday. What can you still read off? A: how long. B: how bad at worst. C: both. Answer: B.

## Tests that only this twin has

- The three figures add to 600 on every step.
- The highest reading of an entry never changes when it is pressed.
- Pressing never makes "nobody can say" smaller.
- Nothing that has been pressed becomes fine again.

## Open questions

- Is it the same in version 6.4? The guide was written for 4.1, and the newer manuals opened without their text.
- How often does it take a reading? The 30 seconds are invented.
- Are entries pressed a second time after some months? Many such programs do that. Nothing was read about it.
