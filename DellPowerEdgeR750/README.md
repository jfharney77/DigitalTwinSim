# DellPowerEdgeR750

A twin of the Dell PowerEdge R750. Its one idea: **the boot drives are in a card that slides out of the back, so replacing one costs no time off.**

Spec: [`product_specs/DellPowerEdgeR750.md`](../product_specs/DellPowerEdgeR750.md). How it was built: [`.claude/skills/dell-digital-twin/SKILL.md`](../.claude/skills/dell-digital-twin/SKILL.md).

## Start it

```bash
scripts/dev.sh DellPowerEdgeR750        # backend :8140, frontend :5313
```

Trace endpoint: `GET /api/poweron` (16 steps: the twelve every PowerEdge chassis twin shares, then the `service` act). Also `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`, all with `?level=1..5`. The tour's signature step is `boot-drive-out-the-back` (`#tour/boot-drive-out-the-back`); the beat before it, `where-the-system-lives`, carries the question.

## The act

| Step | Label | Ledger | Total | Power |
|---|---|---|---|---|
| 12 | One boot drive fails | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s | 240 W |
| 13 | Out through the back | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s | 240 W |
| 14 | New drive in | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s | 240 W |
| 15 | Mirror copied again | Shutting down: 0; Lid off, card out: 0; New drive in, lid on: 0; Powering on again: 0 | 0 s | 245 W |

Four rows of time with the server off: shut down, open and reach the part, swap it, start again. On this machine all four are zero. The R740 keeps the same four rows and they are not zero; `twinkit/tests/test_poweredge.py` holds the pair together.

## Dell's picture beside the drawing

- [Inside the system](https://www.dell.com/support/manuals/en-us/poweredge-r750/per750_ism_pub/inside-the-system?guid=guid-86215914-c63d-48ee-9978-9eb22ee2149c&lang=en-us): 19 of the drawing's 26 parts are outlined and paired.

The picture is Dell's. It is loaded from `dl.dell.com` each time the page opens and is not in this repo (`docs/IMAGE_PIPELINE.md`, "Live pictures"). If it cannot be reached the page says so and shows the drawing alone. Outlines were traced by eye, so an edge can be a few pixels out.

## Invariants (pytest)

- `backend/tests/test_idea.py`: `test_the_host_is_never_off_during_the_repair`, `test_the_repair_is_done_at_the_boot_card_and_no_part_under_the_lid_is_touched`, `test_the_boot_bay_reaches_the_rear_wall_in_dells_picture`.
- `test_engine.py`: the shared power-on, then the act; memory training is the longest step of the power-on; every ledger adds to its total; deterministic; pure.
- `test_anatomy.py`: no two blocks overlap; the picture is on an allowed host, credited and linked; every outline is a real part, inside the picture, once.
- `test_tour.py`, `test_catalog.py`, `test_leveling.py`, `test_golden.py`: as in every narrative twin.

The checks are in `twinkit/poweredge_checks.py`, and `twinkit/tests/test_poweredge.py` breaks each of them on purpose.

## Sourced, from memory, illustrative

- **Read from Dell on 2026-12-25:** that the boot card is labelled at the rear of the machine (callout names are quoted in the picture list). `sources.json` says how each page was read.
- **From memory, not opened again:** processor, memory, drive, slot and power-supply limits; years and generation. Check them against Dell's current spec sheet before quoting one.
- **Illustrative:** how long the swap takes and the replacement scene. That a BOSS-S2 can be replaced with the system running is from memory of Dell's documentation. All watts, fan percentages and seconds of the shared power-on are typical values; memory training really varies with the modules fitted.
