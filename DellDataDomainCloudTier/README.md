# DellDataDomainCloudTier

A twin of Data Domain Cloud Tier. Its one idea: **Old backups moved from a deduplicating store to the cloud: 60 TB go up and 15 TB come free at home, because the rest of their pieces are shared with last night's backup and have to stay.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainCloudTier.md`](../product_specs/DellDataDomainCloudTier.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainCloudTier        # backend :8202, frontend :5375
```

Trace endpoint: `GET /api/move` (8 steps, the last 5 of them the act, `move`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `sixty-up-fifteen-free` (`#tour/sixty-up-fifteen-free`); the beat before it, `send-them-up`, carries the question.

## The act

The room in the box at home, in TB. The rows add to the last column on every step.

| Step | Label | In use | Dead, waiting for the clean-up | Free | The size of the box |
|---|---|---|---|---|---|
| 3 | The box is full | 100 | 0 | 0 | 100 |
| 4 | The old backups go up | 85 | 15 | 0 | 100 |
| 5 | The clean-up runs | 85 | 0 | 15 | 100 |
| 6 | An old backup is wanted back | 86 | 0 | 14 | 100 |
| 7 | A third of the old backups expire | 86 | 0 | 14 | 100 |

Under the map the reader sets "The old backups need" (4 choices) and "Of that, newer backups also need" (5 choices) and "The weekly clean-up" (2 choices). The page looks up one of 40 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- A rule picks backups older than a set age. They are copied up, checked, and only then count as moved. [Dell support article 506168, Cloud Tier questions and answers](https://www.dell.com/support/kbdoc/en-ht/506168/data-domain-restorer-ddr-and-long-term-retention-ltr-to-the-cloud-frequently-asked-questions-faq-faqs), read 2026-12-29.
- "Each cloud unit is a stand alone volume meaning that it is a self-contained deduplication unit." A system has at most two. [Dell support article 506168, Cloud Tier questions and answers](https://www.dell.com/support/kbdoc/en-ht/506168/data-domain-restorer-ddr-and-long-term-retention-ltr-to-the-cloud-frequently-asked-questions-faq-faqs), read 2026-12-29.
- Room at home comes back only when the clean-up has run: "the only way to reclaim space in the active tier from deleted or migrated files". [Dell support article 000054303, when a Data Domain is nearly full](https://www.dell.com/support/kbdoc/en-us/000054303/data-domain-how-to-resolve-issues-with-high-space-utilisation-or-a-lack-of-available-capacity-on-data-domain-restorers-ddrs), read 2026-12-29.
- The clean-up at home runs once a week, on Tuesday at 06:00, unless changed. The one in the cloud runs after every fourth of those. [Dell support article 000019165, Cloud Tier cleaning](https://www.dell.com/support/kbdoc/en-in/000019165/data-domain-an-introduction-to-long-term-retention-cloud-tier-cleaning-garbage-collection-on-data-domain-restorers-ddrs), read 2026-12-29.
- Pieces that other backups still use stay: "some (or many) may not be removed as other files are using them for deduplication". [Dell support article 000005806, Cleanable size is an estimate](https://www.dell.com/support/kbdoc/en-so/000005806/86158-cleanable-size-is-an-estimate), read 2026-12-29.
- In the cloud a block is deleted only when nothing in it is needed any more. A block with even a little living data is kept whole. [Dell support article 000019165, Cloud Tier cleaning](https://www.dell.com/support/kbdoc/en-in/000019165/data-domain-an-introduction-to-long-term-retention-cloud-tier-cleaning-garbage-collection-on-data-domain-restorers-ddrs), read 2026-12-29.
- An old backup has to be fetched home before it can be read. From version 7.7 on some can be read directly from Amazon's cloud or Dell's ECS. [Dell support article 506168, Cloud Tier questions and answers](https://www.dell.com/support/kbdoc/en-ht/506168/data-domain-restorer-ddr-and-long-term-retention-ltr-to-the-cloud-frequently-asked-questions-faq-faqs), read 2026-12-29.

**Read elsewhere**

- The box can estimate beforehand how much would come free. "The object storage requirements and cloud tier licensing will be different from the amount freed up." [nsrd.info, Estimating Cloud Tier movement, 2019](https://nsrd.info/blog/2019/01/18/basics-estimating-cloud-tier-movement/), read 2026-12-29.
- Amazon charges a fee per gigabyte for reading data back from its cheaper storage classes. The twin leaves that out. [AWS, Amazon S3 storage classes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html), read 2026-12-30.

**Worked out from those**

- Because a cloud unit shares pieces only within itself, it has to hold every piece the old backups need, also those that are still at home. Dell's articles say the first half; the second half follows.
- The old backups need 60 TB. 45 of them are needed by newer backups as well, so 15 come free, 85 stay, and the cloud holds 60. That is 145 TB for what was 100, and four in the cloud for each one that came free.

**Chosen for this example**

- 100, 60 and 45 TB, the 1 TB that is fetched home, the 12 TB that nobody needs after a year, blocks of 3 TB, and the two customers on the use-case page. Real blocks are a few megabytes at most.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The share that old and new backups have in common, 45 of 60, is still invented. No page read gives a measured one, so the panel lets the reader set it from none to nine tenths.
- Dell's articles say that a cloud unit shares pieces only within itself. That it therefore stores again what is still at home is this twin's conclusion, and is marked so.
- The 57 TB of step 5 are worked out from which squares are needed and how they lie in blocks of three. The spec gave only the figure.
- Whether a later month sends pieces again that the cloud already has stays open. The twin shows the first month only and says so.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the five steps
- the sets are the story
- moving alone frees nothing
- with nothing shared all of it comes free
- the cloud never holds less than the living backups need
- forty five are paid for twice
- every grid shows every piece

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
