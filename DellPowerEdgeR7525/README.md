# DellPowerEdgeR7525

A twin of the Dell PowerEdge R7525. Its one idea: **the same connectors carry a link between the processors or drives: give up one link of four and 32 more lanes reach the devices.**

Spec: [`product_specs/DellPowerEdgeR7525.md`](../product_specs/DellPowerEdgeR7525.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR7525        # backend :8147, frontend :5320
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `lanes` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `a-link-or-a-drive` (`#tour/a-link-or-a-drive`); the beat before it, `running-out-of-lanes`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Four links, half the lanes | 4 links between the processors: 128; 24 NVMe drives: 0; Cards: 0; Free: 128 | 256 lanes | 255 W |
| 13 | The drives take most of the rest | 4 links between the processors: 128; 24 NVMe drives: 96; Cards: 0; Free: 32 | 256 lanes | 495 W |
| 14 | One link becomes 32 lanes | 3 links between the processors: 96; 24 NVMe drives: 96; Cards: 0; Free: 64 | 256 lanes | 495 W |
| 15 | Four cards instead of two | 3 links between the processors: 96; 24 NVMe drives: 96; Cards: 64; Free: 0 | 256 lanes | 585 W |

256 lanes, always (two processors x 128). A link takes 16 from each side, so four links leave 128 for devices and three leave 160.

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-us/oth-r7525/r7525_ism_pub/inside-the-system?guid=guid-be52d6ae-537d-4fca-b982-7da2d7f9939e&lang=en-us): 24 of the drawing's 27 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_total_never_moves`, `test_amds_arithmetic`, `test_four_links_leave_no_more_than_one_processor_offers`, `test_one_link_moves_exactly_thirty_two_lanes_to_free`, `test_the_fourth_card_needs_the_trade`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** that Dell's table of board connectors names them "XGMI/NVMe", from a search excerpt; the parts in the figure. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the build with 24 drives and four cards. Lane counts are AMD's published design, from memory. That the outlined blue cables are the XGMI/NVMe ones is an inference from their place and Dell's connector name; Dell's figure does not number them. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
