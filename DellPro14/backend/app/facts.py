"""What the Dell Pro 14 (PC14250) twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Screws to undo for each part, in the order the job meets them (Dell's screw list).
SCREWS = {
    "base-cover": 9,
    "battery": 5,
    "memory": 0,
    "ssd": 1,
    "wifi": 1,
    "fan": 2,
    "heat-sink": 4,
    "hinges": 4,
    "system-board": 5,
    "usb-module": 3,
}
ALL_SCREWS = sum(SCREWS.values())

_LIST = ("PC14250 owner's manual, Screw list",
         "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/screw-list?guid=guid-cc648b28-fbf9-4a6f-bb11-4c6c2fa3d08a&lang=en-us")
_MODULE = ("PC14250 owner's manual, Removing the USB Type-C module",
           "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-usb-type-c-module?guid=guid-4fa72d5b-d0b8-4700-bdbc-1fd71754c93e&lang=en-us")
_BOARD = ("PC14250 owner's manual, Removing the system board (Core Ultra 200U)",
          "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-system-board-for-computers-shipped-with-intel-core-ultra-200u-series?guid=guid-1fd5ac26-5c54-4c1a-a0ba-af2b7435f768&lang=en-us")
_BATTERY = ("PC14250 owner's manual, Removing the battery",
            "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-battery?guid=guid-bcf5de27-ad1f-4d1f-94fc-d37d65554c8c&lang=en-us")
_WHO = ("PC14250 owner's manual, Customer and field replaceable units",
        "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/customer-replaceable-units-crus-and-field-replaceable-units-frus-list?guid=guid-7ff0baa7-ddd7-4e80-95e0-78179727a1d2&lang=en-us")
_BROCHURE = ("Dell Pro 14 and 16 laptop brochure",
             "https://www.delltechnologies.com/asset/en-in/products/laptops-and-2-in-1s/technical-support/dell-pro-14-16-laptop-product-brochure.pdf")
_SHOP = ("Dell Pro 14 Laptop, US shop page", "https://www.dell.com/en-us/shop/cty/spd/dellpro14laptoppc14250")

FACTS = [
    from_dell("Screws, part by part: base cover 9, battery 5, SSD 1, wireless card 1, fan 2, heat sink 4, display hinges 4, system board 7, USB Type-C module 3. "
              "The memory is held by clips.", *_LIST, "2026-12-29"),
    from_dell("\"Turn the system board over and remove the three screws (M2x5) that secure the USB Type-C module to the bottom side of the system board.\" All the "
              "other parts, the system board included, come out first. The board can be lifted out with its heat sink still attached.", *_MODULE, "2026-12-29"),
    from_dell("Seven screws are listed for the system board: two at the left hinge, two that hold the module from the top side, and three that hold the board.",
              *_BOARD, "2026-12-29"),
    from_dell("Taking the battery out resets the BIOS settings, so Dell says to write them down first.", *_BATTERY, "2026-12-29"),
    from_dell("The USB Type-C module, the system board and the heat sink are for an authorized technician. The base cover, battery, memory, SSD, wireless card and fan "
              "may be changed by the owner.", *_WHO, "2026-12-29"),
    from_dell("The new USB-C port \"is a screwed-on connection for easier repairs and improved durability\", and Dell's own tests call it 4 times more durable than "
              "a soldered one. There are two USB-C ports, both able to charge the laptop, and a separate 4.5 mm round power socket.", *_BROCHURE, "2026-12-29"),
    from_dell("Sold in the US from $1,143. The same page showed \"Sold Out\" near one of its buttons.", *_SHOP, "2026-12-29"),
    worked_out("34 screws in all. The two at the left hinge are already out with the display, so they are counted once and the system board counts five. Screws "
               "that only loosen and stay in their part are counted like the rest."),
    worked_out("The comparison with ports soldered to the board uses this laptop's own board: the same 31 screws, and then the board is what gets changed."),
    illustrative("The worn port, the dates and the two customers."),
]

#: What was built differently from product_specs/DellPro14.md, and why.
CHANGES = [
    "The spec asked whether one module carries both USB-C ports. Dell's drawing of the module shows one part with both openings, so the map draws one module with two ports.",
    "The spec's ledger falls to 30 screws in the last step. The twin keeps 34 and shows the heat sink's four as still in, which is what happens to them.",
    "The price is Dell's $1,143 of 2026-12-29. The spec had $1,343, which the page now gives as the estimated value.",
    "The durability claim is cited from a brochure on Dell's own site and not from the copy on a state agency's site.",
    "Dell's prices for the module and for a system board were not found, so the twin claims no amount saved.",
    "The screw counts are for boards with Core Ultra 200U. The Core Series and smart card builds have removal pages of their own that were not read.",
]
