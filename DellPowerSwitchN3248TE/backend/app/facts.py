"""What the N3248TE-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Copper ports for desks on one switch, and the most switches that join into one.
SOCKETS = 48
MOST_SWITCHES = 12
#: The office in this twin.
SWITCHES = 8
#: The cable in the middle that fails: the one between switch 5 and switch 6.
MIDDLE = 5

_SHEET = ("Dell PowerSwitch N3200 series spec sheet, June 2023 (in German)",
          "https://www.delltechnologies.com/asset/de-ch/products/networking/technical-support/dell-networking-n3200-powerswitch-specsheet.pdf")
_STACK = ("Dell, Stacking Dell Networking N4000", "https://i.dell.com/sites/csdocuments/Shared-Content_data-Sheets_Documents/en/Stacking_Dell_Networking_N4000.pdf")
_INSTALL = ("Dell N3200-ON Installation Guide", "https://dl.dell.com/topicspdf/networking-n3200-on_install-guide3_en-us.pdf")
_HOWTO = ("Dell support, How to stack N2000 or N3000 switches",
          "https://www.dell.com/support/kbdoc/en-us/000116644/dell-emc-networking-how-n2000-lub-n3000?lang=en")
_HK = ("Dell Hong Kong, N3200 series", "https://www.dell.com/en-hk/shop/ipovw/networking-n3200-series")

FACTS = [
    from_dell("48 copper ports at 1 Gb/s, four at 10 Gb/s, and two at 100 Gb/s on the back for joining. One 550 W supply, a second one is extra.", *_SHEET, "2026-12-29"),
    from_dell("Up to 12 switches of this series are looked after from one address, joined at 400 Gb/s.", *_SHEET, "2026-12-29"),
    from_dell("This switch has a lamp named Stack Master: green on the one in charge, dark on the others. Its two 100 Gb/s ports are \"for stacking\".", *_INSTALL, "2026-12-29"),
    from_dell("\"It is therefore recommended to always use a ring topology when stacking.\" A chain that loses a middle switch or cable can end with \"multiple masters and ip "
              "address conflicts\". Said of the older N4000.", *_STACK, "2026-12-29"),
    from_dell("The switch in charge names the one that stands ready. When it fails there is \"no more than a 50 ms interruption\". Said of the N4000.", *_STACK, "2026-12-29"),
    from_dell("New software goes to the one in charge, which passes it on. Then \"All switches in the stack reloads.\" Said of the N4000.", *_STACK, "2026-12-29"),
    from_dell("The sheet of this series also promises firmware upgrades without time offline, and lists a way to run switches as a pair. It does not say that a joined pile can be upgraded that way.",
              *_SHEET, "2026-12-29"),
    from_dell("The steps for the older N2000 and N3000 end with a cable from the last switch back to the top one.", *_HOWTO, "2026-12-29"),
    from_dell("The series was still shown on Dell's page for Hong Kong in October 2026.", *_HK, "2026-12-29"),
    from_dell("This switch can run three systems: OS6, OS10 or SONiC. Written by a Dell moderator in July 2024.",
              "Dell community, N3248TE-ON",
              "https://www.dell.com/community/en/conversations/networking-general/n3248te-on-dac-100g-vlt-domain/668fbfe745b2fb6eebfb8b94", "2026-12-30"),
    from_dell("OS10 can't join switches into a stack. Written by a Dell moderator in October 2023, about another switch.",
              "Dell community, stacking and OS10",
              "https://www.dell.com/community/en/conversations/networking-general/stack-2x-4148t-on-switches/652eb3fb35c28c5d4c079fe9", "2026-12-30"),
    illustrative("The twin assumes that this switch runs OS6, and that it hands over and restarts the way Dell describes for the older N4000. Dell's guide for this "
                 "model could not be opened."),
    worked_out("8 × 48 = 384 sockets. A chain of eight has 7 cables and a ring has 8. One cut turns a ring into a chain of eight, and a chain into two pieces."),
    illustrative("The office with eight switches, the name and address on the plate, and which cable fails."),
]

#: What was built differently from product_specs/DellPowerSwitchN3248TE.md, and why.
CHANGES = [
    "The guide for the older N4000 is still the only place found that says what happens when a chain is cut and that all switches restart together. The N3200 install guide "
    "confirms the two joining ports and a lamp for the switch in charge, and nothing more.",
    "The N3200 sheet promises firmware upgrades without time offline but does not say how, so the last step says to ask Dell.",
    "What the desks on the cut-off piece notice was not read anywhere, and the twin says so.",
]
