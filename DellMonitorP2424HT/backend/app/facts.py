"""What the P2424HT touch monitor twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Taps on the glass on every step. Invented.
TAPS = 20
#: Fingers at once, by system; a system that isn't here feels nothing.
FINGERS = {"windows": 10, "mac": 10, "linux": 3}
CHARGE_W = 90

_GUIDE = ("User's guide of the Dell P2424HT, at a distributor", "https://inquirecontent2.ingrammicro.com/User-Manual/1077935271.pdf")
_KB = ("Dell support, Touch function does not work on the P2424HT", "https://www.dell.com/support/kbdoc/en-ie/000225948/touch-function-does-not-work-on-dell-p2424ht?lang=en")
_USAGE = ("Dell support, P2424HT usage and troubleshooting guide", "https://www.dell.com/support/kbdoc/en-us/000217453/dell-p2424ht-monitor-usage-and-troubleshooting-guide")
_SHEET = ("Dell data sheet of the P2424HT, in Spanish", "https://delltechnologies.com/asset/es-es/products/electronics-and-accessories/technical-support/dell-24-touch-usb-c-hub-monitor-p2424ht-datasheet.pdf.external")
_US = ("Dell US shop, P2424HT", "https://www.dell.com/en-us/shop/p/APD/210-BHSF/")
_AU = ("Dell Australia shop, P2424HT", "https://www.dell.com/en-au/shop/dell-pro-24-plus-touch-usb-c-hub-monitor-p2424ht/apd/210-bjjp/monitors-monitor-accessories")
_PCW = ("PCWorld, review of the Dell P2424HT", "https://www.pcworld.com/article/2063582/dell-p2424ht-review.html")

FACTS = [
    from_other("\"The touch input only works if a data cable is connected from the monitor's upstream USB-C port\" to the computer.", *_GUIDE, "2026-12-30"),
    from_dell("Three ways that work: one USB-C cable, or DisplayPort and a USB cable, or HDMI and a USB cable.", *_KB, "2026-12-30"),
    from_other("The USB-C port has to be connected for touch, and it doesn't have to be the one that shows the picture.", *_PCW, "2026-12-30"),
    from_dell("One port leads out to a computer, a USB-C one. It takes in a picture, carries the data and charges with up to 90 W. The panel has 1920 x 1080 pixels.", *_USAGE, "2026-12-30"),
    from_dell("Both USB cables are in the box, USB-C to USB-C and USB-C to USB-A, and a DisplayPort cable. The list has no HDMI cable. The stand tilts the screen back by up to 60 degrees.", *_SHEET, "2026-12-30"),
    from_other("When HDMI or DisplayPort is showing and a laptop is plugged in by USB-C, the monitor asks what the USB-C connection is for. One answer is \"Only charge device\". The guide doesn't say what that does to touch.", *_GUIDE, "2026-12-30"),
    from_other("Ten fingers at once with Windows and macOS, three with Linux. iPadOS, iOS and Android are not supported.", *_GUIDE, "2026-12-30"),
    from_other("macOS needs an extra driver for more than one finger.", *_GUIDE, "2026-12-28"),
    from_other("The USB sockets and the network socket of the monitor work only through the same USB-C port.", *_GUIDE, "2026-12-30"),
    from_dell("In the United States $449.99 and \"currently unavailable\", on a page stored on 2026-12-22. The page for Canada says the same.", *_US, "2026-12-30"),
    from_dell("In Australia it could be put in the basket for AU$534.60, on a page stored on 2026-12-28.", *_AU, "2026-12-30"),
    worked_out("With a PC on HDMI and a laptop on the USB-C port, the taps go to the laptop. This follows from the one port that leads out. No page describes it and nobody has tried it for this twin."),
    illustrative("The twenty taps, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellMonitorP2424HT.md, and why.
CHANGES = [
    "The spec has step 2 make the claim. Its own question is about step 4, where a tap reaches the other computer, so the signature beat is there.",
    "Step 4 is still worked out and not read. A review now supports half of it: the port that carries touch doesn't have to be the one that shows the picture. The twin says that nobody has tried it with two computers.",
    "The monitor is unavailable in the United States and Canada and was on sale in Australia. Dell doesn't call it discontinued. A shop in New Zealand does.",
]
