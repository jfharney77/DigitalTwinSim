# DellPrecision7875Tower

A twin of Precision 7875 Tower. Its one idea: **A Threadripper PRO tower whose 12-core processor lights up every slot the 96-core one does: the dearest processor adds cores and cache, and not one lane.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPrecision7875Tower.md`](../product_specs/DellPrecision7875Tower.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPrecision7875Tower        # backend :8223, frontend :5396
```

Trace endpoint: `GET /api/fill` (8 steps, the last 6 of them the act, `fill`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `same-slots-eight-times-the-cores` (`#tour/same-slots-eight-times-the-cores`); the beat before it, `a-full-machine`, carries the question.

## The act

Where the lanes go, in lanes. The rows add to the last column on every step.

| Step | Label | Used by cards | Used by drives | Not in use | Lanes brought out to slots and drives |
|---|---|---|---|---|---|
| 2 | The smallest processor and one drive | 0 | 4 | 72 | 76 |
| 3 | Two graphics cards | 32 | 4 | 40 | 76 |
| 4 | Capture and network | 48 | 4 | 24 | 76 |
| 5 | Three more drives | 48 | 16 | 12 | 76 |
| 6 | Eight times the cores, the same slots | 48 | 16 | 12 | 76 |
| 7 | What the money does buy | 48 | 16 | 12 | 76 |

Under the map the reader sets "Processor" (6 choices) and "Cards" (4 choices) and "M.2 drives" (4 choices). The page looks up one of 96 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **System board:** 10 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/system-board-callouts?guid=guid-8c8bf2ff-d799-49db-855a-e1afc7a9f4c3&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/precision_7875_tower_om/images/GUID-893A565B-E8C3-4167-8920-1F784163316C-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- Six slots: two x16, one of them Gen5 and one Gen4, one Gen5 x8, two Gen4 x8, and one more Gen4 x8 with only four lanes behind it. Four M.2 drives, two inside and two in bays at the front. The page ties no slot to a processor. [Owner's Manual, internal slots](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/internal-slots?guid=guid-97d4d247-eb0a-422e-8b30-106fe824f763&lang=en-us), read 2026-12-30.
- The order of the slots on the board, and the numbers on the picture. [Owner's Manual, system board callouts](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/system-board-callouts?guid=guid-8c8bf2ff-d799-49db-855a-e1afc7a9f4c3&lang=en-us), read 2026-12-30.
- Twelve processors in two generations, 12 to 96 cores, all rated 350 W. The 12-core 7945WX has 76 MB of cache and starts at 4.7 GHz; the 96-core 7995WX has 480 MB and starts at 2.5 GHz. [Owner's Manual, processor](https://www.dell.com/support/manuals/en-us/precision-t7875-workstation/precision_7875_tower_om/processor?guid=guid-fc16090c-53af-40bd-98c0-91a0c4539e77&lang=en-us), read 2026-12-30.
- $4,958 with the 7945WX. The 32-core 7975WX adds $3,110 and the 7995WX $10,460. The newer 9000 series adds $130 to $1,870 more for the same number of cores. A stored copy of the page from 2026-12-27. [Precision 7875 Tower, Dell shop](https://www.dell.com/en-us/shop/desktop-computers/spd/precisiontower7875), read 2026-12-30.
- Two graphics cards of 300 W or one of 500 W. Power supplies of 1,000 and 1,350 W. Eight memory slots, up to 2 TB. [Precision 7875 spec sheet](https://i.dell.com/sites/csdocuments/Merchandizing_Docs/en/precision-7875-spec-sheet.pdf), read 2026-12-30.

**Read elsewhere**

- AMD gives 128 lanes and 8 memory channels for the 7995WX and for every other model it lists there, down to 24 cores. [AMD, Ryzen Threadripper PRO 7000 series quick reference guide](https://www.amd.com/content/dam/amd/en/documents/partner-hub/threadripper/ryzen-threadripper-pro-7000-series-qrg.pdf), read 2026-12-30.
- AMD gives 8 memory channels for the 12-core 7945WX too. [AMD, Threadripper PRO 7000 solution guide](https://www.amd.com/content/dam/amd/en/documents/processor-tech-docs/solution-briefs/threadripperpro7000-solutionguide-ss.pdf), read 2026-12-30.
- 128 lanes from the 12-core 7945WX itself. Its cores sit on two small chips. [TechPowerUp, Threadripper PRO 7945WX](https://techpowerup.com/cpu-specs/threadripper-pro-7945wx.c3362), read 2026-12-30.
- On an earlier Threadripper PRO the 16-core processor got no more memory speed than one with half the channels, most likely because it has only two chiplets. No measurement on this machine was found. [AnandTech, AMD Threadripper Pro review](https://www.anandtech.com/show/16805/amd-threadripper-pro-review-an-upgrade-over-regular-threadripper/11), read 2026-12-31.

**Worked out from those**

- Lanes Dell brings out: 16 + 16 + 8 + 8 + 8 + 4 for the slots and 4 x 4 for the drives, 76 in all, of the processor's 128.
- At their starting clocks, 96 cores at 2.5 GHz do 240 units of work while 12 at 4.7 GHz do 56.4: 4.3 times as much, if a job keeps every core busy.

**Chosen for this example**

- The twin counts four lanes for each M.2 drive, and a Gen5 lane is twice as fast as a Gen4 one. A graphics card of 300 W is two slots thick, so the cards in slots 2 and 5 cover slots 3 and 6.
- Dell doesn't say whether slot 3, 4 or 6 is the one with four lanes. The twin draws it as slot 6. The total is the same either way.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec left open which of slots 3, 4 and 6 has four lanes. Dell's slot table doesn't name it and the board page calls all three x8, so the twin draws it as slot 6 and says so.
- Two wide graphics cards cover the slots beside them, so the 12 lanes left over can't take a card in that build. The spec counted them as free. The ledger row reads "Not in use" and the two slots read "covered".
- A sixth step was added on what the money for the 96-core does buy: cores, cache, and more of the memory's speed. The figure of 4.3 times is the twin's own, from Dell's clocks.
- How much memory speed the 12-core reaches was not found measured, so it is in words with no number.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the total comes from the slot list
- changing the processor changes no lane
- nothing is added to the price until the swap
- the case takes two cards of 300 watts and not two of 500
- the large processor does more work

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
