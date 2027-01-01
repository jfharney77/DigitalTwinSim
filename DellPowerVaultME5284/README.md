# DellPowerVaultME5284

A twin of PowerVault ME5284. Its one idea: **A storage box with 84 disks standing in two drawers: to change one, 42 slide out together and the healthy ones go on working, but the drawer has to be shut again within two minutes.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPowerVaultME5284.md`](../product_specs/DellPowerVaultME5284.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPowerVaultME5284        # backend :8394, frontend :5567
```

Trace endpoint: `GET /api/drawer` (8 steps, the last 6 of them the act, `drawer`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `forty-two-move-and-none-stop` (`#tour/forty-two-move-and-none-stop`); the beat before it, `a-disk-dies`, carries the question.

## The act

What the 84 disks are doing, in disks. The rows add to the last column on every step.

| Step | Label | Working, shut in | Working, out in the open | Failed or being changed | Disks in the box |
|---|---|---|---|---|---|
| 2 | Both drawers shut | 84 | 0 | 0 | 84 |
| 3 | One disk fails | 83 | 0 | 1 | 84 |
| 4 | The drawer comes out, and nothing stops | 42 | 41 | 1 | 84 |
| 5 | Wait half a minute, then swap | 42 | 41 | 1 | 84 |
| 6 | Shut again, with time to spare | 84 | 0 | 0 | 84 |
| 7 | Another day the drawer stays open | 42 | 42 | 0 | 84 |

Under the map the reader sets "Disks to change" (4 choices) and "The new disk is" (3 choices) and "How you wait" (2 choices). The page looks up one of 24 answers the engine worked out beforehand.

## Where the numbers come from

**Read on Dell's pages**

- Drawers "must not be left open for longer than two minutes", or "airflow and cooling will be compromised". A drawer has 42 slots, and a disk can be changed "while the enclosure is in operation". [ME52xx Series Owner's Manual, 5U84 enclosure drawers](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-drawers?guid=guid-d3ea0beb-99f1-45ed-aa1c-35843eae54e5&lang=en-us), read 2026-12-30.
- Changing a disk "must be completed within two minutes of opening a drawer". The limit holds while the box is switched on. [ME52xx Series Owner's Manual, Accessing the drawers of a 5U84 chassis](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/accessing-the-drawers-of-a-5u84-chassis?guid=guid-c755106b-a38c-457b-8f9f-a9566a947703&lang=en-us), read 2026-12-30.
- Disks "can be replaced without halting I/O to the disk groups". A released disk needs 30 seconds to stop turning before it is lifted out. If the box gets too hot, it may "automatically shut down or restart". The new disk has to be of the same type and at least as large. [ME52xx Series Owner's Manual, Replacing a DDIC in a 5U enclosure](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/replacing-a-ddic-in-a-5u-enclosure?guid=guid-d6723edb-d2df-4390-a9d5-8c542867fead&lang=en-us), read 2026-12-30.
- "Remove a DDIC only if a replacement DDIC is available." DDIC is Dell's name for a disk in its carrier. Shutting a drawer with a slot left empty can also cause cooling problems. [ME52xx Series Owner's Manual, Removing a DDIC from a 5U enclosure](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/removing-a-ddic-from-a-5u-enclosure?guid=guid-90fca99c-5c37-4e97-b680-bdaa0b8bfd60&lang=en-us), read 2026-12-30.
- An amber light on the drawer's front, and one on the disk, show which disk has failed. Another light watches "the cabling between the drawer and the back of the enclosure". [ME52xx Series Owner's Manual, ME5284 drawer LEDs](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/me5284-drawer-leds?guid=guid-4fc0d8eb-7192-4fc0-bfb3-7a82cd4735de&lang=en-us), read 2026-12-30.
- 84 disks in two drawers, 14 to a row. [ME52xx Series Owner's Manual, 5U84 enclosure core product](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-core-product?guid=guid-eac41728-2b3c-43cd-ac1f-d7eabfecd179&lang=en-us), read 2026-12-30.
- Two controllers, always both. If one fails, the other carries on alone. Two power supplies, and fan modules at the back. [ME52xx Series Owner's Manual, 5U84 enclosure rear panel](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/5u84-enclosure-rear-panel?guid=guid-28d5a096-cbc0-45bc-a70d-9a157c6a9ecf&lang=en-us), read 2026-12-30.
- The full box weighs up to 135 kg and the empty one 64 kg. It is 222.3 mm high and 981 mm deep, and runs on 200 to 240 V. [ME52xx Series Owner's Manual, Technical specifications](https://www.dell.com/support/manuals/en-us/powervault-me5212/freya_me52_mlk_om/technical-specifications?guid=guid-4030ebcc-5687-4783-962b-7c968b40266f&lang=en-us), read 2026-12-30.
- At least 28 disks. With three more boxes of 84, up to 336. 32 GB of memory. ADAPT is "distributed erasure coding that reduces rebuild times when drive failures occur". The ME5212 is the smaller box with 12 disks at the front, the ME5224 the one with 24. [Dell PowerVault ME52xx spec sheet](https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/powervault-me52xx-spec-sheet.pdf), read 2026-12-30.
- With ADAPT, "reconstruction will start immediately without waiting for replacement of the failed disk". A new disk in the same slot is taken in without being asked. The guide is the one for the first ME5 boxes. [PowerVault ME5 Administrator's Guide, ADAPT reconstruction](https://www.dell.com/support/manuals/en-us/powervault-me5024/me5_series_ag/adapt-reconstruction?guid=guid-a1a419e5-4e5b-4a2e-886a-3bc80e496227&lang=en-us), read 2026-12-30.
- ADAPT keeps free room spread over all disks. By default it is as large as the two largest disks together. From the same older guide. [PowerVault ME5 Administrator's Guide, ADAPT](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/adapt?guid=guid-8e800f7c-0e67-41fa-aaec-cd2cc976b983&lang=en-us), read 2026-12-30.
- The older rules, such as RAID 6, use a spare disk that waits. "If no compatible disk is available, reconstruction cannot start." From the same older guide. [PowerVault ME5 Administrator's Guide, Spares](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_ag/spares?guid=guid-e84c3178-af97-46c7-9623-877735b0b24d&lang=en-us), read 2026-12-30.
- Disks are added in whole rows of 14, from the front of a drawer to the back, and one drawer may be only one row ahead of the other. From the manual for the first ME5 boxes. [PowerVault ME5 Series Owner's Manual, Populating drawers](https://www.dell.com/support/manuals/en-us/powervault-me5084/me5_series_om/populating-drawers?guid=guid-eed8d7aa-eee3-4475-b192-fccfc13b0b55&lang=en-us), read 2026-12-30.
- Hard disks from 4 to 24 TB and SSDs up to 7.68 TB, four kinds of connection to servers. The shop's page was last seen on the date given here. [PowerVault ME5284, Dell shop](https://www.dell.com/en-us/shop/ipovw/powervault-me5284), read 2026-12-18.

**Worked out from those**

- The disks of a full box weigh about 135 minus 64, 71 kg. Half of that, 35.5 kg, slides out with a drawer.
- The ME5212 has 12 large disks at the front of a box two units high. Five units would hold 30 that way, and the drawers hold 84.
- That the other 41 disks of an open drawer go on working follows from Dell's words: the drawer has to come out for the change, and the servers don't have to stop for it. Dell doesn't put it as a number of disks.
- One disk takes 10 seconds to pull the drawer out, 30 to wait, 20 to swap and 10 to shut: 70 of the 120 seconds. Each further disk, one after the other, adds 50.

**Chosen for this example**

- The 10, 20 and 10 seconds, the days of the story, the drawer that is forgotten for five minutes, the times it takes to fetch a disk, and the two buyers. That the failed disk's data has been written again by the next morning is also the story's own. Dell gives no time for it.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec had two minutes and one drawer at a time down as things to check. The ME5284's own manual gives the two minutes. It says nothing about opening both drawers, so that rule was left out.
- The spec lets the rebuild start when the drawer shuts. Dell's guide says that with ADAPT it starts as soon as the disk fails, on free room that the other disks keep. So the twin has the data safe again before anybody opens the drawer, and gives no time for it because Dell doesn't.
- With both drawers shut the spec's ledger has 42 in the open drawer. Here all 84 count as shut in, and disks move to the second row only when a drawer is out.
- A step was added for the 30 seconds in which a released disk stops turning. They take a quarter of the two minutes.
- The last step gives no temperature. Dell says only that a box that gets too hot may shut down or restart by itself.
- Open: how long a drawer should stay shut before it may be opened again. No page gives it.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the three rows are the 84 disks on every step
- opening a drawer stops no disk
- the cells on the map are the rows of the ledger
- the data is written again before the drawer is opened
- one disk fits into two minutes and a forgotten drawer does not
- waiting together turns three disks from too many into enough
- a disk that has to be fetched is always too late

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
