"""What the Enterprise SONiC twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The containers of Dell's edition, by the names they have on the switch.
PARTS = ("dhcp-relay", "pmon", "snmp", "lldp", "mgmt-framework", "bgp", "teamd", "syncd", "swss", "database")

#: Whoever restarts the first also takes the second along.
TAKES_ALONG = {"swss": ("syncd",), "syncd": ("swss",)}
#: Restarting one of these writes the chip's table anew.
WRITES_THE_CHIP = ("database", "syncd")

#: Seconds without traffic when the whole switch starts the fast way.
FAST_GAP_S = (25, 30)

#: The story's table: places the switch knows, shared out over its neighbours.
PLACES = 40
NEIGHBOURS = 4

_HUB = ("Dell InfoHub, Enterprise SONiC Distribution by Dell Technologies, Lifecycle Management",
        "https://www.dell.com/en-us/infohub/articles/enterprise-sonic-distribution-by-dell-technologies-lifecycle-management")
_SHEET = ("Dell spec sheet, Enterprise SONiC Distribution 4.2",
          "https://www.delltechnologies.com/asset/en-rs/products/networking/technical-support/dell-networking-spec-sheet-sonic.pdf")
_ARCH = ("SONiC project, Architecture", "https://raw.githubusercontent.com/wiki/sonic-net/SONiC/Architecture.md")
_FAQ = ("SONiC project, Technical FAQ", "https://github.com/Azure/SONiC/wiki/technical_faq")
_GSI = ("GSI, an administrator's notes on SONiC", "https://web-docs.gsi.de/~vpenso/notes/posts/network/sonic/overview.html")
_MS = ("Microsoft Azure blog, SONiC, 2017", "https://azure.microsoft.com/en-gb/blog/sonic-the-networking-switch-software-that-powers-the-microsoft-global-cloud/")

FACTS = [
    from_dell("Dell's edition has nine containers, DHCP-relay, Pmon, Snmp, Lldp, Bgp, Teamd, Database, Swss and Syncd, which use the Redis database to work with each other. Its management framework runs in a container of its own.", *_HUB, "2026-12-30"),
    from_dell("SONiC is \"an open source network operating system built on Debian Linux around a containerized architecture\". Dell sells it in three bundles, Enterprise, Cloud and Edge, for PowerSwitch models of the Z, S, N and E series.", *_SHEET, "2026-12-30"),
    from_other("What each container does, the database's tables, and the way of a route: from bgp into the database, from there to swss, back into the database, to syncd and into the chip.", *_ARCH, "2026-12-30"),
    from_other("\"Restarting bgp regenerates FRR from ConfigDB without affecting routing on the ASIC.\" \"The database and syncd containers are exceptions \u2014 restarting them triggers full ASIC reprogramming.\"", *_GSI, "2026-12-30"),
    from_other("Restarting swss restarts syncd too, and syncd then sets the chip up anew. A part of swss needs syncd before it can start.", *_FAQ, "2026-12-30"),
    from_other("A fast restart of the whole switch stops the traffic for about 25 to 30 seconds, a warm one does not, and a cold one stops it until everything runs again. Dell's edition checks a new version against a list before it allows a warm or a fast one.", *_GSI, "2026-12-30"),
    from_other("One faulty container can be replaced by a corrected one \"without data plane downtime\", says Microsoft, which wrote SONiC.", *_MS, "2026-12-30"),
    from_other("Graceful restart, RFC 4724: a neighbour keeps the routes of a restarting switch if that switch had announced the ability to it before. Otherwise it deletes them when the connection breaks.",
               "RFC 4724, Graceful Restart Mechanism for BGP", "https://rfc-editor.org/rfc/rfc4724", "2026-12-31"),
    from_other("A cable from which no LACP message comes for 90 seconds is taken out of its bundle, or after 3 seconds with the short setting. The page is about SonicWall's switches. Teamd sends those messages in SONiC, so a neighbour may act like this while it is away.",
               "SonicWall, switch guide, LACP timeout", "https://www.sonicwall.com/support/technical-documentation/docs/switch-admin_guide/Content/Switch_System_Management/switch-system-management-lacp-timeout.htm", "2026-12-31"),
    worked_out("10 parts. Database, syncd and swss stop the traffic when they restart. 10 - 3 = 7 can go one at a time."),
    illustrative("The table with 40 known places, ten of them behind each of four neighbours. The neighbours have agreed to wait."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellEnterpriseSONiC.md, and why.
CHANGES = [
    "The spec counted nine parts. A Dell page lists those nine and says that its management framework runs in a tenth container, so the ledger adds to ten.",
    "The spec had two parts with everything leaning on them. The project's own FAQ says that restarting swss restarts syncd as well, so there are three, and step 6 of the trace shows two parts away and not one.",
    "The price of step 3, an old map in the chip, has a step of its own: a neighbour goes away in the same minute.",
    "Left open: Dell's own word on which parts may be restarted in service was not found. The twin follows the notes of the project and of one administrator, and says so.",
]
