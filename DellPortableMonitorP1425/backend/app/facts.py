"""What the P1425 portable monitor twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Watts the screen takes: at most, and in normal use.
SCREEN_MAX_W = 7.0
SCREEN_TYPICAL_W = 5.4
#: Dell's list: a charger of at least this many watts, and the most that goes on to the computer.
PASS_ON = ((90, 65.0), (65, 45.0), (45, 30.0))
#: Any charger under 30 W.
SMALL_CHARGER_W = 30
SMALL_PASS_ON_W = 7.5
#: The most the screen ever sends on.
MOST_PASS_ON_W = 65.0

#: The example laptop and its battery, invented.
LAPTOP_W = 8.0
LAPTOP_WH = 55.0

_GUIDE = ("Dell P1425 User's Guide, a copy on a reseller's site", "https://img.itbox.ua/prod_files/8/U1036058/6552/user_manual_monitor_Dell_P1425_210_BQTB_.pdf")
_SHEET = ("Dell Pro 14 Plus Portable Monitor P1425 data sheet, a copy on a reseller's site",
          "https://dt-shop.sk/media/attachments/dell-pro-14-plus-portable-monitor-p1425-datasheet.pdf")
_SHOP = ("Dell Pro P 14 Portable Monitor (P1425), US shop page", "https://www.dell.com/en-us/shop/monitors/apd/dell-pro-p-14-portable-monitor-p1425/p1425/-")
_OLDER = ("Dell P1424H Monitor Usage and Troubleshooting Guide", "https://www.dell.com/support/kbdoc/en-us/000214598/dell-p1424h-monitor-usage-and-troubleshooting-guide")

FACTS = [
    from_other("Dell's guide on what passes through the screen: from a charger of 90 W or above up to 65 W, from 65 W up to 45 W, from 45 W up to 30 W, from less than "
               "30 W up to 7.5 W. Nothing is said about sizes in between.", *_GUIDE, "2026-12-29"),
    from_other("Without a charger the computer has to supply 7.0 W (5 V, 1.4 A). A computer that needs 90 W or more should have its charger plugged into itself. When the "
               "charger is pulled out of the screen, the screen goes blank. The two ports carry no USB data.", *_GUIDE, "2026-12-29"),
    from_other("0.62 kg with its stand and cables. 1920 x 1200 at 60 Hz, 400 nits. In the box: the monitor and one 1 m USB-C cable, and no charger. Three years of "
               "exchange service.", *_SHEET, "2026-12-29"),
    from_dell("$259.99. 5.4 W in use, 7 W at most, 0.3 W asleep. Two USB-C ports, each passing on up to 65 W. (Seen in a stored copy of 2026-12-25.)", *_SHOP, "2026-12-29"),
    from_dell("The older P1424H also passes on up to 65 W. Its page gives no figures for smaller chargers.", *_OLDER, "2026-12-29"),
    worked_out("\"Not passed on\" is the charger's rating less what the screen takes at most and less what Dell's list lets through. It is not heat. The charger is "
               "simply never asked for it."),
    worked_out("With the charger in the laptop, the laptop gets the rating less the 7 W that it hands to the screen."),
    illustrative("A laptop that uses 8 W and has a 55 Wh battery, a 20 W phone charger, the journey and the two customers."),
]

#: What was built differently from product_specs/DellPortableMonitorP1425.md, and why.
CHANGES = [
    "The spec's buyer needs 130 W because Dell's guide was thought to name that figure. The guide says 90 W or above, so the buyer and the text use 90.",
    "The laptop battery is shown with the laptop's own 8 W as well as the screen's 7, so on the train it gives 15 W and not 7.",
    "Chargers between 30 and 45 W and between 65 and 90 W are not in Dell's list. The what-if panel does not offer them.",
    "Dell's support page lists a guide for the monitor under its present name, but the file could not be read, so the figures are from the 2025 guide for the same model number.",
    "No picture address was found, so there is no comparison with Dell's own drawing.",
]
