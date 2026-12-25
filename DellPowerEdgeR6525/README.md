# DellPowerEdgeR6525

A twin of the Dell PowerEdge R6525. Its one idea: **firmware can present each processor as one, two or four memory neighbourhoods; the sixteen channels never change.**

Spec: [`product_specs/DellPowerEdgeR6525.md`](../product_specs/DellPowerEdgeR6525.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR6525        # backend :8148, frontend :5321
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `numa` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `one-socket-four-neighbourhoods` (`#tour/one-socket-four-neighbourhoods`); the beat before it, `one-neighbourhood-each`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | One neighbourhood each | CPU 1, all of it: 8; CPU 2, all of it: 8 | 16 channels | 250 W |
| 13 | Two halves | CPU 1, half 1: 4; CPU 1, half 2: 4; CPU 2, half 1: 4; CPU 2, half 2: 4 | 16 channels | 270 W |
| 14 | Four quarters | CPU 1, quarter 1: 2; CPU 1, quarter 2: 2; CPU 1, quarter 3: 2; CPU 1, quarter 4: 2; CPU 2, quarter 1: 2; CPU 2, quarter 2: 2; CPU 2, quarter 3: 2; CPU 2, quarter 4: 2 | 16 channels | 270 W |
| 15 | Eight jobs, one to each | CPU 1, quarter 1: 2; CPU 1, quarter 2: 2; CPU 1, quarter 3: 2; CPU 1, quarter 4: 2; CPU 2, quarter 1: 2; CPU 2, quarter 2: 2; CPU 2, quarter 3: 2; CPU 2, quarter 4: 2 | 16 channels | 560 W |

Channels by NUMA node: 2, 4 or 8 nodes of 8, 4 or 2 channels. 25.6 GB/s a channel is DDR4-3200 times 8 bytes. Each change costs this machine's own power-on.

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-gb/poweredge-r6525/r6525_ism_pub/inside-the-system?guid=guid-63eaddd2-61e7-4a37-af1f-551225ff8274&lang=en-us): 20 of the drawing's 22 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_there_are_always_sixteen_channels`, `test_the_rows_are_the_nodes`, `test_total_bandwidth_is_the_same_at_every_setting`, `test_each_change_costs_one_whole_power_on`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** eight channels a processor, two slots a channel, 32 slots, from a search excerpt of Dell's memory guidelines; the xGMI cables (callout 16). `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the eight pinned jobs and their load. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
