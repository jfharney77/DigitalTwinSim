"""What the DA326 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The most the hub passes on to a laptop, in watts.
MOST_ON = 100
#: What is missing at the laptop with a 100 W charger: 100 less 85.
KEEPS = 15
#: One laptop's needs, from its own guide: best with 65, slower under 60, nothing under 27.
WANTS, FULL_SPEED, LEAST = 65, 60, 27

_SHOP = ("Dell Pro 7-in-1 USB-C Travel Hub DA326, shop page",
         "https://www.dell.com/en-us/shop/cables-adapters/apd/dell-pro-7-in-1-usb-c-travel-hub-da326/50c79/-")
_SHEET = ("Dell DA326 data sheet, at a dealer",
          "https://www.oktabit.gr/media/products/pdf/209-50-DESDA326/dell-pro-7-in-1-usb-c-travel-hub-da326-datasheet.pdf")
_OLDER = ("Dell, DA310 Usage and Troubleshooting Guide", "https://www.dell.com/support/kbdoc/en-us/000198817")
_LAPTOP = ("Dell Pro 7 14 2-in-1, Setup and Specifications, copy on a price site",
           "https://gzhls.at/blob/ldb/2/4/a/b/16437070074cefe47e42a25c89c6d2a9dc71.pdf")

FACTS = [
    from_dell("\"Up to 100W based on 130W power input (Dell-on-Dell), up to 85W based on 100W power input (for non-Dell).\" Seven ports: HDMI 2.1, DisplayPort 1.4, 2.5 Gb/s network, USB-A at 5 and at "
              "10 Gb/s, and two USB-C, one of which takes the charger. 2.80 inches across, 3.30 ounces, $109.99 on the copy of the page stored on 2026-12-14.", *_SHOP, "2026-12-30"),
    from_other("Dell's data sheet: the hub \"rebalances power based on real-time device consumption\" and warns before an overload. The 85 W are \"for non-Dell devices\". One 6K screen or two 4K "
               "screens.", *_SHEET, "2026-12-30"),
    from_dell("Of the hub before this one, the DA310, Dell writes that it \"reserves 15 W, so your computer gets 15 W less from the power source\", that this \"can cause the slow charging message to "
              "appear\", and that it is better to connect the charger straight to the computer.", *_OLDER, "2026-12-30"),
    from_other("A Dell Pro 7 14 2-in-1 wants a 65 W charger, charges more slowly below 60 W, and needs at least 27 W. \"A warning message may appear\" about the weaker charger.", *_LAPTOP, "2026-12-30"),
    worked_out("100 less 85 is 15. 130 less 100 is 30, and 15 of that is taken to be more than the hub passes on, not more than it keeps."),
    worked_out("Inferred, and not Dell's: that the hub keeps the same 15 W of a smaller charger. 65 less 15 is 50, which is under this laptop's 60. Dell gives no figure for a charger below 100 W."),
    worked_out("Dell's figures say \"up to\", so 85 W is the most, and 15 W the least that is held back. With hungry devices in the sockets the laptop may get less. Dell gives no figure for that."),
    illustrative("The sizes of charger in the panel, 45, 65, 90 and 100 W, and the assumption that a charger without the hub offers the laptop its whole rating."),
    illustrative("The trip, the things that are plugged in, the laptops in the panel that need 45 or 90 W, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellProTravelHubDA326.md, and why.
CHANGES = [
    "Dell's data sheet says that this hub rebalances power by what the devices use. The spec had a fixed share that never moves. The page now says that 15 W is the least it keeps, because Dell's figures are "
    "\"up to\", and that the laptop may get less when the sockets are busy.",
    "The 50 W with a 65 W charger are still inferred, on every step and answer that shows them. A Dell article on the older DA310 says that it reserves 15 W and passes on 15 W less, which supports it.",
    "The spec says that no message tells what is wrong. The laptop's guide says that a message about a weak charger may appear. The page says that the message is about the charger and not the hub.",
    "Whether the 85 W are for another make of charger or of laptop is not clear. The shop page and the data sheet put it differently, and the page says so.",
    "In the third step nothing else is plugged in, so that the question of the tour is answered by the picture.",
    "No picture of the hub is compared, because no steady address of one was found.",
]
