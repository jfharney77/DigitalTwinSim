# DellPowerEdgeR940

A twin of the Dell PowerEdge R940. Its one idea: **processors 3 and 4, and half the memory slots, are on a module that lies over the first two.**

Spec: [`product_specs/DellPowerEdgeR940.md`](../product_specs/DellPowerEdgeR940.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR940        # backend :8149, frontend :5322
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `expand` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `two-more-sockets-on-a-second-floor` (`#tour/two-more-sockets-on-a-second-floor`); the beat before it, `ground-floor-only`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Two processors on the ground floor | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 0 | 24 slots | 270 W |
| 13 | The second floor is lowered in | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots | 0 W |
| 14 | Four processors start together | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots | 640 W |
| 15 | One machine on two floors | System board, processors 1 and 2: 24; Expansion module, processors 3 and 4: 24 | 48 slots | 455 W |

Memory slots by floor: 24 on the system board, then 24 more on the module.

## Dell's picture beside the drawing

- [With four processors](https://www.dell.com/support/manuals/en-uk/poweredge-r940/per940_ism_pub/inside-the-system?guid=guid-eff4c9a5-2f73-4054-aae0-64a31f4a6fb7&lang=en-us): 25 of the drawing's 35 parts are outlined and paired.
- [With two processors](https://www.dell.com/support/manuals/en-uk/poweredge-r940/per940_ism_pub/inside-the-system?guid=guid-eff4c9a5-2f73-4054-aae0-64a31f4a6fb7&lang=en-us): 20 of the drawing's 35 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_module_takes_the_slots_from_24_to_48`, `test_the_module_goes_in_with_the_power_off`, `test_four_processors_take_longer_to_start_than_two`, `test_each_of_dells_pictures_hides_the_other_floor`, `test_the_trace_promises_no_field_upgrade`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** both of Dell's figures, with two processors and with four; 3U, 24 slots without the module and 48 with it, 3 TB and 6 TB, from a search excerpt of Dell's overview; that the module is lowered by its handle until it clicks. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the time to fit the module and every watt. Whether Dell supports turning a two-processor machine into a four-processor one in the field was not checked, and nothing in the twin says it does. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
