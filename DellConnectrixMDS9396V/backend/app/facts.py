"""What the MDS-9396V twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

PORTS = 96
BASE_PORTS = 48
STEP_PORTS = 16
#: Ports in use at the start, and what production grows by.
PRODUCTION, TEST = 60, 20
GROWTH = 8
#: The two small switches a buyer might take instead.
SMALL_BOX = 48

_CISCO = ("Cisco MDS 9396V data sheet",
          "https://www.cisco.com/c/en/us/products/collateral/storage-networking/mds-9300-series-multilayer-fabric-switches/nb-06-mds-9396v-64-gbps-96-port-fiber-ds-cte-en.html")
_DELL = ("Dell Connectrix MDS 64G switch spec sheet",
         "https://www.delltechnologies.com/asset/en-id/products/storage/technical-support/h19458-connectrix-mds-64g-switch-spec-sheet.pdf")
_PAPER = ("Cisco MDS 9000 security white paper", "https://www.cisco.com/web/KR/products/pc/snp/iq/pdf/mds_security_whitepaper16.pdf")
_KB = ("Dell support 000019489, Configuring and managing VSANs",
       "https://www.dell.com/support/kbdoc/000019489/connectrix-cisco-mds-series-configuring-and-managing-vsans")
_FORUM = ("Cisco community, Is moving all active ports to another VSAN disruptive",
          "https://community.cisco.com/t5/storage-networking/is-moving-all-active-ports-to-another-vsan-disruptive/m-p/1726696/highlight/true")

FACTS = [
    from_dell("48 ports at the start, up to 96 in steps of 16, in two rack units. 420 W idle, 650 W with 96 optical modules at half load.", *_DELL, "2026-12-29"),
    from_other("VSANs are \"hardware-based isolated environments with a single physical SAN fabric or switch\". Crossing from one to another, called IVR, needs a license.", *_CISCO, "2026-12-29"),
    from_other("Two power supplies that cover for each other, and one tray of fans. Ports run at 8, 16, 32 or 64 Gb/s.", *_CISCO, "2026-12-29"),
    from_other("\"Each VSAN runs its own set of fabric services\", and a port belongs to a single one. \"Events causing traffic disruptions in one VSAN are contained within that VSAN.\" "
               "Up to 256 on a switch. The paper is older than this switch.", *_PAPER, "2026-12-29"),
    from_other("The same paper advises a VSAN of its own for unused ports, with everything in it forbidden.", *_PAPER, "2026-12-29"),
    from_dell("A port changes sides when it is given another number. To take it out, you put it back into number 1, the one every port starts in.", *_KB, "2026-12-29"),
    from_other("A Cisco employee: changing a server's VSAN is \"a disruptive process for each path you're acting on\". The server has to log in again, as if its cable had been moved to another "
               "switch.", *_FORUM, "2026-12-29"),
    worked_out("60 + 20 + 16 = 96. Eight parked ports given to production make 68 + 20 + 8 = 96. Two switches of 48 leave production 12 ports short while 28 stand free in the other box."),
    illustrative("Which department has how many ports, and which ones. Every port in use on a network is counted as able to feel trouble there. Good rules inside the network make that fewer."),
]

#: What was built differently from product_specs/DellConnectrixMDS9396V.md, and why.
CHANGES = [
    "The spec asked what a server notices when its port moves. A Cisco employee answered that in Cisco's forum: it loses that path and logs in again. So the eight ports in the act are "
    "parked ones with new servers on them, and the slip at the keyboard does hurt the server it hits.",
    "Whether this model carries as many as 256 VSANs was not settled. Cisco's sheet for it gives no number, and the 256 is from the older paper.",
    "The twin counts every port in use as able to feel trouble in its network. That is the most it could be, and the page says so.",
]
