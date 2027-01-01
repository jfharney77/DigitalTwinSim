"""What there is to choose around a move to the Latitude 7455, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("processor-kind", "Kind of processor", "The choice this twin is about.", "A driver must be built for the processor in the laptop", ["processor"],
             option("arm-laptop", "Arm, this laptop", "Snapdragon X Elite with 12 cores.", "Older programs are translated; drivers need an Arm version."),
             option("intel-laptop", "Intel or AMD, another Dell laptop", "Everything written for Windows PCs so far.", "Nothing is translated and old drivers load.")),
    category("software-check", "Checking the programs first", "Forty programs, sorted before the order goes out.", "Dell's list covers 118 programs and not yours in particular",
             ["native", "foreign", "needs-driver"],
             option("dell-list", "Dell's list for Arm laptops", "Each program is marked supported or not.", "Some large design programs are marked not supported."),
             option("ask-maker", "Ask each maker", "Needed for every program that brings a driver.", "Ask for an ARM64 driver and a date."),
             option("one-trial", "Try one laptop", "One person per department for a month.", "Finds the driver nobody remembered.")),
    category("translation-settings", "Settings for translated programs", "Windows has a few for each program.", "None of them loads a driver", ["translator", "block-store"],
             option("as-it-comes", "Leave them alone", "Right for nearly every program.", "Fast instructions such as AVX2 are on for 64-bit programs since Windows 11 24H2."),
             option("older-behaviour", "Go back to older behaviour", "For a program that worked on an earlier Windows on Arm.", "It may be slower. Microsoft warns that changes can stop a program.")),
    category("devices", "Printers and devices", "Each one brings a driver.", "The driver must be for ARM64", ["driver"],
             option("arm-driver", "A device with an Arm driver", "Works as usual.", "Check the maker's page for ARM64."),
             option("intel-driver", "A device with an old driver only", "Doesn't work on this laptop.", "Dell describes an HP printer that would not print for this reason.")),
    category("mobile-data", "Mobile data", "A card for people on the road.", "Chosen when the laptop is ordered", ["mobile-card"],
             option("with-mobile", "With the card", "The build in Dell's picture.", "It needs a plan from a phone company."),
             option("without-mobile", "Without", "Wi-Fi only.", "Simpler.")),
    category("memory-size", "Memory", "Fixed to the board.", "Can't be changed later", ["memory"],
             option("mem-32", "32 GB", "The build on Dell's page.", "Plenty for office work."),
             option("mem-other", "Another size", "Look at the order page.", "Decide on the day of the order, since it is soldered on.")),
]
