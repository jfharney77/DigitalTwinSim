# DellPowerEdgeR650

A twin of the Dell PowerEdge R650. Its one idea: **the RAID controller sits at the front beside the drives and uses none of the three card slots.**

Spec: [`product_specs/DellPowerEdgeR650.md`](../product_specs/DellPowerEdgeR650.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR650        # backend :8144, frontend :5317
```

Trace endpoint: `GET /api/poweron` (17 steps: the twelve every PowerEdge chassis twin shares, then the `slots` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `raid-without-a-slot` (`#tour/raid-without-a-slot`); the beat before it, `three-slots-and-no-more`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Three slots, all free | RAID controller: 0; 100 GbE network cards: 0; Fibre Channel card: 0; Free: 3 | 3 slots | 238 W |
| 13 | RAID takes none of them | RAID controller: 0; 100 GbE network cards: 0; Fibre Channel card: 0; Free: 3 | 3 slots | 238 W |
| 14 | Two network cards go in | RAID controller: 0; 100 GbE network cards: 2; Fibre Channel card: 0; Free: 1 | 3 slots | 278 W |
| 15 | The last slot is used | RAID controller: 0; 100 GbE network cards: 2; Fibre Channel card: 1; Free: 0 | 3 slots | 290 W |
| 16 | If RAID had needed a slot | RAID controller: 1; 100 GbE network cards: 2; Fibre Channel card: 0; Free: 0 | 3 slots | 278 W |

Three slots, always. Rows for RAID, network, Fibre Channel and free. The RAID row is zero in the machine as built; the last step is a what-if with a RAID card in a slot.

## Dell's picture beside the drawing

- [Front-mounted PERC](https://www.dell.com/support/manuals/en-us/poweredge-r650/per650_ism_pub/inside-the-system?guid=guid-66eea213-2bf5-4f02-a8c5-f73e17eb0b93&lang=en-us): 19 of the drawing's 21 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_there_are_always_three_slots`, `test_raid_uses_none_of_them_as_built_and_one_in_the_what_if`, `test_every_wanted_card_fits_as_built_and_one_does_not_otherwise`, `test_dells_picture_shows_the_controller_in_front_of_the_backplane`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** the front-mounted fPERC (callout 13) and the BOSS-S2 module (callout 9); that a BOSS-S2 holds two M.2 drives, from a search excerpt. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the three cards this buyer wants, and the what-if. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
