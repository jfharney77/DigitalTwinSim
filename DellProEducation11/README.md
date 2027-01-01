# DellProEducation11

A twin of Dell Pro Education 11. Its one idea: **A school laptop whose keyboard comes out through the top: nine screws that stay in their holes and one cable, where the mainboard takes 23. One missing key is still a whole keyboard, and Dell's manual lists it as a technician's part.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellProEducation11.md`](../product_specs/DellProEducation11.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellProEducation11        # backend :8228, frontend :5401
```

Trace endpoint: `GET /api/open` (8 steps, the last 6 of them the act, `open`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `out-through-the-top` (`#tour/out-through-the-top`); the beat before it, `cover-off`, carries the question.

## The act

What happens to the screws, in screws. The rows add to the last column on every step.

| Step | Label | Loosened, still in their holes | Taken out | Not touched | Screws in the laptop |
|---|---|---|---|---|---|
| 2 | A third of the keys are gone | 0 | 0 | 43 | 43 |
| 3 | The bottom cover comes off | 9 | 0 | 34 | 43 |
| 4 | The keyboard lifts out through the top | 9 | 0 | 34 | 43 |
| 5 | Another laptop, and its battery | 13 | 1 | 29 | 43 |
| 6 | The main board is at the other end | 13 | 10 | 20 | 43 |
| 7 | One key costs a whole keyboard | 9 | 0 | 34 | 43 |

Under the map the reader sets "Part to change" (4 choices) and "Laptops" (5 choices). The page looks up one of 20 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **All parts:** 10 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/major-components-of-dell-pro-education-11-pe11260-2-in-1?guid=guid-27d9f07c-1aed-4e69-827f-80ba449cf856&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-edu-11-pe11260-2in1-service-manual/images/GUID-80D86750-38AC-4E98-8C6D-6D8D43546FD1-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- The keyboard: take off the base cover, unplug its cable, turn the laptop over, open the lid flat, pry the keyboard from its latches and lift it out. No screw is named. It needs a scribe, a thin pointed tool. [Service manual, removing the keyboard](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-keyboard?guid=guid-c080bbf6-f0ec-41c0-9987-fcef8b4051e6&lang=en-us), read 2026-12-30.
- The same manual puts the keyboard, touchpad and system board under "Field Replaceable Units", the parts for a technician, and the base cover, battery, drive, speaker and audio board under "Customer Replaceable Units". [Service manual, removing the keyboard](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-keyboard?guid=guid-c080bbf6-f0ec-41c0-9987-fcef8b4051e6&lang=en-us), read 2026-12-30.
- The full screw list, 43 in all. The nine of the base cover and four of the battery's five are captive: they turn loose and stay in their holes. [Service manual, screw list](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/screw-list?guid=guid-48628ab5-5d26-4568-a4e4-f8b5a7a737ff&lang=en-us), read 2026-12-30.
- The battery comes out after the base cover: four captive screws and one loose one. [Service manual, removing the battery](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-battery?guid=guid-b223f805-8185-4cba-8072-bcca4fa1af38&lang=en-us), read 2026-12-30.
- The system board comes out after the base cover and the battery: nine more screws, none marked captive. [Service manual, removing the system board](https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-system-board?guid=guid-fe028b4c-336c-4a0f-865a-ffc1790e8db7&lang=en-us), read 2026-12-30.
- $1,001 as a clamshell and $1,050 as a 2-in-1. The basic warranty is by post for 12 months; repair on site costs extra. A stored copy of the page from 2026-12-18. [Dell Pro Education 11, Dell shop](https://www.dell.com/en-us/shop/laptop-computers/spd/dellproeducation11pe11260), read 2026-12-30.

**Read elsewhere**

- "Screwless top-mount keyboard", "tamper and spill resistant", and drops of up to 48 inches. The sheet says batteries and keyboards are made for customers to get at. [Dell Pro Education 11 sales sheet, on a shop's site](https://media2store2.blob.core.windows.net/storage/item_spec/26/266400.pdf), read 2026-12-30.
- Google's repair guide for schools names "disappearing keys" beside cracked screens and broken hinge caps. [Google, Chromebook repair best practices guide](https://services.google.com/fh/files/misc/chromebook_repair_best_practices_guide.pdf), read 2026-12-30.

**Worked out from those**

- 9 for the base cover, 5 for the battery and 9 for the system board make 23. A single key is not a part in Dell's manual, so one missing key means a whole keyboard.

**Chosen for this example**

- The school, its two broken laptops, and the comparison with a laptop whose keyboard sits under the system board.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec could not open Dell's list of parts a customer may change. The manual's contents show it now: the keyboard is among the technician's parts, although the sales sheet says that customers can get at it. The twin says both, and the repair club asks Dell first.
- The ledger has three rows, not two: screws that are loose and still in their holes, screws taken out, and screws not touched.
- A last step was added on what the easy repair costs: a whole keyboard for one key.
- The spec's claim that pupils break keyboards most often was left out. The sources read name missing keys as common damage and give no ranking.
- The manual read is for the 2-in-1. No manual for the clamshell was found, so its screws are not known to be the same.
- Whether Dell sells the keyboard by itself to schools, and for how much, was not found.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the screws are dells list and none is ever lost
- lifting the keyboard out turns no further screw
- the main board takes 23 and leaves ten loose
- the battery comes out before the main board
- a captive screw never leaves its hole
- the use case figures

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
