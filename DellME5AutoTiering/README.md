# DellME5AutoTiering

A twin of PowerVault ME5 automated tiering. Its one idea: **Storage that carries busy data to its fast disks by itself, at 16 MB a second at most: a new project understood by first coffee has fast disks the next morning.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellME5AutoTiering.md`](../product_specs/DellME5AutoTiering.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellME5AutoTiering        # backend :8366, frontend :5539
```

Trace endpoint: `GET /api/carry` (8 steps, the last 6 of them the act, `carry`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `fast-the-next-morning` (`#tour/fast-the-next-morning`); the beat before it, `an-hour-later`, carries the question.

## The act

What is on the fast disks, in GB. The rows add to the last column on every step.

| Step | Label | The new project | Older data | Free | All the fast disks |
|---|---|---|---|---|---|
| 2 | Nine o'clock, and all of it is slow | 0 | 1,900 | 100 | 2,000 |
| 3 | Ten o'clock | 58 | 1,842 | 100 | 2,000 |
| 4 | Five o'clock, and everyone goes home | 461 | 1,439 | 100 | 2,000 |
| 5 | The last piece goes up | 1,000 | 900 | 100 | 2,000 |
| 6 | The next morning, everything is fast | 1,000 | 900 | 100 | 2,000 |
| 7 | The Monday after, another project | 0 | 1,900 | 100 | 2,000 |

Under the map the reader sets "The project" (5 choices) and "When you look" (5 choices) and "Fast disks" (3 choices). The page looks up one of 75 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- "Tiering algorithm runs every 5 seconds." "Only 80 MB of data is migrated every five seconds to avoid degrading system throughput." The data is cut into pieces of 4 MB, which Dell calls pages. [Dell PowerVault ME5 Series: Storage System Best Practices, H19551](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf), read 2026-12-30.
- Pieces are ranked by how much they are used. They go down only if a highly ranked piece needs the room, and the highest tier must be 95% full first. Each piece exists once, up or down. [Dell PowerVault ME5 Series: Storage System Best Practices, H19551](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf), read 2026-12-30.
- Dell advises two kinds of disk rather than three, and fast disks about as large as the data that is typically in use. [Dell PowerVault ME5 Series: Storage System Best Practices, H19551](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf), read 2026-12-30.
- Three tiers: Performance is SSDs, Standard is fast hard disks, Archive is large hard disks. [Dell PowerVault ME5 Administrator's Guide, About automated tiered storage](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/about-automated-tiered-storage?guid=guid-493790f9-838a-415b-9cca-f82c10419566&lang=en-us), read 2026-12-30.
- New data written here and there goes straight to the highest tier, SSDs included. New data written in one long run goes to the fastest hard disks. [Dell PowerVault ME5 Administrator's Guide, Volume tier affinity strategies](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/volume-tier-affinity-strategies?guid=guid-b6c3e4c9-16ac-4624-ad3d-69352b754726&lang=en-us), read 2026-12-30.
- A volume can be set to prefer the fast or the slow disks. That is a preference, and "not the same thing as pinning". [Dell PowerVault ME5 Administrator's Guide, Volume tier affinity](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/volume-tier-affinity?guid=guid-81370bfc-2eb8-4349-8391-3465e4e4f0d8&lang=en-us), read 2026-12-30.
- SSDs used as a read cache hold copies, and with tiering "a single copy of specific blocks of data resides in either spinning disks or SSDs". [Dell PowerVault ME5 Series: Storage System Best Practices, H19551](https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h19551-dell-powervault-me5-series-storage-system-best-practices-wp.pdf), read 2026-12-30.
- The boxes sold now have 12, 24 or 84 bays, and "Auto-tiering Up to 3 primary (media-based) tiers". [Dell PowerVault ME52xx spec sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powervault-me52xx-spec-sheet.pdf), read 2026-12-30.
- Dell's shop calls them the ME5200 series: ME5212, ME5224 and ME5284. [Dell UK shop page, PowerVault storage](https://www.dell.com/en-uk/shop/storage/sf/powervault), read 2026-12-30.

**Worked out from those**

- The 80 MB every five seconds are from Dell's paper of March 2023 on the first ME5 boxes, the ME5012, ME5024 and ME5084. That the ME5200 series keeps the same limit is assumed. Its spec sheet doesn't say.
- 80 MB in 5 seconds is 16 MB a second, 57.6 GB an hour and 1,382 GB a day. 1,000 GB take 17.4 hours. Begun at nine in the morning, they are up at 02:22.
- That is the best case. It takes the array to know at once what the project is and to go on carrying all night with the ranks it gave during the day. What goes down is not counted in the 80 MB. Dell doesn't say, and if it is counted, everything takes twice as long.
- The busiest pieces have the highest rank, so they should go first. The project may then feel faster well before all of it is up. The twin counts gigabytes and not how it feels.

**Chosen for this example**

- 2,000 GB of SSDs full of last month's work, 8,000 GB of hard disks, a project of 1,000 GB, and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- Dell's shop now sells the ME5200 series, where the spec has the first ME5 boxes. Automated tiering is on its spec sheet, so the twin was built, and the options name the new boxes. The limit of 80 MB is only known from the paper on the first ones.
- The spec's steps end with the next morning. A sixth step shows the following Monday, when the next project starts at the bottom again, so that the price comes after the gain.
- The spec asked whether new writes go to the fast disks at once. Dell's guide says that scattered writes do and long runs don't, so the story is about old files that are read.
- Whether what goes down counts in the 80 MB is still not known. Nor is whether pieces keep their rank through a night in which nobody reads them. Both are said beside the numbers.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the fast disks are the total on every step
- no five seconds carry more than 80 mb
- the day as it goes
- a thousand gigabytes arrive at 02 22
- nothing goes down below the mark
- what does not fit never becomes fast
- the next project starts at nothing
- the shelves hold what the story says

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
