# DellPowerEdgeR640

A twin of the Dell PowerEdge R640. Its one idea: **the R740's processors in half the height: twenty servers house forty processors in 20U, and give up a hundred slots.**

Spec: [`product_specs/DellPowerEdgeR640.md`](../product_specs/DellPowerEdgeR640.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR640        # backend :8143, frontend :5316
```

Trace endpoint: `GET /api/poweron` (15 steps: the twelve every PowerEdge chassis twin shares, then the `rack` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `half-the-rack-fewer-slots` (`#tour/half-the-rack-fewer-slots`); the beat before it, `half-the-rack-stays-empty`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Half the rack stays empty | 20 × R640, 1U each: 20; Left empty: 20 | 40 U | 215 W |
| 13 | Count the card slots | 20 × R640, 3 each: 60; Given up for the height: 100 | 160 slots | 215 W |
| 14 | Full load through a thin box | 20 × R640, 1U each: 20; Left empty: 20 | 40 U | 560 W |

Rack units for forty processors in two-processor servers, 1U each beside 2U each, and the slots each fleet can hold (3 and 8 at most a server).

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-us/oth-r640/per640_ism_pub/inside-the-system?guid=guid-3f3b99cc-d6ee-4d5c-9cc1-51f98e96b084&lang=en-us): 23 of the drawing's 26 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_servers_house_exactly_the_processors`, `test_half_the_rack_is_saved`, `test_the_slots_lost_are_the_difference_between_the_two_machines`, `test_the_fans_run_faster_under_load_than_at_idle`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** the parts and their places in Dell's figure. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the job of forty processors. The slot maxima are from memory. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
