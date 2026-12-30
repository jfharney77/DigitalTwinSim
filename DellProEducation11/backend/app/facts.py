"""What the Dell Pro Education 11 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's screw list, put on the block each screw holds: (screws, how many of them stay in their holes).
SCREWS = {
    "base-cover": (9, 9),
    "battery": (5, 4),
    #: 5 for the board and its Type-A bracket, 2 for the Type-C bracket, 1 for the display cable's, 1 for the Wi-Fi card's.
    "board": (9, 0),
    "touchpad": (7, 0),
    "display": (6, 0),
    "speakers": (2, 0),
    "io-board": (2, 0),
    "thermal-plate": (2, 0),
    "camera": (1, 0),
}
ALL_SCREWS = sum(n for n, _ in SCREWS.values())

_KEYS = ("Service manual, removing the keyboard",
         "https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-keyboard?guid=guid-c080bbf6-f0ec-41c0-9987-fcef8b4051e6&lang=en-us")
_LIST = ("Service manual, screw list",
         "https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/screw-list?guid=guid-48628ab5-5d26-4568-a4e4-f8b5a7a737ff&lang=en-us")
_BATTERY = ("Service manual, removing the battery",
            "https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-battery?guid=guid-b223f805-8185-4cba-8072-bcca4fa1af38&lang=en-us")
_BOARD = ("Service manual, removing the system board",
          "https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/removing-the-system-board?guid=guid-fe028b4c-336c-4a0f-865a-ffc1790e8db7&lang=en-us")
_SHEET = ("Dell Pro Education 11 sales sheet, on a shop's site", "https://media2store2.blob.core.windows.net/storage/item_spec/26/266400.pdf")
_SHOP = ("Dell Pro Education 11, Dell shop", "https://www.dell.com/en-us/shop/laptop-computers/spd/dellproeducation11pe11260")
_GOOGLE = ("Google, Chromebook repair best practices guide", "https://services.google.com/fh/files/misc/chromebook_repair_best_practices_guide.pdf")

FACTS = [
    from_dell("The keyboard: take off the base cover, unplug its cable, turn the laptop over, open the lid flat, pry the keyboard from its latches and lift it out. No screw is named. "
              "It needs a scribe, a thin pointed tool.", *_KEYS, "2026-12-30"),
    from_dell("The same manual puts the keyboard, touchpad and system board under \"Field Replaceable Units\", the parts for a technician, and the base cover, battery, drive, speaker and "
              "audio board under \"Customer Replaceable Units\".", *_KEYS, "2026-12-30"),
    from_dell(f"The full screw list, {ALL_SCREWS} in all. The nine of the base cover and four of the battery's five are captive: they turn loose and stay in their holes.", *_LIST, "2026-12-30"),
    from_dell("The battery comes out after the base cover: four captive screws and one loose one.", *_BATTERY, "2026-12-30"),
    from_dell("The system board comes out after the base cover and the battery: nine more screws, none marked captive.", *_BOARD, "2026-12-30"),
    from_other("\"Screwless top-mount keyboard\", \"tamper and spill resistant\", and drops of up to 48 inches. The sheet says batteries and keyboards are made for customers to get at.",
               *_SHEET, "2026-12-30"),
    from_dell("$1,001 as a clamshell and $1,050 as a 2-in-1. The basic warranty is by post for 12 months; repair on site costs extra. A stored copy of the page from 2026-12-18.", *_SHOP, "2026-12-30"),
    from_other("Google's repair guide for schools names \"disappearing keys\" beside cracked screens and broken hinge caps.", *_GOOGLE, "2026-12-30"),
    worked_out("9 for the base cover, 5 for the battery and 9 for the system board make 23. A single key is not a part in Dell's manual, so one missing key means a whole keyboard."),
    illustrative("The school, its two broken laptops, and the comparison with a laptop whose keyboard sits under the system board."),
]

#: What was built differently from product_specs/DellProEducation11.md, and why.
CHANGES = [
    "The spec could not open Dell's list of parts a customer may change. The manual's contents show it now: the keyboard is among the technician's parts, although the sales sheet says that "
    "customers can get at it. The twin says both, and the repair club asks Dell first.",
    "The ledger has three rows, not two: screws that are loose and still in their holes, screws taken out, and screws not touched.",
    "A last step was added on what the easy repair costs: a whole keyboard for one key.",
    "The spec's claim that pupils break keyboards most often was left out. The sources read name missing keys as common damage and give no ranking.",
    "The manual read is for the 2-in-1. No manual for the clamshell was found, so its screws are not known to be the same.",
    "Whether Dell sells the keyboard by itself to schools, and for how much, was not found.",
]
