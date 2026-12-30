# Data Domain Cloud Tier: sends sixty terabytes of old backups to the cloud and gets fifteen back at home

- **Twin:** [`DellDataDomainCloudTier/`](../DellDataDomainCloudTier/README.md) · **Family:** resilience · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` shows how backups are stored without repeating anything. The spec [`DellPowerScaleCloudPools`](DellPowerScaleCloudPools.md) also sends old files away, but there every file has its content to itself, and what leaves makes room. Here the backups share their pieces.

## The idea

A Data Domain stores every piece of data once, however many backups contain it. That is why a year of backups fits on it. When it is full nevertheless, one can send the old backups to cheaper storage in the cloud. That seems simple: old ones out, room made. But an old backup consists for the most part of pieces that are in last night's backup as well. Those pieces cannot leave. The cloud, on the other hand, knows nothing of what lies at home and has to get everything that the old backups need. So the same pieces are now stored twice, and paid for twice. The better the box is at saving space, the less room it makes when something leaves it.

## What is known

"Summarised" means the page was read on 2026-12-29 through a tool that summarises it, in some cases from a stored copy.

| Fact | How it is known |
|---|---|
| A rule picks files older than a set age, for example 14 days. They are copied up, read back to check, and only then count as moved | read from Dell, summarised ([questions and answers](https://www.dell.com/support/kbdoc/en-ht/506168/data-domain-restorer-ddr-and-long-term-retention-ltr-to-the-cloud-frequently-asked-questions-faq-faqs)) |
| Each cloud unit stores everything once, but only within itself. A system has at most two | read in the same article |
| That the cloud therefore needs every piece of an old backup, also those still at home | inferred from this |
| Room appears only when the weekly clean-up has run after the move | read from Dell, summarised ([article on a full system](https://www.dell.com/support/kbdoc/en-us/000054303/data-domain-how-to-resolve-issues-with-high-space-utilisation-or-a-lack-of-available-capacity-on-data-domain-restorers-ddrs)), in a copy from 2026-10-11 |
| By default the clean-up runs on Tuesday at 06:00 | read from Dell, summarised ([article on cleaning](https://www.dell.com/support/kbdoc/en-in/000019165/data-domain-an-introduction-to-long-term-retention-cloud-tier-cleaning-garbage-collection-on-data-domain-restorers-ddrs)) |
| Pieces that other files still use are not freed, and so the gain can be much smaller than the figure shown before | read from Dell, summarised ([article on the estimate](https://www.dell.com/support/kbdoc/en-so/000005806/86158-cleanable-size-is-an-estimate)) |
| In the cloud a block is deleted only when everything in it is dead. One living piece keeps the whole block | read in the article on cleaning |
| Reading an old backup means fetching it home first. Since version 7.7 some can be read directly, with Amazon and Dell's ECS | read in the questions and answers |
| A practitioner's test: the system can say beforehand how much would become free, and he warns that this is not the size that the cloud needs | read in a blog, summarised ([nsrd.info](https://nsrd.info/blog/2019/01/18/basics-estimating-cloud-tier-movement/)), from 2019 |
| 100 TB, 60 TB, 45 TB and the rest | illustrative |

**Added up:** The box holds 100 TB. The old backups need 60 TB of it, and 45 of those are also needed by the young ones. So 15 become free, 85 stay, and the cloud holds 60. Together that is 145 TB for what was 100. One terabyte of room at home costs four in the cloud.

## The picture

No address of a picture was seen. Use Dell's picture of the `DellPowerProtect` twin for the box, if it is suitable, and a drawing of the pieces and the cloud. Do not copy anything.

## The map

Below stands a chest with 100 small tiles, one for each terabyte. On the left above it hangs a row of new backups, on the right a row of old ones, and from every backup threads run to its tiles. **Most tiles of the old backups have threads from both sides.** Above hangs a cloud with a chest of its own. **When the old backups move up, sixty tiles appear there, but below only fifteen lose their last thread and turn pale.** A broom stands beside the chest with a note that says Tuesday, because the pale tiles lie there until it comes. **At the edge are two bills, one for the chest and one for the cloud.** The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `move`. **Ledger:** 100 TB of room at home: in use, dead but not yet swept, free. The total is 100 on every step.

| Step | What happens | In use / dead / free | Paid for in the cloud |
|---|---|---|---|
| 1 | The box is full. Old backups need 60 TB of it | 100 / 0 / 0 | 0 TB |
| 2 | The old backups move up and are checked there | 85 / 15 / 0 | 60 TB |
| 3 | On Tuesday the clean-up runs | 85 / 0 / 15 | 60 TB |
| 4 | An old backup is needed. What is missing at home, 1 TB, comes back down | 86 / 0 / 14 | 60 TB |
| 5 | A third of the old backups expire. Most of their blocks still hold a living piece | 86 / 0 / 14 | 57 TB |

Step 3 makes the claim: sixty went up, and fifteen became free. Step 5 is the cost that comes later. In the cloud, too, the old backups share their pieces, and there a block goes only when nothing in it is alive any more. So the bill falls more slowly than the number of backups.

## Components, builds and tour

- **Categories:** pieces, backups, age rule, move, check, clean-up, cloud unit, blocks, licence, fetching home.
- **Builds:** Many copies of the same servers, where hardly anything becomes free. Old projects that nobody backs up any more, where nearly everything does. Two cloud units with two providers, which share nothing with each other either.
- **Signature step:** `sixty-up-fifteen-free`
- **Question:** Old backups that need 60 TB are sent to the cloud. Why do only 15 TB become free at home? A: the copying failed. B: newer backups still need the other 45. C: the cloud compresses better. Answer: B.

## Tests that only this twin has

- In use, dead and free add to 100 on every step.
- A piece is freed at home only when no backup at home needs it any more.
- Moving alone never makes anything free. Only the clean-up does.
- With no shared pieces, as much becomes free as goes up. The twin must be able to show this case too.
- What is paid for in the cloud never falls below what the living backups there need.

## Open questions

- How large is the shared part in real life? 45 of 60 is invented. The box itself can estimate it, and a real figure would be better than any assumption.
- Does the copy going up skip pieces that the cloud already has from an earlier month? Dell's wording says that unique pieces are copied, so the 60 TB would come up once and later months would add little. The twin shows only the first month.
- What does the provider charge for fetching? Step 4 leaves it out.
