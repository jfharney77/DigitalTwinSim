# DellPowerEdgeR660

A twin of the Dell PowerEdge R660. Its one idea: **two 350 W processors in one rack unit: every watt is in the ledger, and the fans' row grows fastest.**

Spec: [`product_specs/DellPowerEdgeR660.md`](../product_specs/DellPowerEdgeR660.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR660        # backend :8145, frontend :5318
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `load` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `seven-hundred-watts-in-one-u` (`#tour/seven-hundred-watts-in-one-u`); the beat before it, `the-fans-speed-up`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Hardly working | Two processors: 120; 32 memory modules: 64; 10 flash drives: 40; Board and network: 60; Fans: 5 | 289 W | 289 W |
| 13 | Half load | Two processors: 410; 32 memory modules: 128; 10 flash drives: 80; Board and network: 75; Fans: 30 | 723 W | 723 W |
| 14 | Both processors flat out | Two processors: 700; 32 memory modules: 192; 10 flash drives: 120; Board and network: 90; Fans: 131 | 1,233 W | 1233 W |
| 15 | One supply carries it | Two processors: 700; 32 memory modules: 192; 10 flash drives: 120; Board and network: 90; Fans: 131 | 1,233 W | 1233 W |

Watts by part at a load from 0 to 1; the total is the step's power, computed once. Fan power is the full-speed figure times the cube of the speed (the fan affinity law).

## Dell's picture beside the drawing

- [Inside the system view](https://www.dell.com/support/manuals/en-us/poweredge-r660/r660_ism_pub/inside-the-system?guid=guid-3f3f3a56-352d-47e8-b9ea-08467e6f73ba&lang=en-us): 20 of the drawing's 22 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_ledger_is_the_servers_power_on_every_step`, `test_the_act_starts_where_the_power_on_ended`, `test_both_processors_reach_their_limit`, `test_the_fans_grow_by_the_largest_factor_as_the_question_says`, `test_fan_power_follows_the_cube_of_speed`, `test_one_supply_carries_the_worst_step_and_the_smaller_one_would_not`, `test_forty_of_them_need_the_fifty_kilowatts_the_build_sheet_quotes`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** the parts and their places in Dell's figure. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** every watt except the 350 W processor limit, which is from memory; 180 W for all fans at full speed; the load steps. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
