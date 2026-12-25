# DellPowerEdgeR7515

A twin of the Dell PowerEdge R7515. Its one idea: **one processor's 128 PCIe lanes feed 24 NVMe drives and two full-width cards.**

Spec: [`product_specs/DellPowerEdgeR7515.md`](../product_specs/DellPowerEdgeR7515.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR7515        # backend :8146, frontend :5319
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `lanes` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-socket-pays-for-everything` (`#tour/one-socket-pays-for-everything`); the beat before it, `one-owner`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | 128 lanes, one owner | 24 NVMe drives: 0; Cards: 0; Free: 128 | 128 lanes | 175 W |
| 13 | Twenty-four drives take 96 | 24 NVMe drives: 96; Cards: 0; Free: 32 | 128 lanes | 415 W |
| 14 | Two cards take the rest | 24 NVMe drives: 96; Cards: 32; Free: 0 | 128 lanes | 460 W |
| 15 | Nothing on the far side | 24 NVMe drives: 96; Cards: 32; Free: 0 | 128 lanes | 475 W |

128 lanes, always: 24 drives x 4 = 96, two cards x 16 = 32, none free.

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r7515/per7515_ism_pub/inside-the-system?guid=guid-596ff001-4545-48e9-868e-bed545953db3&lang=en-us): 17 of the drawing's 20 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_ledger_is_always_the_whole_processor`, `test_the_drives_and_the_cards_spend_it_exactly`, `test_there_is_one_processor_on_the_map_and_no_second_socket`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** one processor between two memory banks, six fans, and the parts Dell labels. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the split. It is arithmetic from AMD's lane count and the width of each device. How Dell routes individual lanes was not read, and the page says so in the engine's notes. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
