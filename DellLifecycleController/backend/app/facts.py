"""What the Lifecycle Controller twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The settings somebody chose on the two parts of this server.
CARD_SETTINGS = 24
RAID_SETTINGS = 16
#: Of the controller's, the ones the machine leaves to a person: resetting it, making its volumes again, its key, its mode.
RAID_BY_HAND = 4
#: Firmware versions: on the old part, and on newer and older spares.
CARD_NOTED, CARD_NEWER, CARD_OLDER = 3.1, 3.4, 2.8
RAID_NOTED, RAID_NEWER = 5.2, 5.6

_PART = ("Dell Lifecycle Controller user's guide, Part replacement configuration",
         "https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/part-replacement-configuration?guid=guid-ee3f9926-4a02-4bc3-8f88-8942462ad2ee&lang=en-us")
_OPTIONS = ("Dell Lifecycle Controller user's guide, Updates to replaced parts",
            "https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/applying-firmware-and-configuration-updates-to-replaced-parts?guid=guid-05311261-e7fd-4792-870d-a7591cfda549&lang=en-us")
_DEVICES = ("Dell Lifecycle Controller user's guide, Supported devices",
            "https://www.dell.com/support/manuals/en-us/poweredge-r6415/idrac9_6.xx_lc_ug/supported-devices?guid=guid-f3515181-6a02-424e-bba5-0ea946495a32&lang=en-us")
_LICENCE = ("Dell OpenManage licensing guide", "https://www.delltechnologies.com/asset/en-my/products/unified-workspace/briefs-summaries/openmanage-licensing-guide.pdf")
_MESSAGES = ("Dell event and error message guide, 2024",
             "https://www.dell.com/support/manuals/en-qa/enterprise-solution-resources/eemi_automated_2024/swusoftware-change-event-messages")

FACTS = [
    from_dell("After a part is replaced, the next restart gives the new one the firmware or the settings of the old one, or both. It needs a license.", *_PART, "2026-12-29"),
    from_dell("Three choices for the firmware: off, only upwards, or the same as the old part. \"Match firmware of replaced part is the default setting.\"", *_OPTIONS, "2026-12-29"),
    from_dell("Three choices for the settings: off, always, or only if the firmware matches. \"Apply always is the default setting.\"", *_OPTIONS, "2026-12-29"),
    from_dell("It works by itself only if the server takes stock at every start. Otherwise somebody has to press F10 after the swap. Old and new have to be recognized as the same part.", *_OPTIONS, "2026-12-29"),
    from_dell("On a RAID controller it leaves out \"resetting configuration, recreating VDs, setting controller key, or changing controller mode\". A VD is a volume made of several disks.", *_PART, "2026-12-29"),
    from_dell("It covers network cards, Fibre Channel cards, RAID controllers of the series 9 and 10, SAS controllers and the mainboard. A power supply only gets its firmware. The guide is for iDRAC9.",
              *_DEVICES, "2026-12-29"),
    from_dell("For servers with iDRAC10 the licensing guide lists Part Replacement in all three licenses: Core, Enterprise and Datacenter.", *_LICENCE, "2026-12-29"),
    from_dell("Dell's list of log messages has a group of its own for part replacement, and a kind of alert for firmware \"upgrades and downgrades\". The wording of the messages was not read.",
              *_MESSAGES, "2026-12-29"),
    from_other("A replacement part can arrive with newer or older firmware than the one it replaces. NetApp's instructions for swapping a mainboard cover both cases.",
               "NetApp Knowledge Base, firmware after a mainboard replacement",
               "https://kb.netapp.com/on-prem/ontap/OHW/OHW-KBs/Is_the_SP_firmware_auto_update_after_Motherboard_replacement", "2026-12-30"),
    worked_out("24 + 16 = 40 settings. The machine restores 24 and 12, which is 36, and leaves 4 to a person."),
    illustrative("How many settings each part has, the version numbers, and the story. That the firmware is dealt with before the settings are compared is the twin's reading of the options."),
]

#: What was built differently from product_specs/DellLifecycleController.md, and why.
CHANGES = [
    "The spec says that the newer firmware is thrown away without a word. Dell's message guide has a group of log messages for part replacement and an alert for firmware upgrades and downgrades. So the "
    "twin says that nobody is asked and no lamp shows it, and that it stands in the server's own log.",
    "Two of the spec's questions are partly settled. For iDRAC10 the licensing guide lists the feature in every license. Which iDRAC9 licenses have it could not be made out from the table.",
    "Whether RAID controllers of the series 11 to 13 are covered is still open. The list that was read ends at 10.",
]
