"""What the OpenManage Mobile twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The row of new servers drawn here (illustrative).
SERVERS = 20
#: How far the radio carries before and after somebody has signed in, in metres.
REACH_ASLEEP_M = 0
REACH_BEFORE_M = 1
REACH_AFTER_M = 10
#: It goes back to sleep after this long without use, in minutes; the owner chooses.
SLEEP_AFTER_MIN = (2, 60)

_KB = ("Dell KB 000176046, Support for Dell OpenManage Mobile",
       "https://www.dell.com/support/kbdoc/en-pf/000176046/support-for-dell-emc-openmanage-mobile")
_PAPER = ("Dell, iDRAC Quick Sync 2 paper",
          "https://www.delltechnologies.com/asset/en-us/products/servers/industry-market/idrac_quick_sync.pdf")
_R770 = ("PowerEdge R770 Technical Guide",
         "https://www.delltechnologies.com/asset/en-my/products/servers/technical-support/poweredge-r770-technical-guide.pdf")
_ARTICLE = ("Dell Info Hub, Mastering OpenManage Mobile",
            "https://www.dell.com/en-us/infohub/articles/mastering-openmanage-mobile-server-management-from-your-mobile-device")
_GUIDE = ("OpenManage Mobile User's Guide", "https://dl.dell.com/topicspdf/openmanage-mobile_Users-Guide6_en-us.pdf")

FACTS = [
    from_dell("The radio is a module called Quick Sync 2, \"an optional hardware module\" since the 14G servers. A button on the server wakes it, and its lamp then turns "
              "steady white. Five blinks and dark means that it has been disabled. Dell's app version 5.0 and later speaks to iDRAC9 and iDRAC10.", *_ARTICLE, "2026-12-30"),
    from_dell("The signal is weakened \"to about 1m prior to authentication\". After signing in, \"typical range is 10m\". It falls asleep after 2 to 60 minutes without use, "
              "if that is switched on.", *_PAPER, "2026-12-30"),
    from_dell("Bluetooth for small things. Wi-Fi is started only when something large is wanted, such as the server's screen. The owner can allow reading and writing, "
              "reading only, or nothing at all.", *_PAPER, "2026-12-30"),
    from_dell("With the app at the server one can \"assign IP address and modify iDRAC password\". Changes always need the server's user name and password.", *_GUIDE, "2026-12-30"),
    from_dell("The R770 of today can be ordered with the left front panel that carries Quick Sync 2.0. The plain panel is what comes by default.", *_R770, "2026-12-30"),
    from_dell("Dell's support article lists the servers that take the module and gives no end of life for the app.", *_KB, "2026-12-30"),
    from_dell("Without the radio there is a socket at the front of every PowerEdge server. A laptop and a USB cable there reach the small computer with no network, \"as a replacement to traditional crash cart or KVM switch approaches\".",
              "Dell Info Hub, iDRAC10 Direct", "https://www.dell.com/en-us/infohub/articles/idrac10-direct-usb-access-for-full-poweredge-server-control", "2026-12-31"),
    from_dell("An address can be typed in at the server while it starts, or on the small display that some fronts have. In the setup program an address that the network hands out by itself is the default. Where a network does that, a new server can get one with nobody standing there.",
              "Dell KB 000177212, How to configure iDRAC9 network settings", "https://www.dell.com/support/kbdoc/en-us/000177212/idrac-user-guide", "2026-12-31"),
    worked_out("Each server is counted once, by the easiest way left to reach its small computer: over the network, else by phone, else with a cable. So the three always add to 20."),
    illustrative("The row of 20 servers, the night the network box fails, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOpenManageMobile.md, and why.
CHANGES = [
    "The spec could not say whether the app works with the newest servers. Dell's article of July 2025 says that version 5.0 and later does, so the twin says so.",
    "A sixth step was added to the act: the same bad night in a hall whose owner has switched the radio off. The spec names that lock as the other cost and had no step for it.",
    "The setting for reading without a password is described and not drawn as open or closed. Dell's app guide says reading needs none unless the owner asks for one, and the "
    "iDRAC pages read do not name the default.",
]
