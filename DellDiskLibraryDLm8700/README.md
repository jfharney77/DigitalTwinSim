# DellDiskLibraryDLm8700

A twin of Dell's Disk Library for mainframe DLm8700. Its one idea: **Disk storage that answers a mainframe as 3,072 tape drives and holds none: a tape marked scratch frees no room until space runs low or its time is up, which is also why one scratched by mistake can still come back.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellDiskLibraryDLm8700.md`](../product_specs/DellDiskLibraryDLm8700.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellDiskLibraryDLm8700        # backend :8194, frontend :5367
```

Trace endpoint: `GET /api/scratch` (8 steps, the last 5 of them the act, `scratch`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `thrown-away-and-still-there` (`#tour/thrown-away-and-still-there`); the beat before it, `a-month-later`, carries the question.

## The act

What the disks hold, in TB. The rows add to the last column on every step.

| Step | Label | Tapes in use | Tapes thrown away and still there | Free | Room in the library |
|---|---|---|---|---|---|
| 3 | A month of tapes | 300 | 0 | 200 | 500 |
| 4 | Thrown away, and still there | 180 | 120 | 200 | 500 |
| 5 | One of them was a mistake | 280 | 120 | 100 | 500 |
| 6 | Room is needed, and the oldest go | 360 | 45 | 95 | 500 |
| 7 | Their time is up | 360 | 0 | 140 | 500 |

Under the map the reader sets "Marked as scratch" (4 choices) and "Written after that" (6 choices) and "When the library may erase" (3 choices). The page looks up one of 72 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **Dell's drawing:** 5 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/dlm8700-architecture?guid=guid-9fe2cae1-2d7c-4210-932a-eca062e37334&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dlm_p_user_guide_8700_u_dd_7_0/images/GUID-422D7F30-7B31-4942-984B-1769DED5FF42-low.png).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- One tape engine plays "up to 512 virtual tape devices", and six play up to 3,072. [Dell DLm8700 User Guide 7.0, Tape emulation](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-emulation?guid=guid-21b2ff15-574e-471f-9f07-1195b046f71e&lang=en-us), read 2026-12-29.
- Each tape "is stored as a single file on one file system". A scratched tape can be used again for new data later. [Dell DLm8700 User Guide 7.0, Tape libraries](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-libraries?guid=guid-6c171551-561e-41d9-a167-6f71c9c815b1&lang=en-us), read 2026-12-29.
- "All the data in the scratched volume is retained at this time." After it has been erased, "the data cannot be recovered". [Dell DLm8700 User Guide 7.0, Scratch volumes](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/scratch-volumes?guid=guid-4613daf6-1f1a-4ef8-99f7-21c2ee17b493&lang=en-us), read 2026-12-29.
- By default, erasing starts when a tape library directory is 85% full, takes the oldest scratched tapes first, and goes on until 5% of the space has been won back. Set to 100%, nothing is ever erased by itself. A time to live can be set as well, counted from the day of scratching. Data of a tape still in use is never erased. [Dell DLm8700 User Guide 7.0, Delete (erase) scratch volume data](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/delete-erase-scratch-volume-data?guid=guid-2262ec90-c8f8-4043-b368-21bee9f98e27&lang=en-us), read 2026-12-29.
- The oldest go first "so that the most recently scratched tapes can be available for some time before being erased". [Dell DLm8700 User Guide 7.0, Space erase policy](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/space-erase-policy?guid=guid-72c909c2-277a-4f9a-8691-3c23e61b8a33&lang=en-us), read 2026-12-29.
- The mainframe is told that the devices are 3490 or 3590 tape drives, 16 to a control unit. [Dell DLm8700 User Guide 7.0, Defining DLm devices with HCD](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/defining-dlm-devices-with-hcd?guid=guid-7768aec8-4ae4-4ce2-b87a-0b994c45cc91&lang=en-us), read 2026-12-27.
- Four FICON ports to an engine. A setup of several racks has one to eight engines. [Dell DLm8700 User Guide 7.0, VTE](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/vte?guid=guid-8765a2d5-ba4f-4efa-ad7a-aa233e8904f6&lang=en-us), read 2026-12-29.
- Behind the engines: two data switches, two switches for the people who run it, and by default up to four Data Domain and two PowerScale systems. [Dell DLm8700 User Guide 7.0, DLm8700 architecture](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/dlm8700-architecture?guid=guid-9fe2cae1-2d7c-4210-932a-eca062e37334&lang=en-us), read 2026-12-29.
- Release 7.0 brought the models 2700 and 8700, with 32 Gb FICON to the mainframe and 25 GbE to the storage. [Dell, mainframe storage page](https://www.dell.com/en-us/lp/storage-mainframe), read 2026-12-29.

**Worked out from those**

- 85% of 500 TB is 425, and 5% is 25, so each round of erasing brings the library from 425 TB down to 400. Dell writes "five percent of the available disk space". The twin takes that as 5% of the whole library.

**Chosen for this example**

- A library of 500 TB, the amounts written, and a time to live of 30 days. All TB are sizes as the mainframe wrote them. On storage that keeps repeated data only once, erasing a tape frees less than its size, and later.
- New tapes are taken to be blank or already erased ones, which Dell says are picked first. A scratched tape that is picked for new data loses its old data at once.
- The two customers on the use-case page.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had not found when erasing starts. Dell's guide says at 85% full, 5% at a time, and that contradicts the spec's third step, which filled the library to 90% with nothing erased. The amounts written are smaller now, and the last two steps read 360, 45 and 95 TB, then 360, 0 and 140.
- The spec had 80 TB written into 50 free. With Dell's rule the library starts erasing long before it runs out of room, in rounds of 25 TB while the writing goes on.
- Time to live is something the customer may set, and Dell gives no usual value. The 30 days are invented.
- Dell's drawing shows eight engines and its page on the engines allows up to eight. The twin draws six, because 3,072 drives is the number Dell gives for six.
- Dell's engine page lists 4, 8 and 16 Gb for the FICON ports, while Dell's drawing and its mainframe page say 32 Gb. The twin goes with 32 Gb and nothing on the map depends on it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the library is 500 tb on every step
- the steps read as dells rule says
- throwing tapes away frees exactly nothing
- erasing takes scratched tapes and never one in use
- nothing is erased before 85 percent
- no tape drive is ever installed
- the squares show the ledger
- a library that never erases can fill up

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
