# Disk Library for mainframe DLm8700: plays the part of a tape library so faithfully that a tape you have thrown away still takes up room

- **Twin:** [`DellDiskLibraryDLm8700/`](../DellDiskLibraryDLm8700/README.md) · **Family:** storage · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellPowerProtect` stores backups that know they are on disk. Here the writer believes it is writing to tape. The proposed `DellPowerVaultML3` is a real tape library, and the two make a pair.

## The idea

A mainframe has run its nightly jobs against tape for decades, and nobody wants to rewrite them. The DLm8700 answers as up to 3,072 tape drives and has none: each tape is one file on ordinary storage. Nothing has to change on the mainframe, and that includes how a tape is thrown away. A tape that is no longer needed is marked "scratch", which on a shelf costs nothing. Here the file is still on disk with its data in it, until space runs low or its time is up. The room comes back later than the job log says. The gain from the same habit is that a tape scratched by mistake is still there.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy. The user guide is Dell's for the DLm8700, release 7.0.

| Fact | How it is known |
|---|---|
| One tape engine can "emulate up to 512 virtual tape devices", six can emulate 3,072 | read from Dell, summarised ([tape emulation](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-emulation?guid=guid-21b2ff15-574e-471f-9f07-1195b046f71e&lang=en-us)) |
| "Each tape volume (VOLSER) is stored as a single file on one file system" | read from Dell, summarised ([tape libraries](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/tape-libraries?guid=guid-6c171551-561e-41d9-a167-6f71c9c815b1&lang=en-us)) |
| Scratched tapes keep their data. When space is low the library erases the oldest scratched one first, and any whose time to live has passed. After that the data cannot be recovered | read from Dell, summarised ([scratch volumes](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/scratch-volumes?guid=guid-4613daf6-1f1a-4ef8-99f7-21c2ee17b493&lang=en-us)) |
| The mainframe is told the devices are 3490 or 3590 tape drives, 16 to a control unit | read from Dell, summarised ([defining devices](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/defining-dlm-devices-with-hcd?guid=guid-7768aec8-4ae4-4ce2-b87a-0b994c45cc91&lang=en-us)) |
| Four mainframe channels (FICON) to an engine; behind it, up to four Data Domain and two PowerScale systems by default | read from Dell, summarised ([engine](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/vte?guid=guid-8765a2d5-ba4f-4efa-ad7a-aa233e8904f6&lang=en-us), [architecture](https://www.dell.com/support/manuals/en-us/disk-library-for-mainframe-dlm8700/dlm_p_user_guide_8700_u_dd_7_0/dlm8700-architecture?guid=guid-9fe2cae1-2d7c-4210-932a-eca062e37334&lang=en-us)) |
| 32 Gb channels and 25 GbE to the storage; still on Dell's mainframe storage page | read from Dell, summarised ([mainframe storage](https://www.dell.com/en-us/lp/storage-mainframe)) |
| A 500 TB library and the sizes of each night's work | illustrative |

## The picture

- **Architecture:** on the architecture page above, [the picture](https://dl.dell.com/content/guides/public/Html/dlm_p_user_guide_8700_u_dd_7_0/images/GUID-422D7F30-7B31-4942-984B-1769DED5FF42-low.png), a diagram and not a view of the machine.
- **Rear of the tape engine:** figure 3 on the engine page, file name GUID-B46DCAD4-D552-4570-A9B3-E29377677DF3-low.png in the same folder.

The addresses come from Dell's pages; the pictures were not looked at. No figure of the inside of the cabinet was found, so pair the diagram's boxes with the map's. Show it live from Dell (skill, step 8). Do not copy it.

## The map

Left to right, as the data goes: mainframe, four channels, **tape engine, drawn with its 512 pretend drives**, two switches, storage, **the folder of tapes: current, scratched, free**. Beside it, in outline and empty, **the robot, shelves and real drives that are not there**. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `scratch`. **Ledger:** TB in the library: current tapes, scratched tapes still on disk, free. The total is 500. Beside it: tape drives the mainframe sees (3,072) and tape drives in the cabinet (0).

| Step | What happens | Current / scratched / free |
|---|---|---|
| 1 | A month of nightly tapes | 300 / 0 / 200 |
| 2 | 120 TB expire. The tape manager marks them scratch, and nothing is freed | 180 / 120 / 200 |
| 3 | 150 TB of new tapes are written | 330 / 120 / 50 |
| 4 | 80 TB more. Only 50 are free, so the oldest 40 TB of scratched tapes are erased first | 410 / 80 / 10 |
| 5 | The rest pass their time to live and are erased | 410 / 0 / 90 |

Step 2 makes the claim: the report says 120 TB of tapes were released and the free space has not moved. The other side of it is shown at step 3, where a tape scratched by mistake can still be brought back, and at step 4, where for the oldest it is too late.

## Components, builds and tour

- **Categories:** tape engines, channels, storage behind them, tape types, scratch and time to live, copies to a second site, locked (WORM) tapes, cloud, the smaller DLm2700.
- **Builds:** A bank whose jobs name tape in ten thousand places and must not change, which sets a short time to live and watches free space. A firm rewriting its last mainframe jobs, which should not buy a tape library, real or pretend.
- **Signature step:** `thrown-away-and-still-there`
- **Question:** The tape manager marks 120 TB of tapes as scratch. How much disk space does that free at that moment? A: 120 TB. B: none. C: it depends on the tape type. Answer: B.

## Tests that only this twin has

- Current, scratched and free add to 500 on every step.
- Marking tapes scratch changes "free" by exactly zero.
- Erasing always takes the oldest scratched tapes, and never a current one.
- Tape drives in the cabinet is 0 on every step while the mainframe's count is 512 times the engines.

## Open questions

- On deduplicating storage, erasing a file frees only the blocks no other file uses, and only after that system's own clean-up. The TB here are sizes as the mainframe wrote them. Decide whether to show both.
- The usual default for time to live, and the free-space level at which erasing starts. Neither was read.
- The data sheet and spec sheet could not be opened, so throughput and mount times are left out.
- How many engines a DLm8700 is sold with today. Six is the largest number the guide names.
