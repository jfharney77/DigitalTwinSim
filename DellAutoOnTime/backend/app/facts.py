"""What the Auto On Time twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The school: lessons from 8 to 16 on five days, and a cold start that takes six minutes. Illustrative.
LESSONS_FROM, LESSONS_TO = 8, 16
SCHOOL_DAYS = 5
START_MINUTES = 6
COMPUTERS = 30
#: What the clock is set to, and how long the rule in Windows waits. Illustrative.
CLOCK_HOUR = 7
IDLE_RULE_HOURS = 1

_READ = "2027-01-01"
_AUTOON = ("Dell article 000146342, Dell Command PowerShell Provider: Auto-On, changed 22 August 2024", "https://www.dell.com/support/kbdoc/en-ca/000146342/dell-command-powershell-provider-autoon-feature")
_FAULT = ("Dell article 000206660, Auto On Time BIOS setting issue on Dell desktops", "https://www.dell.com/support/kbdoc/en-ca/000206660/auto-on-time-bios-setting-issue-on-dell-desktops")
_SLIM = ("Dell Pro Slim QCS1250 Owner's Manual, BIOS Setup options",
         "https://www.dell.com/support/manuals/en-us/dell-pro-qcs1250-slim-desktop/dell-pro-slim-qcs1250_om/bios-setup-options?guid=guid-2004e67e-025f-46c9-a314-5b5daee02b09&lang=en-us")
_9020 = ("Dell OptiPlex 9020M Owner's Manual, page 44 (copy at manualslib.com)", "https://Manualslib.com/manual/894595/Dell-Optiplex-9020m.html?page=44")
_MS = ("Microsoft, power settings in Windows 11", "https://support.microsoft.com/en-us/windows/how-to-adjust-power-and-sleep-settings-26f623b5-4fcc-4194-863d-b824e5ea7679")

FACTS = [
    from_dell("The setting \"sets the time of day when the user would like the computer to turn on automatically\". \"There are four options namely Disabled, Every Day, Weekdays, and Select Days.\"", *_AUTOON, _READ),
    from_dell("There is \"only one option to set auto-on hour and minute which is common across all days of the week\".", *_AUTOON, _READ),
    from_dell("It can be set from Windows with Dell's PowerShell tool, with the BIOS password if there is one.", *_AUTOON, _READ),
    from_dell("A Dell Pro Slim desktop of 2025 has it too: \"Enable to set the computer to turn on automatically every day or on a preselected date and time.\" It is off when the computer is new.", *_SLIM, _READ),
    from_dell("On some desktops \"the computer auto turns on every day when the Select Days are enabled\". Dell calls it a mistake in the BIOS. Version 1.9.0 corrects it.", *_FAULT, _READ),
    from_other("\"This feature does not work if you turn off your computer using the switch on a power strip or surge protector\".", *_9020, _READ),
    from_other("Windows 11 sends an idle computer to sleep by itself. By its new defaults this takes 5 or 15 minutes on mains power, depending on the kind of computer. A school can set something else.", *_MS, _READ),
    worked_out("A week has 168 hours, and 40 of them are lessons. A computer that is never turned off runs 128 hours for nobody. With the clock it is one hour before each of five school days. If Monday is a holiday, it runs from Monday at 7 "
               "to Tuesday at 8 for nobody, 25 hours, and with three more mornings that makes 28."),
    illustrative("Lessons from 8 to 16 on five days, 30 computers, a start that takes 6 minutes, a school that has switched sleep off, the rule that shuts down an idle computer after an hour, and the two customers."),
    worked_out("That it only turns on is a conclusion. None of the pages read says anything about turning off."),
]

#: What was built differently from product_specs/DellAutoOnTime.md, and why.
CHANGES = [
    "Dell's article says that the faulty BIOS starts the computer every day, and not only on Saturday. The hours stay the same as in the spec, since a computer that starts on Saturday is still running on Sunday.",
    "The spec asked whether new computers have the setting. The manual of a Dell Pro desktop of 2025 lists it, off as delivered.",
    "That it needs mains power was from memory. An owner's manual now says that it doesn't work behind a power strip that is switched off.",
    "Windows sends idle computers to sleep after minutes by its own defaults, as Microsoft writes. Then the costly holiday hardly happens. The story has a school that switched sleep off, and says so.",
    "A last step was added in which a rule in Windows shuts the idle computer down after an hour. It is the answer to what the clock can't do.",
    "Whether the clock also wakes a computer that is asleep and not off wasn't found. The twin's rule therefore shuts the computer down.",
]
