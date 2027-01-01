# DellDataDomainVirtualEdition

A twin of PowerProtect Data Domain Virtual Edition. Its one idea: **A backup store in the cloud that keeps data on cheap storage and its list on fast disks: the better the data squeezes, the sooner the list is full, with half of the cheap storage still empty.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDataDomainVirtualEdition.md`](../product_specs/DellDataDomainVirtualEdition.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDataDomainVirtualEdition        # backend :8258, frontend :5431
```

Trace endpoint: `GET /api/index` (8 steps, the last 5 of them the act, `index`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-list-is-full-first` (`#tour/the-list-is-full-first`); the beat before it, `better-than-planned`, carries the question.

## The act

Quick disk for the list, in TB. The rows add to the last column on every step.

| Step | Label | Used by the list | Free | Not bought yet | Room in the cabinet |
|---|---|---|---|---|---|
| 3 | 200 TB saved | 2 | 8 | 5 | 15 |
| 4 | 800 TB, and an alarm | 8 | 2 | 5 | 15 |
| 5 | The cabinet is full, the warehouse half empty | 10 | 0 | 5 | 15 |
| 6 | Five more disks, and it goes on | 10 | 5 | 0 | 15 |
| 7 | Old copies go, and their cards with them | 8 | 7 | 0 | 15 |

Under the map the reader sets "How well the data squeezes" (6 choices) and "Quick disk for the list" (5 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- In a cloud the pieces of data lie in object storage. The list of what belongs where, which Dell calls metadata, lies on block disks. [Dell KB 000055464, a cloud DDVE may run out of local metadata storage](https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en), read 2026-12-28.
- The disks for the list are planned at 10% of the licensed size, for a squeeze of 10 to 1. For more than that Dell gives no rule. [Dell KB 000055464, a cloud DDVE may run out of local metadata storage](https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en), read 2026-12-30.
- "Metadata usage is directly proportional to the deduplication factor." Many or old snapshots make it grow as well. [Dell KB 000055464, a cloud DDVE may run out of local metadata storage](https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en), read 2026-12-30.
- With the disks for the list 100% full the store "cannot ingest backups". It may also turn read-only. More disks can be added while it runs. [Dell KB 000055464, a cloud DDVE may run out of local metadata storage](https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en), read 2026-12-30.
- An alert comes when the list passes 80% of its disks. Dell says to add a disk immediately, to "always use 1 TB disks", and to clean once a week. [Dell KB 000019845, DD Virtual Edition metadata guidelines](https://www.dell.com/support/kbdoc/en-uk/000019845/data-domain-powerprotect-dd-virtual-edition-ddve-metadata-guidelines), read 2026-12-30.
- Up to 256 TB in the large public clouds, in steps of 1 TB. It is sold as a subscription. [Dell PowerProtect Data Domain Virtual Edition data sheet](https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-virtual-edition-datasheet.pdf), read 2026-12-30.

**Read elsewhere**

- Amazon reckons with $0.08 per GB and month for its ordinary quick block disk, gp3, in an example. [Amazon, EBS pricing](https://aws.amazon.com/ebs/pricing), read 2026-12-31.
- Amazon's object storage costs $0.023 per GB and month for the first 50 TB, in an example of Amazon's own. [Amazon, Live Streaming on AWS, cost example](https://docs.aws.amazon.com/solutions/latest/live-streaming-on-aws-with-amazon-s3/cost-example-1.html), read 2026-12-31.

**Worked out from those**

- 10% of the licensed size at 10 to 1 is 1 TB of list for every 100 TB of backups saved. So 10 TB of disks last for 1,000 TB saved, and at 20 to 1 those fill 50 of the 100 TB. Dell's pages do not give this 1%, and a real list also grows with the number of files and snapshots.
- 0.08 / 0.023 is about 3.5, so the quick disk costs several times as much per TB. Other clouds were not looked up.

**Chosen for this example**

- The licence of 100 TB, the squeeze of 20 to 1, the dates, and the two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec adds one disk of 5 TB. Dell's guideline says to always use 1 TB disks, so the twin adds five of 1 TB, and the cabinet is drawn as 15 disks of 1 TB.
- The spec left open how the list really grows. Dell's article now read says it is directly proportional to the squeeze, which supports the straight 1%, and the page still calls the 1% worked out.
- No cloud prices are shown. The page says only that quick disks are several times dearer, which two of Amazon's own examples bear out.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the disks add to 15 on every step
- the list follows what was saved and the shelves what is left
- at the planned squeeze both are full on the same day
- no backup is taken without room for its cards
- the cells are whole disks and agree with the ledger
- the panel turns where the squeeze meets the disks

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
