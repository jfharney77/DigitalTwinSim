# Dell Pro 14 (PC14250): holds its USB-C ports on with screws, so a broken port costs a small part and not a mainboard, and the mainboard still has to come out to reach it

- **Twin:** [`DellPro14/`](../DellPro14/README.md) · **Family:** client · **Status:** built 2026-12-29. Where the twin differs from this page, its README says so.
- **Nearest twin:** `DellProPrecision5`, where the memory lifts out and the mainboard stays where it is. Here the mainboard comes out, and then goes back in.

## The idea

A laptop charges, docks and drives its screens through the same two sockets, thousands of times. On most laptops those sockets are soldered to the mainboard, so one loose port ends a working board. On the Dell Pro 14 they are on a small module held by screws. The saving is the board. The work is not saved: the module is on the underside of the mainboard, so a technician undoes 31 screws to get the board out and three more to free the module.

## What is known

"Summarised" means the page was read on 2026-12-27 through a tool that summarises it, in some cases from a stored copy. All manual pages are from the [PC14250 owner's manual](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/major-components-of-dell-pro-14-pc14250?guid=guid-d8923b1b-17a3-4f3c-afa1-8bb58d464e96&lang=en-us).

| Fact | How it is known |
|---|---|
| "USB Type-C module" is one of 19 listed parts, separate from the system board and the I/O board | read from Dell, summarised (major components) |
| It sits on the bottom side of the system board, held by three M2x5 screws; the board must come out first | read from Dell, summarised ([removing the module](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-usb-type-c-module?guid=guid-4fa72d5b-d0b8-4700-bdbc-1fd71754c93e&lang=en-us)) |
| Two more M2x5 screws hold it from the top side | read from Dell, summarised ([removing the system board, Core Ultra 200U](https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-system-board-for-computers-shipped-with-intel-core-ultra-200u-series?guid=guid-1fd5ac26-5c54-4c1a-a0ba-af2b7435f768&lang=en-us)) |
| The job is "intended for authorized service technicians only" | read from Dell, summarised (removing the module) |
| Removing the battery resets the BIOS settings | read from Dell, summarised (removing the battery) |
| The board can come out with the heat sink still on it | read from Dell, summarised (removing the module) |
| "World's first commercial PC built with modular USB-C ports that is 4 times more durable"; Dell's internal analysis, November 2024 | read from Dell, summarised ([data sheet](https://broadband.masstech.org/sites/default/files/2025-09/Dell%20Pro%20-%2014%20Laptops%20datasheet.pdf), a copy on a state agency's site) |
| One Thunderbolt 4 port and one 10 Gb/s USB-C port, both on the left, both with Power Delivery; there is a separate power socket too | read from Dell, summarised (left view, data sheet) |
| On sale in the US from $1,343 | read from Dell, summarised ([shop page](https://www.dell.com/en-us/shop/laptop-computers/spd/dellpro14laptoppc14250), stored copy of 2026-12-27, which also showed "Sold Out" beside one button) |
| Both ports are on the one module | to check with Dell before building |

**The screws, page by page:** base cover 9, battery 5, memory 0 (clips), SSD 1, wireless card 1, fan 2, heat sink 4, display 4, system board 5, USB-C module 3. That is 34. The system board page lists seven, and two of those are the left hinge's, already out with the display, so they are counted once. Screws that only loosen (the base cover's nine, the heat sink's four, four of the battery's) are counted like the rest.

## The picture

- **Major components:** the page above. An exploded view with 19 numbered parts. Its picture address was cut short in the reading, so take it from the page.
- **The module coming off the board:** on the removal page, [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-14-pc14250-owners-manual/images/GUID-C1CCC403-E051-4B14-A18F-DC1660F2F4F8-low.jpg).
- **The board in place:** on the system board page, [the picture](https://dl.dell.com/content/guides/public/Html/dell-pro-14-pc14250-owners-manual/images/GUID-7DF9BF52-350B-4BEB-AFD5-152674B3CEA1-low.jpg).

The addresses come from Dell's pages; the pictures were not looked at. An exploded view has no front edge, so set `front` to `angled`, or trace the board figure instead. Show them live from Dell (skill, step 8). Do not copy them.

## The map

From the bottom of the laptop inward, as the technician meets it: base cover, battery, memory, SSD, wireless card, fan, heat sink, display hinges, **system board**, **USB-C module on its underside**, I/O board, keyboard and palm rest. The parts in bold carry the idea.

## The trace

After its own start-up, a phase named `repair`. **Ledger:** screws out and screws still in. The total is 34. Beside it, parts that will be thrown away.

| Step | What happens | Out / still in | Thrown away |
|---|---|---|---|
| 1 | One of the two ports no longer grips the cable. The laptop charges on the other one until its visit | 0 / 34 | none |
| 2 | Base cover and battery off | 14 / 20 | none |
| 3 | SSD, wireless card, fan, heat sink, display | 26 / 8 | none |
| 4 | System board out. A soldered port would stop here, with the board in the bin | 31 / 3 | none |
| 5 | Board turned over, three screws, module off | 34 / 0 | one module |
| 6 | The same job with the heat sink left on the board, as Dell suggests | 30 / 0 | one module |

Step 5 makes the claim: three screws more than a board swap, and the board is kept. The price is steps 2 to 4, which are the same either way, a technician, and BIOS settings to put back. In step 6 the total is 30, because four screws never come out.

## Components, builds and tour

- **Categories:** ports, processors, memory, storage, battery, display, smart card reader, wireless, chargers, service.
- **Builds:** A company with 4,000 laptops at shared desks, where docking cables go in and out all day and ports are a common repair. A person with one laptop out of warranty, who should use the separate power socket and leave the USB-C ports for the dock.
- **Signature step:** `three-screws-more-and-the-board-stays`
- **Question:** The USB-C port on this laptop is broken. What comes out before the module can be changed? A: only the base cover. B: the base cover and the battery. C: almost everything, the mainboard included. Answer: C.

## Tests that only this twin has

- Out plus still in is 34 on every step but the last, and 30 on the last, both computed from the per-page list.
- The board is never in the thrown-away list, and the module is there exactly once.
- The module is not removed before the system board is.
- The soldered counterfactual differs by exactly the module's three screws and by the part thrown away.

## Open questions

- Whether one module carries both ports. If there are two, the ledger holds and the parts list changes.
- The system board pages for Core Series and smart card builds were not read for screw counts. The smart card build has its own removal order.
- Dell's prices for the module and for a system board. Without them the page must not claim an amount saved.
- Other 2025 Dell Pro laptops have such modules too. The Dell Pro 14 Plus (DCI-222) has one, with its own order of work. Compare the two pages before claiming that anything here is special to the PC14250.
