"""What the Power Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One rack behind one fuse, in watts. Illustrative.
FUSE_W = 12_000
#: The most one server can draw, and what it draws on most days. Illustrative.
LABEL_W, USUAL_W = 900, 500
#: The first rule: every server is held to this.
FIRST_W = 600
#: The second rule: the busy ten get more, the other ten less.
BUSY_W, QUIET_W = 750, 450
#: Places in the rack, and how many servers are busy at the end of the month.
PLACES, BUSY = 20, 10
#: Servers that fit when each is planned with its label, and when each is held to 600 W.
BY_LABEL = FUSE_W // LABEL_W
BY_LIMIT = FUSE_W // FIRST_W

_SUPPORT = ("Support for Dell OpenManage Enterprise Power Manager, KB 000176254",
            "https://www.dell.com/en-us/dt/solutions/openmanage/power-management.htm")
_GUIDE_1 = ("OpenManage Enterprise Power Manager 1.0 User's Guide, Managing power policies",
            "https://www.dell.com/support/manuals/en-hr/openmanage-enterprise-power-manager/pmp_1.0_ug/managing-power-policies?guid=guid-fa9ac0ae-dbcb-4b16-89c0-7b88c7ae107b&lang=en-us")
_GUIDE_2 = ("OpenManage Enterprise Power Manager 2.0 User's Guide, October 2021",
            "https://dl.dell.com/topicspdf/openmanage-enterprise-power-manager_users-guide4_en-us.pdf")
_CAP = ("PowerEdge: Power Settings, KB 000202926",
        "https://www.dell.com/support/kbdoc/en-us/000202926/poweredge-power-settings")
_TEST = ("Principled Technologies, OpenManage Power Manager, 2022 (paid for by Dell)",
         "https://www.principledtechnologies.com/Dell/OpenManage-Power-Manager-1122.pdf")

FACTS = [
    from_dell("Power Manager sets limits \"for an individual server or groups of servers\", acts when it gets too hot, and has an emergency brake that slows "
              "servers or shuts them down. It comes with the OpenManage Enterprise Advanced license.", *_SUPPORT, "2026-12-29"),
    from_dell("The limit for a group is \"the sum of all the power cap values of the devices in the group\". With several rules on one server, \"the most "
              "restrictive power cap among the policies is applied\".", *_GUIDE_1, "2026-12-29"),
    from_dell("The guide for version 2.0 still says that the most restrictive limit is the one applied. It also says that the program can only be "
              "switched off once no rule is active.", *_GUIDE_2, "2026-12-29"),
    from_dell("The server keeps the limit itself: it \"automatically adjusts its performance to remain below the power cap\", but \"can temporarily exceed "
              "this cap under moments of high demand\". It needs an iDRAC Enterprise or Datacenter license.", *_CAP, "2026-12-29"),
    from_dell("A rule can be kept for certain hours and days. The brake \"throttles down the power to an extremely low level, impacting performance\". A rack group "
              "is given its capacity by hand, as \"the maximum defined power consumption of the physical group\".", *_GUIDE_2, "2026-12-29"),
    from_dell("The page lists what is new in version 3.3. The program also finds idle servers and reads selected battery units and power strips.", *_SUPPORT, "2026-12-29"),
    from_other("Setting a limit on eight servers took 49 seconds with Power Manager 3.0 and 288 seconds by hand.", *_TEST, "2026-12-29"),
    illustrative("The rack: 12,000 W behind its fuse, twenty places, servers that can draw 900 W and draw 500 W on most days, and ten of them that want all "
                 "900 W at the end of the month."),
    worked_out("12,000 / 900 is 13 servers with 300 W left over. 12,000 / 600 is 20 servers with nothing left over. Ten servers that want 900 W and get 600 W "
               "go short by 3,000 W."),
    from_other("Under the American electrical code, a load that runs three hours or more may usually take only 80% of a fuse's or breaker's rating.",
               "IAEI Magazine, choosing overcurrent protection",
               "https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/", "2026-12-30"),
    illustrative("The 12,000 W are what is left to use after that rule."),
]

#: What was built differently from product_specs/DellPowerManager.md, and why.
CHANGES = [
    "The spec's tour question, 750 W or 600 W, belongs to the step with two rules, which comes after the signature step. The question now asks how many servers "
    "fit once each is held to 600 W, and the two rules have a beat of their own.",
    "The spec asked what a server does before its limit takes hold. Dell's page on power settings says that a server can go over its limit for a moment, and gives "
    "no number for it, so the twin warns about it where every watt is promised.",
    "The spec doubted that the rule from version 1.0 still holds. The guide for 2.0, read today, says the same. Dell's page for the 3.5 guide loads without the chapter on rules.",
    "Whether the limits stay in the servers while the management server is down was not found on any page. The twin does not say either way.",
    "In the last two steps the ten quiet servers want 500 W and are held to 450 W, so they go a little short as well. The spec's table does not mention it.",
]
