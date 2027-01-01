# DellPrecision7960Tower

A twin of Precision 7960 Tower. Its one idea: **A workstation whose project lives on drives that slide out of its front: at night they go in a safe, and what may stay on the desk is the copies that programs left on the system drive.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPrecision7960Tower.md`](../product_specs/DellPrecision7960Tower.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPrecision7960Tower        # backend :8395, frontend :5568
```

Trace endpoint: `GET /api/day` (8 steps, the last 6 of them the act, `day`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `the-project-goes-in-the-safe` (`#tour/the-project-goes-in-the-safe`); the beat before it, `shut-down`, carries the question.

## The act

Where the project is, and its copies, in GB. The rows add to the last column on every step.

| Step | Label | In the workstation, running | In the workstation, shut down | In the safe | Left on the workstation | Counted so far |
|---|---|---|---|---|---|---|
| 2 | The drives go in, then the power | 0 | 5,000 | 0 | 0 | 5,000 |
| 3 | A day at full speed | 5,000 | 0 | 0 | 0 | 5,000 |
| 4 | Shut down before anything is pulled | 0 | 5,000 | 0 | 0 | 5,000 |
| 5 | The project goes in the safe | 0 | 0 | 5,000 | 210 | 5,210 |
| 6 | What stayed behind | 0 | 0 | 5,000 | 210 | 5,210 |
| 7 | The next evening, the system drive goes too | 0 | 0 | 5,210 | 0 | 5,210 |

Under the map the reader sets "Previews and cache of the day" (3 choices) and "They are written to" (2 choices) and "What goes in the safe" (2 choices). The page looks up one of 12 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- The shop offers the front with four NVMe drives, one of them the drive the machine starts from. Those drives hold up to 4 TB each, and the shop lists them as self-encrypting. A front bezel with a lock costs extra. Up to 60 cores, 4 TB of memory and four graphics cards of 300 W. [Precision 7960 Tower, Dell shop](https://www.dell.com/en-us/shop/desktop-computers/spd/precision7960tower), read 2026-12-30.
- "Up to 8 M.2 NVMe drives (four front and four rear)" and "optional lockable bezels" for both. The guidebook doesn't say whether the drives can be pulled while the machine runs. [Precision 7960 Tower technical guidebook](https://delltechnologies.com/asset/en-us/products/workstations/technical-support/precision-7960t-technical-guidebook.pdf), read 2026-12-30.
- One Xeon processor, 16 memory slots on 8 channels, a supply of up to 2,200 W, a loop for a chassis lock and a switch that notices an opened case. One network port runs at 10 Gb/s. [Precision 7960 Tower spec sheet](https://www.delltechnologies.com/asset/en-us/products/workstations/technical-support/precision-7960-tower-spec-sheet.pdf), read 2026-12-30.
- To take a drive out, press the handle of its carrier and slide the carrier out. The page sends the reader to "Before working inside your computer" first. [Service Manual, Removing the M.2 solid-state drive carrier](https://www.dell.com/support/manuals/en-us/precision-t7960-workstation/precision-t7960-service-manual/removing-the-m2-solid-state-drive-carrier?guid=guid-d09de719-e305-4e18-9e48-60f168725759&lang=en-us), read 2026-12-30.
- That page starts with "Save and close all open files" and "Shut down your computer". [Service Manual, Before working inside your computer](https://www.dell.com/support/manuals/en-us/precision-t7960-workstation/precision-t7960-service-manual/before-working-inside-your-computer?guid=guid-cef5001c-74ca-41ca-8c75-25e2a80e8909&lang=en-us), read 2026-12-30.
- Another Dell article calls the front bays of this family, the 7960 included, "Hot-Swappable drive bays", except for the drive the machine has started from. It doesn't mention NVMe drives. [Dell support article 142592, Eject drive does not work on boot drive](https://www.dell.com/support/kbdoc/en-np/000142592/precision-xx20-tower-eject-drive-doesn-t-work-on-boot-drive), read 2026-12-30.

**Read elsewhere**

- An owner of a 7960 writes that new drives in the front are "only recognized when the system is rebooted". Nobody from Dell has answered. [Dell Community, Precision 7960 front hot swap bays not working](https://www.dell.com/community/en/conversations/precision-fixed-workstations/dell-precision-7960-front-hot-swap-bays-not-working/66147a0682f15a216a17d3a0), read 2026-12-30.
- The review speaks of "up to four hot-swap flexbays on the front panel", with "everything, including the boot storage, quickly accessible from the front". [StorageReview, Dell Precision 7960 review](https://www.storagereview.com/review/dell-precision-7960-review), read 2026-12-30.
- Premiere Pro, a widely used program for cutting film, keeps its cache in the user's folder on the system drive unless told otherwise. It "can end up taking up hundreds of GB". [Puget Systems, How to configure storage and cache file locations in Premiere Pro](https://www.pugetsystems.com/labs/articles/How-to-Configure-Storage-and-Cache-File-Locations-in-Premiere-Pro-2292/), read 2026-12-30.
- Windows moves parts of memory that are seldom used to a hidden page file on a disk, to make room. [Microsoft, Introduction to the page file](https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file), read 2026-12-30.
- The page file lies "in the root directory of the system drive, typically the C: drive", unless told otherwise. [TechTarget, What is a pagefile?](https://techtarget.com/whatis/definition/pagefile), read 2026-12-31.
- Programs "will habitually dump temporary data" in a folder of the user's on the system drive. The article is from 2010 and about older editions of Windows. [TechTarget, Where does Windows store its temporary files](https://www.techtarget.com/searchenterprisedesktop/tip/Where-does-Windows-store-its-temporary-files), read 2026-12-31.

**Worked out from those**

- Dell's own pages disagree on whether the drives may be pulled from a running machine. The twin always shuts it down first, which is right in either case.
- 5,000 GB need two drives of 4 TB. Copying them over the 10 Gb/s port would take at least 67 minutes, each evening and each morning. Carrying two drives takes the walk to the safe.

**Chosen for this example**

- The project of 5,000 GB, half on each drive, the 200 GB of previews and cache, the 10 GB of temporary files and page file, the hours of the day and the two buyers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec has the drives pulled while the machine runs. Dell's manual shuts it down first, an article of Dell's calls the front bays hot-swappable, and an owner finds that they aren't. So the twin shuts the machine down.
- The spec puts the operating system on a drive inside. In the build with four NVMe drives the system drive sits in the front too, right beside the project. That makes it the drive that people forget, and it adds a last step in which it goes in the safe as well.
- The spec lets the project grow during the day. Here it stays at 5,000 GB. What the day leaves behind joins the ledger in the evening, when the project is in the safe and somebody counts it, so the total goes up by 210 GB there.
- The spec has up to 56 cores. Dell now lists up to 60.
- Open: whether NVMe drives in the front can be pulled from a running 7960. The guidebook is silent.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the ledger holds the project and from the evening on its copies
- the machine is shut down before a drive moves either way
- the last steps say what stayed and it is not empty
- nobody is told what stays before the project is in the safe
- only taking the system drive leaves nothing
- the project needs two drives and a copy would take over an hour
- every drive is in one place and what leaves a bay arrives in the safe

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
