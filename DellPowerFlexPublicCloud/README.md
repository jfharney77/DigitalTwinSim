# DellPowerFlexPublicCloud

A twin of PowerFlex for Public Cloud. Its one idea: **Block storage on rented servers in three zones of a cloud region: a whole zone can go dark without a restore, because a third of what is rented is kept empty for the new copies.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerFlexPublicCloud.md`](../product_specs/DellPowerFlexPublicCloud.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerFlexPublicCloud        # backend :8234, frontend :5407
```

Trace endpoint: `GET /api/zone` (7 steps, the last 5 of them the act, `zone`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-room-kept-for-the-bad-day` (`#tour/the-room-kept-for-the-bad-day`); the beat before it, `zone-a-dark`, carries the question.

## The act

What the rented space holds, in TB. The rows add to the last column on every step.

| Step | Label | Copies of the data | Kept empty for a rebuild | Free | Out of reach | Rented |
|---|---|---|---|---|---|---|
| 2 | A third is set aside | 0 | 60 | 120 | 0 | 180 |
| 3 | Everything is written twice | 120 | 60 | 0 | 0 | 180 |
| 4 | Zone A goes dark | 80 | 40 | 0 | 60 | 180 |
| 5 | The second copies are back | 120 | 0 | 0 | 60 | 180 |
| 6 | Zone A comes back, empty | 120 | 60 | 0 | 0 | 180 |

Under the map the reader sets "Data to store" (6 choices) and "Servers in each zone" (3 choices) and "What goes dark" (3 choices). The page looks up one of 54 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Sold for AWS and Microsoft Azure, "with single and multi-AZ configurations". An AZ is an availability zone. [Dell PowerFlex for Public Cloud, product page](https://www.dell.com/en-us/shop/data-storage/block-storage/sl/dell-powerflex-for-public-cloud), read 2026-12-30.
- "Two mirrored copies of each block of data". Over several zones it needs "a minimum of six" storage servers, added three at a time, and each zone is one fault set, so that a lost zone takes no block's last copy. "If one AZ is down, the cluster is still fully operational." [Dell design paper, APEX Block Storage for AWS](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws), read 2026-12-30.
- There has to be "enough space" kept free "for rebuilding the largest node or fault set in case of failure". An i3en.12xlarge server has four 7.5 TB drives, and what is on them doesn't outlive a shutdown. [Dell design paper, APEX Block Storage for AWS](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws), read 2026-12-30.
- Dell's test of a lost zone: six storage servers in three zones, two of them shut down. The other four rebuilt at 5,439 MB/s on average. The paper is from September 2026 and still describes copies. A small read took about 0.2 thousandths of a second in one zone and 0.6 over three. Servers with the cloud's own disks rebuilt at less than 2,000 MB/s. [Dell, Performance results for PowerFlex Cloud for AWS](https://www.dell.com/en-us/infohub/articles/performance-results-for-dell-powerflex-cloud-for-aws), read 2026-12-30.
- Dell switched off the storage servers of one zone under a running database. Its speed showed "a temporary dip" and came back. [Dell, SQL Server 2022 with Multi-AZ Resiliency](https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws-microsoft-sql-server-2022-on-linux-with-multi-az-resiliency), read 2026-12-30.
- The share to keep empty is what may be lost divided by the whole, in whole percent: one third becomes 34%. The twin uses a plain third. [Dell, PowerFlex: How to Calculate Spare Capacity](https://www.dell.com/support/kbdoc/en-us/000219120), read 2026-12-30.
- PowerFlex 5.0 protects data with parity, 2+2 or 8+2, and not with two copies. Its sheet says that it can be deployed in the cloud and gives no zones. [Dell PowerFlex 5.0 specification sheet](https://www.delltechnologies.com/asset/en-uk/products/storage/technical-support/powerflex-5-0-specification-sheet.pdf), read 2026-12-30.

**Read elsewhere**

- AWS charges for traffic between zones, $0.01 a gigabyte in each direction when this was read. The twin does not add it up. [AWS, overview of data transfer costs for common architectures](https://aws.amazon.com/blogs/architecture/overview-of-data-transfer-costs-for-common-architectures), read 2026-12-31.

**Worked out from those**

- Six servers of 30 TB are 180 TB, 60 to a zone. One zone's worth stays empty, and the other 120 hold two copies of 60 TB. A lost zone takes 40 TB of copies with it. At 5,439 MB/s they are written again in about 2 hours and 3 minutes.

**Chosen for this example**

- Data that fills the servers to the last terabyte the empty third allows, blocks of one terabyte, and which zone fails. The two buyers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec worried that the cloud version may have moved from copies to parity. Dell's performance paper of September 2026 still describes copies, so the twin does too. Dell also lists cloud guides for PowerFlex 5, which on premises uses parity. Those guides could not be opened here, so ask Dell which release an offer is for.
- Dell's table advises at least 90 TB for this server type, which is three servers, and its text asks for six across zones. Dell's own test of September 2026 used six, and so does the twin.
- Whether a zone that returns is filled again without anyone asking is not said outright. Dell writes that the software keeps the load balanced by itself, and the last step leans on that.
- The spec's question about how much data fits is answered on the map before the question comes, so another one is asked: what happens if the empty third was filled.
- Dell's drawings of the design are not compared, because nobody has looked at them yet.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- what is rented is the total on every step
- no block has both copies in one zone
- whichever zone is lost every block can be read and gets its second copy back
- copies are spread evenly and no server is overfull
- the two hours are terabytes over the measured rate
- 60 tb is the most that survives a zone with six servers
- the test system saves what the page says

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
