"""What the FPM185 rack console twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The switch behind the drawer: servers, people at the rack, people over the network.
SERVERS = 16
RACK_PLACES = 1
FAR_PLACES = 2

#: Which servers are looked at in the story.
SILENT = 7
FAR_PICKS = (3, 12)
MINUTES_EACH = 5

_SHEET = ("Dell 1U rackmount LED console FPM185, data sheet", "https://i.dell.com/sites/content/shared-content/data-sheets/en/Documents/dell-kmm-rack-console-spec-en.pdf")
_SHOP = ("Dell US shop, KVM switches", "https://www.dell.com/en-us/work/shop/kvm-switches/ar/8422")
_SWITCH = ("Dell Australia, DMPU2016 16-port remote KVM switch",
           "https://dell.com/en-au/shop/dell-dmpu2016-g01-16-port-remote-kvm-switch-with-2-remote-users-1-local-user-dual-power-supply/apd/450-adzt/wifi-and-networking")
_LARGE = ("Dell Australia, DMPU4032 32-port remote KVM switch",
          "https://www.dell.com/en-au/shop/dell-dmpu4032-g01-32-port-remote-kvm-switch-with-4-remote-users-one-local-user-dual-power-supply/apd/450-aebo/wifi-and-networking")
_ADAPTER = ("Dell Australia, digital 16-port KVM switch", "https://www.dell.com/en-au/shop/servers-storage-and-networking/digital-16-port-kvm-switch/spd/kvms-kmms/apj_digital16port_kvm")
_R770 = ("PowerEdge R770 spec sheet", "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-r770-spec-sheet.pdf")
_GUIDE = ("Vertiv, MergePoint Unity KVM switch user guide",
          "https://www.vertiv.com/48dc37/globalassets/documents/support/avocent-dell/mergepoint-unity-kvm-switch-user-guide-english.pdf")

FACTS = [
    from_dell("The console FPM185 is one rack unit high. Its screen has 1366 x 768 dots and a VGA connection, it draws less than 20 W, and two USB sockets pass through "
              "to the server.", *_SHEET, "2026-12-30"),
    from_dell("It \"can also share its 1U space with any of the currently shipping Dell KVMs\", in a rack 705 to 900 mm deep between square-hole posts. Without a switch 604 mm is "
              "enough. The sheet is from February 2013.", *_SHEET, "2026-12-30"),
    from_dell("Listed as \"Dell FPM185 - KVM console - 18.5\"\" at $1,488.99. With an 8-port switch and a bracket it is $3,372.63. Both say \"Limited Stock\".", *_SHOP, "2026-12-30"),
    from_dell("The switch DMPU2016 has 16 server ports, one local user and two users over the network. It takes a VGA screen and a USB keyboard and mouse.", *_SWITCH, "2026-12-30"),
    from_dell("The next larger switch, the DMPU4032, has 32 server ports, one local user and four over the network.", *_LARGE, "2026-12-30"),
    from_dell("The shop also lists an \"8-port Local KVM Switch - 2 local users\" at $827.07, with no way in over the network.", *_SHOP, "2026-12-30"),
    from_dell("A small adapter for each server is sold with these switches.", *_ADAPTER, "2026-12-29"),
    from_dell("A new server still has a socket for it: the PowerEdge R770 has VGA and two USB sockets at the back.", *_R770, "2026-12-30"),
    from_other("In the guide of a sister switch, two people can share one server's picture, and the switch can step from server to server by itself, one after another. Some users "
               "may push others out.", *_GUIDE, "2026-12-30"),
    from_dell("One such adapter for a sister switch plugs into a server's VGA and USB sockets and goes on to the switch over one ordinary CAT5 network cable.",
               "Dell Canada, Avocent MPU IQ interface for VGA and USB", "https://www.dell.com/en-ca/shop/p/apd/a7423040/", "2026-12-31"),
    from_dell("Dell's servers also have iDRAC, a small computer of their own. Its virtual console shows the screen on another computer, whose keyboard and mouse then work the server.",
              "Dell support 000179797, iDRAC virtual console", "https://www.dell.com/support/kbdoc/en-us/000179797/dell-poweredge-idrac-virtual-console", "2026-12-31"),
    worked_out("One place at the rack and two over the network: at most 3 of 16 servers are watched, and 13 are not. To look at all 16 for five minutes each takes 80 minutes."),
    worked_out("A flat server is one unit high. Sixteen consoles for sixteen servers would take 16 units, as much as the servers. The drawer and its switch take one."),
    illustrative("The silent server 7, the colleagues, the network that fails, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellRackConsoleFPM185.md, and why.
CHANGES = [
    "Whether two people can watch the same server was open. A sister switch's guide says that they can share a picture. In the story each looks at a different one.",
    "Whether a new server still has a socket for the console was open. The R770's sheet lists VGA at the back.",
    "The sheets of paper on the servers became the count of servers that nobody watches, because a sheet that can't be read would only be noise on the map.",
    "The data sheet names an older switch than the DMPU2016. That the two fit in one unit rests on its words \"any of the currently shipping Dell KVMs\" of 2013.",
]
