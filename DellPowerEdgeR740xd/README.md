# DellPowerEdgeR740xd

A twin of the Dell PowerEdge R740xd. Its one idea: **drives go in three places, and the four over the processors are the ones the fans answer for.**

Spec: [`product_specs/DellPowerEdgeR740xd.md`](../product_specs/DellPowerEdgeR740xd.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR740xd        # backend :8142, frontend :5315
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `fill` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `drives-in-three-places` (`#tour/drives-in-three-places`); the beat before it, `twelve-at-the-front`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | Twelve at the front | Front bay: 12; Tray over the processors: 0; Rear cage: 0 | 12 drives | 316 W |
| 13 | Four over the processors | Front bay: 12; Tray over the processors: 4; Rear cage: 0 | 16 drives | 348 W |
| 14 | Two at the back | Front bay: 12; Tray over the processors: 4; Rear cage: 2 | 18 drives | 364 W |
| 15 | Every bay at work | Front bay: 12; Tray over the processors: 4; Rear cage: 2 | 18 drives | 424 W |

Bays by place (12 front, 4 middle, 2 rear), counted once each. Every drive adds the same watts wherever it sits; only the fan speed depends on where.

## Dell's picture beside the drawing

- [Mid tray and rear cage](https://www.dell.com/support/manuals/en-us/poweredge-r740xd/per740xd_ism_pub/inside-the-system?guid=guid-00f928f9-b389-4317-950f-3666b64f69e9&lang=en-us): 18 of the drawing's 27 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_ledger_counts_every_bay_once`, `test_every_drive_adds_the_same_watts_wherever_it_sits`, `test_the_middle_four_raise_the_fans_most_as_the_tour_says`, `test_the_tray_hides_the_processors_in_dells_picture`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** the tray over the processors and the rear cage, in Dell's figure of the machine. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** 8 W a drive and every fan percentage. The bay counts are from memory. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
