"""What the N1108EP-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: What one network cable brings, and how many the switch can be fed through.
FEED_W = 60.0
MOST_FEEDS = 2
#: What the switch needs for itself at most.
SELF_W = 19.5
#: What it may hand on, by the number of cables that feed it.
BUDGET_W = {0: 0.0, 1: 25.0, 2: 75.0}
#: And with its own adapter in a wall socket.
ADAPTER_BUDGET_W = 137.0
SOCKETS = 8
#: The devices of this corridor, in watts.
RADIO_W, PHONE_W, CAMERA_W = 18.0, 7.0, 12.0

_SHEET = ("Dell N1108EP-ON spec sheet, at a reseller", "https://netsolutionworks.com/datasheets/dell_emc_networking_N1108EP-ON_specsheet.pdf")
_SERIES = ("Dell EMC Networking N1100 series spec sheet", "https://i.dell.com/sites/doccontent/shared-content/data-sheets/en/Documents/Dell-EMC-Networking-N1100-Series-Spec-Sheet.pdf")
_SETUP = ("Dell N1100 series setup guide",
          "https://dl.dell.com/manuals/all-products/esuprt_networking_int/esuprt_networking_switches_series/networking-n1100-series_Setup-Guide_en-us.pdf")
_FORUM = ("Dell community, N1108EP-ON redundancy PoE pass-through",
          "https://www.dell.com/community/en/conversations/networking-general/how-to-disable-n1108ep-on-redundancy-poe-pass-through/66e45a09631be3413cd2d68d")
_SHOP = ("Dell shop, PowerSwitch N1108EP", "https://www.dell.com/en-us/work/shop/networking/power-switch-n1108ep/spd/networking-n1100-series/dn_n1108ep_12018")

FACTS = [
    from_other("For its devices the switch has \"25W with one 60W PoE uplink, 75W with two\" and \"up to 137W with external power adapter\". This is Dell's sheet, read at a reseller.",
               *_SHEET, "2026-12-29"),
    from_other("It can draw its power \"from an uplink PoE device without needing a dedicated power supply\". With cable and adapter together, one covers for the other.", *_SHEET, "2026-12-29"),
    from_dell("Eight ports that give power, up to PoE+, two more towards the network, two slots for glass fiber. The switch needs up to 19.51 W itself.", *_SERIES, "2026-12-29"),
    from_dell("The two ports towards the network are listed as PD, which means that they take power. There is no fan. The adapter gives at most 157 W for long, and this guide says 123 W of it for "
              "devices, where the sheets say 137.", *_SETUP, "2026-12-29"),
    from_dell("A user's switch kept losing its feed from another maker's switch. Fed by a second N1108EP-ON it worked, and the user praised the design. Nobody in the thread names a wattage.",
              *_FORUM, "2026-12-29"),
    from_dell("1,491.76 dollars on 2026-11-09. The page doesn't say whether the adapter is in the box.", *_SHOP, "2026-12-29"),
    from_other("A PoE+ port gives up to 30 W. Ports of 60 W follow a newer standard, or Cisco's UPOE, so the switch above needs one of those. Dell's pages don't say "
               "what the N1108EP-ON does on 30.",
               "Cisco UPOE+ white paper, table 1",
               "https://www.cisco.com/c/en/us/solutions/collateral/enterprise-networks/nb-06-upoe-plus-it-ot-wp-cte-en.html", "2026-12-30"),
    worked_out("One cable: 60 = 19.5 for itself + 25 for devices + 15.5 unused. Two: 120 = 19.5 + 75 + 25.5. So the second cable adds 50 W for devices, twice what the first gave."),
    illustrative("The radio at 18 W, the telephone at 7, the camera at 12, and the corridor. That the unused watts are held back for losses in the cable and as a reserve is a guess."),
]

#: What was built differently from product_specs/DellPowerSwitchN1108EP.md, and why.
CHANGES = [
    "In the spec the big switch restarts in the last step. Some switches go on giving power while they restart, so here the cabinet loses its power, and then there is no doubt.",
    "Dell's setup guide gives 123 W for devices with the adapter, and both spec sheets give 137. The twin counts with 137 and shows both.",
    "It was not found which device goes dark first when one of two cables fails. The panel serves the sockets in order, which is the twin's own rule.",
    "What the switch does on a feed of 30 W stays open. A forum user ran one from another N1108EP-ON, whose ports give no more than that, and doesn't say what hung on it.",
]
