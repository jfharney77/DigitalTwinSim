"""What the SmartFabric Services twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's claim for VxRail: over 99 of 100 steps are done by the switches.
SELF_PERCENT = 99

#: Illustrative: settings in one rack, and those an old device needs otherwise.
SETTINGS = 500
ODD = 5
SERVERS = 8

#: Dell's limit for one fabric.
MOST_RACKS = 8

_BRIEF = ("Dell SmartFabric Services for VxRail, solution brief",
          "https://www.delltechnologies.com/asset/en-ye/products/converged-infrastructure/briefs-summaries/dell_emc_solution_brief_smartfabric_for_vxrail.pdf")
_OVERVIEW = ("SmartFabric Services User Guide 10.5.5, Overview",
             "https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/sfs-overview?guid=guid-8de811c6-eedb-43f6-9965-3bc365152215&lang=en-us")
_LIST = ("SmartFabric Services User Guide 10.5.5, Supported OS10 CLI commands in SmartFabric mode",
         "https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/supported-os10-cli-commands-in-smartfabric-mode?guid=guid-ca73a685-a755-4df5-a022-1b2c7c6b4b48&lang=en-us")
_ENABLE = ("SmartFabric Services User Guide 10.5.5, Enable SFS using CLI",
           "https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/enable-sfs-using-cli?guid=guid-65ca3ea4-257f-444e-a2df-ad09998bad00&lang=en-us")
_ONBOARD = ("SmartFabric Services User Guide 10.5.5, Dynamic server onboarding",
            "https://www.dell.com/support/manuals/en-us/smartfabric-os10-emp-partner/sfs-solution_ug-10-5-5/dynamic-server-onboarding?guid=guid-a9069ec6-84a9-4bf9-98df-aca063900a26&lang=en-us")
_FIRST = ("SmartFabric Services User Guide, March 2021", "https://dl.dell.com/topicspdf/sfs-solutions-ug_en-us.pdf")
_MATRIX = ("Dell Info Hub, Networking support and interoperability matrix", "https://www.dell.com/en-us/infohub/articles/networking-support-and-interoperability-matrix")

FACTS = [
    from_dell("The switches need \"a single configuration step per switch\", and more than 99% of the steps for a rack are done without a person. This is Dell's claim for racks of VxRail servers.", *_BRIEF, "2026-12-30"),
    from_dell("A command on each switch turns the mode on, and the switch restarts. After that \"the CLI is restricted to global switch management features and monitoring\". The CLI is what one types into.",
              *_ENABLE, "2026-12-30"),
    from_dell("The commands that still work are on a list: names, clocks, users, logs, storage zones, looking things up and a few more.", *_LIST, "2026-12-30"),
    from_dell("\"By default, SFS discovers and onboards the VxRail server automatically.\" Dell's PowerStore storage is recognised too, and other servers are entered by hand, once.", *_ONBOARD, "2026-12-30"),
    from_dell("To \"delete the existing switch configuration and go back to Full Switch mode\", one command is typed on each switch, which then restarts.", *_FIRST, "2026-12-30"),
    from_dell("The networks that ports and servers use can be changed at any time on the switches' own web page. Restoring a backup wipes what is there and puts the saved state back.", *_FIRST, "2026-12-30"),
    from_dell("It starts with two switches in one rack and can grow. An older form for a single rack can't grow, and it can't be set up any more after version 10.5.0.5.", *_OVERVIEW, "2026-12-30"),
    from_dell("One fabric has at most 20 switches and 8 racks. Before a move to VxRail 8, or to 7.0.450 or later, the switches and VxRail have to be uncoupled in some cases.", *_MATRIX, "2026-12-30"),
    worked_out("99% of 500 settings are 495, and 5 are left for a person. If 5 of the 495 don't suit an old device, 490 + 5 + 5 = 500."),
    illustrative("500 settings for a rack, 5 that an old device needs otherwise, and that none of the 5 is on Dell's list or its web page."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellSmartFabricServices.md, and why.
CHANGES = [
    "The spec had no page for its claim that going back restarts the switch and deletes its settings. Dell's guide of March 2021 says so. The guide for 10.5.5 has no page on it that could be found.",
    "There is a sixth step, in which the old device gets a small switch of its own. It is the way out that the spec only names, and the answer to its question.",
    "The tour's question is about the replaced server, because it has to stand right before the signature step.",
    "The servers here are VxRail machines, because those are the ones the guide says are recognised without anybody's help.",
    "The keyboard isn't the only way in. The switches have a web page for what Dell has foreseen, and the twin says so.",
    "Whether the product is still being developed was not settled. Nothing read gives an end date, and Dell's table of versions lists it with switch software 10.6.1.2.",
]
