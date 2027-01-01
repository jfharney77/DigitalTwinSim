"""What the Peak Shift twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example laptop and its working day.
BATTERY_WH = 60.0
LOAD_W = 10.0
DAY_START, DAY_END = 8, 17
#: The three times of Peak Shift, on a clock of 24 hours, and the lowest level allowed.
PEAK_START, PEAK_END, CHARGE_START = 13, 16, 22
FLOOR = 0.20
#: What Dell lets a user choose for that level.
FLOOR_RANGE = (0.15, 1.0)
#: Of what goes into the charger, this much arrives in the battery.
CHARGE_EFFICIENCY = 0.88
#: The office: how many laptops, how much cheaper a night hour is, and working days in a year.
LAPTOPS = 1000
CHEAPER_AT_NIGHT = 0.15
WORK_DAYS = 250
#: What some electricity contracts add for the highest quarter of an hour, in dollars a kilowatt each month.
DEMAND_CHARGE = 15.0

_SHIFT = ("Dell Command PowerShell Provider: Peak Shift feature", "https://www.dell.com/support/kbdoc/en-is/000146348/dell-command-powershell-provider-peak-shift-feature")
_TOOL = ("Dell Command PowerShell Provider", "https://www.dell.com/support/kbdoc/en-us/000177240/dell-command-powershell-provider")
_PC14250 = ("Dell Pro 14 PC14250 owner's manual, BIOS Setup options",
            "https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/bios-setup-options?guid=guid-de7dade5-0241-47e8-a5ce-eba92a224996&lang=en-us")
_P514260 = ("Dell Pro 5 14 P514260 service manual, BIOS Setup options",
            "https://www.dell.com/support/manuals/en-us/dell-pro-p514260-laptop/dell-pro-5-14-p514260-sm/bios-setup-options?guid=guid-e628b28f-7156-4549-b6f3-47a547dbb5ba&lang=en-us")
_FORUM = ("Dell Community, Peak Shift not respecting minimum battery threshold",
          "https://www.dell.com/community/en/conversations/precision-mobile-workstations/peak-shift-not-respecting-minimum-battery-threshold/69b2c45a3cd05c59b01c79cd")

FACTS = [
    from_dell("From the start to the end time the laptop runs on its battery although it is plugged in, until the battery is down to a set level. Then it takes mains current again and does not "
              "charge. From the end time to \"charge start\" it uses the mains and still does not charge. After that it charges as usual.", *_SHIFT, "2026-12-29"),
    from_dell("The level can be set from 15 to 100 percent. Every day of the week has its own three times, and they have to come in the right order.", *_SHIFT, "2026-12-29"),
    from_dell("On the Dell Pro 14 of 2025 the setting is in the BIOS under Power, and it is switched off when the laptop is new.", *_PC14250, "2026-12-29"),
    from_dell("The Dell Pro 5 14 has it too: \"Enables the computer to switch to battery power automatically during peak energy usage hours.\" Off when new.", *_P514260, "2026-12-29"),
    from_dell("Dell Command PowerShell Provider sets it on many laptops from afar. Version 2.10.2 is from July 2026.", *_TOOL, "2026-12-29"),
    from_dell("In March 2026 the owner of a Precision 5560 wrote that the battery ran down to 4 percent although the level was set to 35. A Dell community manager answered that the schedule is no longer "
              "offered in Dell's Windows programs and is unlikely to return there. It can still be set in the BIOS.", *_FORUM, "2026-12-29"),
    from_other("HP says most laptop batteries last 300 to 1,000 full charges before they hold noticeably less.",
               "HP, laptop battery guide",
               "https://www.hp.com/us-en/tech-takes/laptops/glossary/battery.html", "2026-12-30"),
    worked_out("Nine hours at 10 W are 90 Wh. Three of those hours are 30 Wh, half of a 60 Wh battery. To put 30 Wh back, about 34 leave the wall socket. For 1,000 laptops that is 10 kW less for three "
               "hours, or 30 kWh. At 15 cents less by night this saves $4.50 a day before the loss in charging. 250 days of half a battery are 125 full charges a year."),
    illustrative("The 60 Wh battery, the 10 W, the hours, the 20 percent, the 1,000 laptops, the 15 cents, the $15 a kilowatt, the 88 percent that arrives in the battery, and the two customers."),
]

#: What was built differently from product_specs/DellPeakShift.md, and why.
CHANGES = [
    "The spec asked which laptops have the setting. The manuals of a 2025 and a 2026 Dell Pro laptop list it under the same name, off when new, so the twin names those two.",
    "Added from Dell's own forum: the schedule has gone from Dell's Windows programs, and one owner reports a battery that was drained far below the level set. One report proves nothing, so the "
    "twin only advises a test.",
    "The clock face, the price curve and the three marks are one chart of 24 columns, because the shared map has no dials or curves.",
    "Each dot of the other laptops stands for ten, because a block holds at most 400 cells.",
    "Whether a user without the BIOS password can skip the setting for one day is not answered on the pages read, and the twin says so.",
]
