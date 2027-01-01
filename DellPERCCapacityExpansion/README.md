# DellPERCCapacityExpansion

A twin of PERC online capacity expansion. Its one idea: **A disk added to a full array while people work: every stripe is picked up and laid down again over four disks, and it all takes longer than anybody expects.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPERCCapacityExpansion.md`](../product_specs/DellPERCCapacityExpansion.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPERCCapacityExpansion        # backend :8392, frontend :5565
```

Trace endpoint: `GET /api/carry-everything` (7 steps, the last 5 of them the act, `carry-everything`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `every-stripe-is-carried` (`#tour/every-stripe-is-carried`); the beat before it, `the-order`, carries the question.

## The act

What the disks are used for, in TB. The rows add to the last column on every step.

| Step | Label | Files | Protection | Free room | Out of reach | All the disks |
|---|---|---|---|---|---|---|
| 2 | A fourth disk goes in | 8 | 4 | 0 | 4 | 16 |
| 3 | The order is given | 8 | 4 | 0 | 4 | 16 |
| 4 | Half of it is carried | 8 | 3.33 | 0 | 4.67 | 16 |
| 5 | All of it is carried | 8 | 4 | 0 | 4 | 16 |
| 6 | Windows is told | 8 | 4 | 4 | 0 | 16 |

Under the map the reader sets "Disks in the array" (5 choices) and "Disks added" (3 choices) and "Afterwards it is" (2 choices). The page looks up one of 30 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Disks can be added to an array that is in use, and RAID 5 can be turned into RAID 6 the same way. It "is non-data destructive as an operation", and Dell asks for a tested backup first. [Dell support, How to reconfigure a virtual disk or add more hard drives](https://www.dell.com/support/kbdoc/000116592/how-reconfigure-a-virtual-disk-or-add-additional-hard-drives), read 2026-12-30.
- Until it is finished the card's fast memory isn't used for writing: every write goes straight to the disks. The guide says that this holds for all the arrays on the card. [Dell PERC 11 User's Guide, Reconfigure virtual disks](https://www.dell.com/support/manuals/en-uk/perc-h755/perc11_ug/reconfigure-virtual-disks?guid=guid-be25878d-94bd-4698-a77b-adf68ad0411b&lang=en-us), read 2026-12-30.
- "An automatic drive rebuild or copyback operation will not start until the operation is complete." If a disk dies on the way, its repair has to wait. Nor may the disks be moved to another server in that time. [Dell PERC 11 User's Guide, Reconfigure virtual disks](https://www.dell.com/support/manuals/en-uk/perc-h755/perc11_ug/reconfigure-virtual-disks?guid=guid-be25878d-94bd-4698-a77b-adf68ad0411b&lang=en-us), read 2026-12-30.
- It isn't possible with RAID 50 and RAID 60, or where several arrays share the same disks. When it is done, no restart is needed. [Dell PERC 11 User's Guide, Reconfigure virtual disks](https://www.dell.com/support/manuals/en-uk/perc-h755/perc11_ug/reconfigure-virtual-disks?guid=guid-be25878d-94bd-4698-a77b-adf68ad0411b&lang=en-us), read 2026-12-30.
- The article advises doing it in a maintenance window. It allows the server to start its operating system while the work goes on, only slower. [Dell support, How to reconfigure a virtual disk or add more hard drives](https://www.dell.com/support/kbdoc/000116592/how-reconfigure-a-virtual-disk-or-add-additional-hard-drives), read 2026-12-30.
- One user went from three to four disks of 300 GB: "the reconstruction took approximately 6 hours". The room in Windows "must still be expanded" afterwards. [Dell Community, Add a disk in a RAID 5](https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Add-a-disk-in-a-raid-5/td-p/4705241), read 2026-12-30.
- In the same thread somebody from Dell advises against restarting the server before the work is done. That and the article don't quite agree. [Dell Community, Add a disk in a RAID 5](https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Add-a-disk-in-a-raid-5/td-p/4705241), read 2026-12-30.

**Worked out from those**

- Three disks of 4 TB in RAID 5 hold 8 TB of files and 4 of protection. Four hold 12 and still 4. The user in the forum had 600 GB of files moved in 6 hours, 100 GB an hour. At that pace 8,000 GB take 80 hours.
- Half way, 4 TB of files lie over four disks with 1.33 TB of protection, and 4 TB still lie over three with 2. The remaining 4.67 TB can't be used yet. Until the end only the protection for files is counted; after it, the empty room has its share too.

**Chosen for this example**

- Three disks of 4 TB, full to the last byte, and a fourth. The stripes are drawn twelve to a disk; a real disk has millions. That present disks and cards need as long as the user's in the forum is an assumption, and Dell gives no time.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The signature stop is the half-way step, where the carrying can be seen. So the question before it asks how much has to be moved. The spec's question about Windows is answered on the last two stops.
- The spec left open what happens if a disk dies half way. The PERC 11 guide says that an automatic repair waits until the work is done, so the map has a block for it.
- The spec's figures for the protection change their meaning between steps 3 and 4. The numbers are kept, and the facts say how each is counted.
- Still open: how long it takes with present disks and cards. The 80 hours come from one user's old and small ones.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- sixteen terabytes are the total on every step
- no file is ever missing
- the drawn stripes hold what the ledger says
- every row has one square of protection
- the fast memory is off for as long as stripes are carried
- it never begins where it cannot
- the time is the forum users pace

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
