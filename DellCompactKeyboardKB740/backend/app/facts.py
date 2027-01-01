"""What the KB740 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Computers it can be connected to: one by the USB receiver, two by Bluetooth.
DEVICES = 3
#: Its length and depth on the desk.
KEYBOARD_MM = (363.2, 121.5)

#: The morning in the story.
LINES = 30
LINES_EACH = LINES // DEVICES
#: Lines typed on the wrong computer before anybody looks up.
NOTICED_AFTER = 6
MINUTES_PER_LINE = 1

_SHEET = ("Dell Compact Multi-Device Wireless Keyboard KB740 data sheet",
          "https://www.delltechnologies.com/asset/en-ca/products/electronics-and-accessories/technical-support/dell-compact-multi-device-wireless-keyboard-kb740-datasheet.pdf")
_SHOP = ("Dell shop page, Dell Pro Plus Compact Keyboard KB740", "https://www.dell.com/en-us/shop/p/APD/580-AKNM/")
_HELP = ("Dell support, KB740 Usage and Troubleshooting Guide",
         "https://www.dell.com/support/kbdoc/en-gq/000202174/dell-compact-multi-device-wireless-keyboard-kb740-usage-and-troubleshooting-guide")
_MANUAL = ("Dell KB740 user's guide, a copy on a manuals site", "https://www.manualslib.com/manual/2781833/Dell-Kb740.html?page=12")

FACTS = [
    from_dell("Works with three devices, over \"two Bluetooth 5.0 and 2.4GHz wireless connection methods\". 363.2 mm by 121.5 mm on the desk, 506 g without batteries.", *_SHEET, "2026-12-30"),
    from_dell("Sold in the United States as Dell Pro Plus Compact Keyboard, at $49.99. \"Seamlessly switch between 3 devices anytime with the press of a key.\"", *_SHOP, "2026-12-30"),
    from_dell("Up to 36 months on its batteries, by Dell's own way of reckoning. Dell's program on the PC can show the battery and which connection is up.", *_SHEET, "2026-12-30"),
    from_dell("Two AA cells. The connection lights blink white while nothing is connected, stay white when something is, and blink amber when the batteries are low. "
              "Bluetooth is meant for up to 10 m.", *_HELP, "2026-12-30"),
    from_other("The guide speaks of connection-mode lights, one for each connection. The matching one comes on when a connection is chosen, and after pairing it is white "
               "for 3 seconds.", *_MANUAL, "2026-12-30"),
    worked_out("That the light goes out again soon after every change is inferred from those 3 seconds. The pages read do not say how long it stays on when the key is pressed "
               "on an ordinary day."),
    worked_out("363.2 × 121.5 mm is about 441 square centimeters of desk. Three keyboards of this size take 1,324."),
    illustrative("The morning: 30 lines, ten for each computer, six typed before anybody notices, and one minute to put a stray line right. Also the two buyers."),
]

#: What was built differently from product_specs/DellCompactKeyboardKB740.md, and why.
CHANGES = [
    "The spec asked whether the lights show which computer is connected. Dell's guide has a light for each connection, so the keyboard does say it for a moment. The twin "
    "shows three lights that go out again, and the idea is that the eyes are on a screen by then.",
    "The spec was unsure whether it is still sold in the United States. Dell's shop there lists it at $49.99.",
    "The comparison desk with three keyboards is the last step and a bar for desk space. It is not a second drawing, so that the map stays one picture.",
    "How long a change takes before the first letter arrives was not found, so the twin leaves it out.",
]
