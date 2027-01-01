# DellHBA465i

A twin of PowerEdge HBA465i. Its one idea: **A card that hands sixteen disks to the server just as they are: right for software that keeps its own copies, and without such software each disk stands alone and nobody says so.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellHBA465i.md`](../product_specs/DellHBA465i.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellHBA465i        # backend :8371, frontend :5544
```

Trace endpoint: `GET /api/through` (7 steps, the last 5 of them the act, `through`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-same-nothing-is-now-right` (`#tour/the-same-nothing-is-now-right`); the beat before it, `nobody-does`, carries the question.

## The act

The 64 TB of one server, in TB. The rows add to the last column on every step.

| Step | Label | Files that survive the next dead disk | Files that don't | Copies and protection | Lost | Sixteen disks of 4 TB |
|---|---|---|---|---|---|---|
| 2 | A controller that takes care | 56 | 0 | 4 | 4 | 64 |
| 3 | A counter without a clerk | 0 | 64 | 0 | 0 | 64 |
| 4 | The same disk dies | 0 | 60 | 0 | 4 | 64 |
| 5 | The same nothing, and now it is right | 32 | 0 | 28 | 4 | 64 |
| 6 | The card itself dies | 32 | 0 | 32 | 0 | 64 |

Under the map the reader sets "The card" (2 choices) and "Above it" (2 choices) and "Dead disks in this server" (4 choices). The page looks up one of 16 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The HBA465i has no RAID and no cache. It takes up to 16 drives, SAS at up to 22.5 Gb/s or SATA at 6, and more with an expander. [Dell article SLN292279, list of PowerEdge RAID controller types](https://www.dell.com/support/article/SLN292279), read 2026-12-30.
- In the same list the PERC H965i has 8 GB of cache, RAID 0, 1, 5, 6, 10, 50 and 60, and the same speeds for these drives. It also takes NVMe drives, and the HBA465i doesn't. [Dell article SLN292279, list of PowerEdge RAID controller types](https://www.dell.com/support/article/SLN292279), read 2026-12-30.
- A customer's words from 2022: behind a RAID controller in a PowerEdge R6525, disks set to non-RAID still showed up as RAID, and Windows Storage Spaces Direct refused them. The thread has no solution. [Dell Community, Storage Spaces Direct on R6525, 2022](https://dell.com/community/en/conversations/poweredge-hddscsiraid/storage-spaces-direct-on-r6525/647f9ff4f4ccf8a8de4e39fc), read 2026-12-30.
- From the guide of the older HBA355: its drives "are individual disks that cannot be combined into a RAID volume". A new card of the same type takes over the firmware and settings of the broken one, and the guide names no step for bringing disks back in. [Dell HBA355 and HBA350 User's Guide](https://dl.dell.com/topicspdf/hba355_ug_en-us.pdf), read 2026-12-30.
- For the newer R770 Dell's guide names only the outside model, the HBA465e, and RAID controllers inside. [PowerEdge R770 Technical Guide](https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-r770-technical-guide.pdf), read 2026-12-30.
- On Dell's order page for the R760 the outside model, the HBA465e, costs $794.83. No price from Dell was seen for the HBA465i. [PowerEdge R760, US order page](https://www.dell.com/en-us/shop/ipovw/poweredge-r760), read 2026-12-30.
- A RAID controller finds out how the disks belong together "from the configuration data on the physical disks". Disks that come from another controller count as foreign until somebody has them taken over. The guide is for the older PERC H830. [Dell PERC 9, H830 User's Guide](https://dl.dell.com/manuals/all-products/esuprt_ser_stor_net/esuprtl_adapters/poweredge-rc-h830_User%27s%20Guide_en-us.pdf), read 2026-12-31.

**Read elsewhere**

- VMware "strongly recommends" for the older form of vSAN that a controller passes the disks through, so that vSAN has "direct control over individual physical disks". Read in a copy from 2026-10-26. [Broadcom article 424920, storage controllers for vSAN](https://knowledge.broadcom.com/external/article/424920), read 2026-12-30.
- Red Hat on RAID under its Ceph software: RAID "duplicates this functionality on the block level and reduces available capacity". [Red Hat Ceph Storage 7, Hardware Guide, general principles](https://docs.redhat.com/en/documentation/red_hat_ceph_storage/7/html/hardware_guide/general-principles-for-selecting-hardware), read 2026-12-30.
- A dealer in used parts lists the HBA465i for the R660, R760, R6615, R6625 and R7625. [Enterasource, Dell PERC HBA465i 24G front controller](https://enterasource.com/dell-perc-hba465i-24g-front-hba-controller), read 2026-12-30.
- "A standard vSAN cluster must contain a minimum of three hosts that contribute capacity to the cluster." The story takes three servers for the same reason. [VMware, Planning and Deploying vSAN 8.0, cluster requirements](https://docs.vmware.com/en/VMware-vSphere/8.0/vsan-planning/GUID-24F074B0-E04C-440E-A1DD-8047E8615485.html), read 2026-12-31.

**Worked out from those**

- 16 disks of 4 TB are 64 TB. RAID 6 spends two of them, 8 TB, and 56 are left. Software that keeps everything twice on two servers leaves each server 32 TB of its own files and 32 TB of copies for the others.

**Chosen for this example**

- Disks of 4 TB, full to the brim, three servers with the same disks, and one disk that dies in each picture. Software of this kind usually wants some free room, which is left out here.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The same disk dies in all three pictures, so that the three can be compared. The spec has a dead disk only in the second.
- The question on the tour is asked about the servers with software above the card, because its answer has to be the signature step. It is the spec's question with the same right answer: the card does nothing.
- That nothing is written on the disks was from memory in the spec. The guide of the older HBA355 supports the change of cards. No guide for the HBA465i itself was found, and the twin says so.
- The spec's price of $2,399 for the HBA465e was a shop price for the single card. The twin gives the price seen today on the order page of a server, $794.83.
- The HBA465i was not seen on an order page of Dell's today. No page says that it has been withdrawn, and Dell's list still has it. The options say so.
- Whether a PERC of today can pass disks through so that all such software accepts them is still open.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the servers 64 tb are the total on every step
- the three pictures
- the card reads the same whatever lies above it
- behind the hba the server sees the disks that are there
- without software every dead disk costs its own files and no more
- a new card changes nothing and raid below the software costs room

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
