"""What the static rails twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's matrix for an R760 in a rack with square holes: shortest and longest distance between the posts, and the depth of the rail, in mm.
SLIDING, COMBO, STATIC = (685, 868), (609, 931), (608, 879)
SLIDING_DEEP, STATIC_DEEP = 766, 622
#: The invented racks: distance between front and rear posts, or None for two posts, and how many servers.
DEEP_MM, SHALLOW_MM = 740, 620
RACKS = (("deep", DEEP_MM, 8), ("shallow", SHALLOW_MM, 2), ("two-post", None, 2))
SERVERS = sum(n for _, _, n in RACKS)
#: Cables on each server, the same number as in the twin of the cable management arm.
CABLES = 10

_MATRIX = ("Dell, Rail Sizing and Rack Compatibility Matrix",
           "https://www.delltechnologies.com/asset/en-us/services/services-for-isg-products/announcements-communications/dell-technologies-enterprise-systems-rail-sizing-and-rack-compatibility-matrix.pdf")
_KB = ("Dell, Rack Rail Types for Installation, Static Rails vs. Sliding Rails", "https://www.dell.com/support/kbdoc/en-us/000139234/server-rack-rails-information-and-resources")
_STATIC = ("Dell, ReadyRails 2U Static Rails for 2/4-Post Racks, 770-BEBQ", "https://www.dell.com/en-us/shop/p/APD/770-BEBQ/")
_SMALL = ("Dell, ReadyRails 1U Static Rails for 2/4-Post Racks, 770-BBIC", "https://www.dell.com/en-us/shop/p/APD/770-BBIC/")
_SLIDING = ("Dell, 2U B21 Sliding Rails, 770-BFGM", "https://www.dell.com/en-us/shop/p/APD/770-BFGM/")
_FAN = ("Dell, How to Replace Fan for PowerEdge R740", "https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-replace-fan-for-poweredge-r740/6079783018001")
_PAPER = ("Dell, R730 and R730xd Cabling White Paper", "https://i.dell.com/sites/doccontent/shared-content/data-sheets/Documents/R730_R730xd_Cabling_White_Paper.pdf")
_READ = "2026-12-30"

FACTS = [
    from_dell("Sliding rails \"allow a system to be fully extended out of the rack for service\". Static rails \"typically do not support the ability to service the system in the rack\", and the cable arm doesn't fit them.", *_MATRIX, _READ),
    from_dell(f"For an R760 in a rack with square holes the posts may stand {SLIDING[0]} to {SLIDING[1]} mm apart with sliding rails, {STATIC[0]} to {STATIC[1]} mm with static ones, and {COMBO[0]} to {COMBO[1]} mm with a third kind, the combo rail.",
              *_MATRIX, _READ),
    from_dell(f"The combo rail also lets a server come all the way out. It and the sliding rail need {SLIDING_DEEP} mm behind the front posts, the static one {STATIC_DEEP} mm.", *_MATRIX, _READ),
    from_dell("In a rack with two posts only the static rail is marked as fitting. The screws for it are not in the box.", *_MATRIX, _READ),
    from_dell("The versions of the R670 and R770 with their sockets at the front, called Cold Aisle, are listed with static rails only.", *_MATRIX, _READ),
    from_dell("Static rails hold a server \"without an option to move them after installation\". If another server is mounted directly above, \"the system has to be unmounted for any work on the server hardware\".", *_KB, _READ),
    from_dell("The static kit for 2U servers costs $99.00 and is listed for the R760, the R770 and others. It fits racks with two or four posts.", *_STATIC, _READ),
    from_dell("The static kit for 1U servers costs $66.83. Its page says that it can't be serviced in the rack and doesn't take the cable arm.", *_SMALL, _READ),
    from_dell("The sliding kit for 2U servers costs $119.00.", *_SLIDING, _READ),
    from_dell("On an R740 the fans are \"hot swappable\", one at a time while it is on. The steps on the same page begin with switching it off, so ask the guide for your own server.", *_FAN, _READ),
    from_dell("Without a cable arm a server has to be switched off and freed of its cables before it is pulled out. The paper is for the R730.", *_PAPER, _READ),
    worked_out(f"{DEEP_MM} mm lie between {SLIDING[0]} and {SLIDING[1]}, and {SHALLOW_MM} mm don't. {SHALLOW_MM} mm lie within the ranges of the static and the combo rail. So sliding rails find a place for 8 of {SERVERS} servers and static ones for all."),
    worked_out(f"A combo rail in the shallow rack reaches {SLIDING_DEEP - SHALLOW_MM} mm past its rear posts, so there has to be room behind."),
    illustrative(f"The three racks, their {SERVERS} servers of the R760's size, {CABLES} cables on each, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerEdgeStaticRails.md, and why.
CHANGES = [
    "Dell's matrix has a third kind for the R760, the combo rail. It slides and also fits 620 mm between the posts. So the shallow rack is not lost to sliding, and on the last step it gets combo rails where the spec replaced the rack.",
    "Only the rack with two posts really forces the static rail. The page says so.",
    "The spec has the server above switched off and taken out as well. Dell's sentence says that the server itself has to come out when another lies directly above it. So one server stops and not two.",
    "Whether a fan may be changed while the server runs differs from model to model, as in the twin of the cable arm. The text says so, and no model is promised.",
    "The prices, unknown in the spec, were found: $99.00 for the static kit and $119.00 for the sliding one.",
    "Open: why the servers with their sockets at the front get only static rails. The matrix gives no reason.",
]
