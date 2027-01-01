"""What the USB PowerShare twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example: a laptop's battery, a phone's battery, and what is lost between the two.
LAPTOP_WH = 54
PHONE_WH = 15
#: Of every six parts that leave the laptop, one turns to warmth on the way.
LOST_PART = 6
#: The two lines that Dell's article names: the share of the battery that is kept back.
QUARTER, HALF = 0.25, 0.5
#: What the laptop is doing, and whether the marked socket gives power in that state on battery and on the charger.
GIVES = {"asleep": (True, True), "hibernating": (False, True), "shut down": (False, True)}

_ARTICLE = ("Dell article 000156341, What is the USB PowerShare feature on Dell laptops",
            "https://www.dell.com/support/kbdoc/en-us/000156341/what-is-powershare")
_MANUAL = ("Dell P139G service manual, page 101, on ManualsLib", "https://www.manualslib.com/manual/3203247/Dell-P139g.html?page=101")
_THREAD = ("Dell Community, Precision 7560 USB charging devices if powered off",
           "https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-7560-usb-charging-devices-if-powered-off/647fa41ff4ccf8a8dea3851c")

FACTS = [
    from_dell("Only USB ports with a lightning bolt or a battery printed beside them can do it.", *_ARTICLE, "2027-01-01"),
    from_dell("In the BIOS you choose how much of the battery may be shared. Set to 25%, a device can charge until the laptop's battery is down to 25%.", *_ARTICLE, "2027-01-01"),
    from_dell("\"The laptop may allow the battery to discharge down to 50% before the PowerShare feature is disabled.\" The article doesn't say which models do that.", *_ARTICLE, "2027-01-01"),
    from_dell("Asleep, the socket gives power on battery and on the charger. In hibernation and powered down, on the charger only.", *_ARTICLE, "2027-01-01"),
    from_dell("On many newer laptops the option is off until somebody turns it on.", *_ARTICLE, "2027-01-01"),
    from_other("One Dell service manual describes it as charging phones from the battery while the system is asleep, and says that it is disabled by default.", *_MANUAL, "2027-01-01"),
    from_dell("An owner of a Precision 7560 found USB-C devices charging with the laptop powered off. The accepted answer: with the charger plugged in, that is by design.", *_THREAD, "2027-01-01"),
    illustrative("A laptop with a 54 Wh battery, phones that hold 15 Wh each and start empty, and one sixth of what leaves the laptop lost as warmth."),
    worked_out("15 Wh in a phone takes 18 Wh out of the laptop, a third of 54. With the line at half, 27 Wh may go, which is one phone and a half. With the line at a quarter, 40.5 may go: two and a quarter."),
    illustrative("Left out: what the sleeping laptop uses for itself. In real life it goes on draining a little, also below the line. Dell's article gives no watts, so this page says how much and not how long."),
]

#: What was built differently from product_specs/DellUSBPowerShare.md, and why.
CHANGES = [
    "The question before the signature beat asks how much the second phone gets, because that is what the beat answers. The spec's question, which state to leave the laptop in, is told by the first beats.",
    "No hours are shown. Dell's article gives no watts for the socket, so a time would be invented.",
    "The spec asked about USB-C. The article doesn't mention it. An owner's thread shows a Precision 7560 whose USB-C sockets did it with the charger plugged in, and the page says to look for the sign.",
    "Whether the line can be moved on models that stop at 50% is still not clear from the article.",
]
