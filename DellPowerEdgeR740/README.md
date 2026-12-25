# DellPowerEdgeR740

A twin of the Dell PowerEdge R740. Its one idea: **the boot card is on a riser under the lid, so replacing a boot drive costs a shutdown, an open lid and a second power-on.**

Spec: [`product_specs/DellPowerEdgeR740.md`](../product_specs/DellPowerEdgeR740.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR740        # backend :8141, frontend :5314
```

Trace endpoint: `GET /api/poweron` (18 steps: the twelve every PowerEdge chassis twin shares, then the `service` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `boot-drive-under-the-lid` (`#tour/boot-drive-under-the-lid`); the beat before it, `where-the-system-lives`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | One boot drive fails | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s | 220 W |
| 13 | Shut down to reach it | Shutting down: 240; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 240 s | 15 W |
| 14 | Lid off, card out | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 0; Powering on again: 0 | 600 s | 0 W |
| 15 | New drive in, lid on | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 0 | 840 s | 0 W |
| 16 | The whole power-on again | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 182 | 1,022 s | 235 W |
| 17 | Mirror copied again | Shutting down: 240; Lid off, card out: 360; New drive in, lid on: 240; Powering on again: 182 | 1,022 s | 225 W |

The same four rows as the R750, in seconds with the server off. The last row is this machine's own power-on, summed from the trace, not typed.

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-us/oth-r740/per740_ism_pub/inside-the-system?guid=guid-f95c16ad-8559-4dbe-96aa-f2c61da09fe0&lang=en-us): 23 of the drawing's 25 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_last_row_is_the_machines_own_power_on`, `test_the_ledger_is_the_time_the_trace_spent_off`, `test_the_ledger_never_shrinks_and_every_row_ends_above_zero`, `test_reaching_the_part_is_the_largest_row_as_the_tour_says`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** where the parts are, including that the boot card is not reachable from outside in Dell's figure. `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** the minutes for shutting down, sliding the server out, opening it and changing the drive. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
