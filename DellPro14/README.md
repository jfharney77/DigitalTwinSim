# DellPro14

A twin of Dell's Dell Pro 14 (PC14250). Its one idea: **A laptop whose USB-C ports are on a small module held by three screws: a worn port costs the module and not the system board, and the board still has to come out to reach it, 34 screws in all.**

<!-- Written by scripts/idea_twins.py from backend/app/. Edit those files, then run it. -->

Spec: [`product_specs/DellPro14.md`](../product_specs/DellPro14.md). Shared parts: `twinkit/oneidea.py` for the data, `IdeaTwin` in `packages/twin-ui` for the page.

## Start it

```bash
scripts/dev.sh DellPro14        # backend :8207, frontend :5380
```

Trace endpoint: `GET /api/repair` (8 steps, the last 6 of them the act, `repair`). Also `/api/anatomy`, `/api/catalog`, `/api/usecases` and `/api/tour`, all with `?level=1..5`. The tour's signature step is `three-screws-more-and-the-board-stays` (`#tour/three-screws-more-and-the-board-stays`); the beat before it, `cover-and-battery`, carries the question.

## The act

The screws between the cover and the module, in screws. The rows add to the last column on every step.

| Step | Label | Undone | Still in | All 34 |
|---|---|---|---|---|
| 2 | One port no longer grips | 0 | 34 | 34 |
| 3 | Cover and battery off | 14 | 20 | 34 |
| 4 | Five small parts and the screen | 26 | 8 | 34 |
| 5 | The board comes out | 31 | 3 | 34 |
| 6 | Three more screws, and the board stays | 34 | 0 | 34 |
| 7 | A shorter way, and what it still costs | 30 | 4 | 34 |

Under the map the reader sets "What is broken" (7 choices) and "How the ports are fixed" (2 choices) and "Heat sink, when the board comes out" (2 choices). The page looks up one of 28 answers the engine worked out beforehand.

## Dell's pictures beside the drawing

- **The module comes off:** 3 outlined parts. [Dell's page](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-usb-type-c-module?guid=guid-4fa72d5b-d0b8-4700-bdbc-1fd71754c93e&lang=en-us), [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-14-pc14250-owners-manual/images/GUID-C1CCC403-E051-4B14-A18F-DC1660F2F4F8-low.jpg).

The pictures are Dell's. They are loaded from `dl.dell.com` each time the page opens and are not in this repo. Outlines were traced by eye, so an edge can be a few pixels out.

## Where the numbers come from

**Read on Dell's pages**

- Screws, part by part: base cover 9, battery 5, SSD 1, wireless card 1, fan 2, heat sink 4, display hinges 4, system board 7, USB Type-C module 3. The memory is held by clips. [PC14250 owner's manual, Screw list](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/screw-list?guid=guid-cc648b28-fbf9-4a6f-bb11-4c6c2fa3d08a&lang=en-us), read 2026-12-29.
- "Turn the system board over and remove the three screws (M2x5) that secure the USB Type-C module to the bottom side of the system board." All the other parts, the system board included, come out first. The board can be lifted out with its heat sink still attached. [PC14250 owner's manual, Removing the USB Type-C module](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-usb-type-c-module?guid=guid-4fa72d5b-d0b8-4700-bdbc-1fd71754c93e&lang=en-us), read 2026-12-29.
- Seven screws are listed for the system board: two at the left hinge, two that hold the module from the top side, and three that hold the board. [PC14250 owner's manual, Removing the system board (Core Ultra 200U)](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-system-board-for-computers-shipped-with-intel-core-ultra-200u-series?guid=guid-1fd5ac26-5c54-4c1a-a0ba-af2b7435f768&lang=en-us), read 2026-12-29.
- Taking the battery out resets the BIOS settings, so Dell says to write them down first. [PC14250 owner's manual, Removing the battery](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-battery?guid=guid-bcf5de27-ad1f-4d1f-94fc-d37d65554c8c&lang=en-us), read 2026-12-29.
- The USB Type-C module, the system board and the heat sink are for an authorized technician. The base cover, battery, memory, SSD, wireless card and fan may be changed by the owner. [PC14250 owner's manual, Customer and field replaceable units](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/customer-replaceable-units-crus-and-field-replaceable-units-frus-list?guid=guid-7ff0baa7-ddd7-4e80-95e0-78179727a1d2&lang=en-us), read 2026-12-29.
- The new USB-C port "is a screwed-on connection for easier repairs and improved durability", and Dell's own tests call it 4 times more durable than a soldered one. There are two USB-C ports, both able to charge the laptop, and a separate 4.5 mm round power socket. [Dell Pro 14 and 16 laptop brochure](https://www.delltechnologies.com/asset/en-in/products/laptops-and-2-in-1s/technical-support/dell-pro-14-16-laptop-product-brochure.pdf), read 2026-12-29.
- Sold in the US from $1,143. The same page showed "Sold Out" near one of its buttons. [Dell Pro 14 Laptop, US shop page](https://www.dell.com/en-us/shop/cty/spd/dellpro14laptoppc14250), read 2026-12-29.

**Worked out from those**

- 34 screws in all. The two at the left hinge are already out with the display, so they are counted once and the system board counts five. Screws that only loosen and stay in their part are counted like the rest.
- The comparison with ports soldered to the board uses this laptop's own board: the same 31 screws, and then the board is what gets changed.

**Chosen for this example**

- The worn port, the dates and the two customers.

Pages were read through a tool that sums them up, so check a figure on the page itself before quoting it.

## What differs from the spec

- The spec asked whether one module carries both USB-C ports. Dell's drawing of the module shows one part with both openings, so the map draws one module with two ports.
- The spec's ledger falls to 30 screws in the last step. The twin keeps 34 and shows the heat sink's four as still in, which is what happens to them.
- The price is Dell's $1,143 of 2026-12-29. The spec had $1,343, which the page now gives as the estimated value.
- The durability claim is cited from a brochure on Dell's own site and not from the copy on a state agency's site.
- Dell's prices for the module and for a system board were not found, so the twin claims no amount saved.
- The screw counts are for boards with Core Ultra 200U. The Core Series and smart card builds have removal pages of their own that were not read.

## Invariants (pytest)

`backend/tests/test_idea.py`, this twin's own:

- the screws add to 34 on every step
- the short cut leaves exactly the heat sinks screws
- the board is never thrown away and the module is
- the module comes after the board and everything else
- solder differs by three screws and by what is replaced
- the ports are the deepest repair

The other suites hold what every one-idea twin shares (`twinkit/oneidea_checks.py`): the ledger closes on every step, labels fit their blocks, every line has room, the what-if answers differ, and the tour asks before it shows.
