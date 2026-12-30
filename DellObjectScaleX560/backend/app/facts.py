"""What the ObjectScale X560 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The machine room of the story: 24 nodes of a size Dell sells.
NODES = 24
NODE_TB = 96
RAW_TB = NODES * NODE_TB
FEWEST_NODES = 5

#: Inside one building, data is cut into 12 pieces and 4 more are added.
PIECES, SPARE_PIECES = 12, 4

#: Raw disk for each byte stored, by number of sites, as Dell prints it.
DELL_OVERHEAD = {1: 1.33, 2: 2.67, 3: 2.00, 4: 1.77, 5: 1.67, 6: 1.60, 7: 1.55, 8: 1.52}

_ECS = ("Dell ECS 3.5 Administration Guide, ECS data protection",
        "https://www.dell.com/support/manuals/en-us/ecs-appliance-/ecs_p_adminguide_3_5_0_1/ecs-data-protection?guid=guid-50b2aed0-96e1-4df0-bae0-9f6f813d6b3d&lang=en-us")
_FAQ = ("Dell Info Hub, ObjectScale technical FAQ", "https://www.dell.com/en-us/infohub/articles/dell-objectscale-technical-faq")
_BEST = ("Dell Info Hub, ObjectScale best practices", "https://www.dell.com/en-us/infohub/articles/dell-objectscale-best-practices")
_EVEN = ("Dell support article 000009497, Storage efficiency", "https://www.dell.com/support/kbdoc/en-in/000009497/ecs-storage-efficiency")
_HA = ("Dell ECS High Availability Design paper", "https://www.delltechnologies.com/asset/en-in/products/storage/industry-market/h16344-ecs-high-availability-design.pdf")
_OVERVIEW = ("Dell Info Hub, ObjectScale overview and architecture", "https://www.dell.com/en-us/infohub/articles/dell-objectscale-overview-and-architecture-1")
_SHEET = ("Dell ObjectScale spec sheet", "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/objectscale-spec-sheet.pdf")
_SHOP = ("Dell, ObjectScale product page", "https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/objectscale")

FACTS = [
    from_dell("Raw disk needed for each byte stored, for one to eight sites: 1.33, 2.67, 2.00, 1.77, 1.67, 1.60, 1.55, 1.52. The guide is for ECS 3.5, the earlier name of this software.",
              *_ECS, "2026-12-29"),
    from_dell("With more than two sites and \"Replicate to All Sites\" off, copies are mixed (XOR) \"to reduce overhead significantly\". At most eight sites. While a site is down some listings and "
              "writes may be interrupted. Cutting data in 12 and 4 needs five nodes, in 24 and 2 at least 14.", *_FAQ, "2026-12-29"),
    from_dell("A third site mixes what was written at two others, and a program that writes at one site only gets nothing from it. \"Replicate to all sites\" is off by default. Keep the total under "
              "80% full: at 90% the pool stops taking writes. (Read in a stored copy from 23 December.)", *_BEST, "2026-12-29"),
    from_dell("\"To obtain the lower overhead, the same amount of data must be written at each site.\"", *_EVEN, "2026-12-29"),
    from_dell("When a site is lost, the site that holds the mix fetches the other parts from their own sites and works the lost part out again. This takes longer the more sites there are. (A paper "
              "on ECS, read in a stored copy.)", *_HA, "2026-12-29"),
    from_dell("Inside a site data is cut into 12 pieces with 4 more for protection. Newer releases also offer 24 and 4, and 24 and 2.", *_OVERVIEW, "2026-12-29"),
    from_dell("X560: 2U nodes on the PowerEdge R760xd2, with 6, 12 or 24 disks and 48 to 576 TB each, one 1.6 TB cache drive, 256 GB of memory, two 1,400 W supplies and 25 GbE. At least five nodes. "
              "(Read in a stored copy.)", *_SHEET, "2026-12-29"),
    from_dell("Beside the X560 there are the XF960, all flash, and the X7700 with up to 102 disks in a node. No prices, only \"Contact Sales\". (Read in a stored copy from 14 December.)",
              *_SHOP, "2026-12-29"),
    worked_out("24 nodes of 96 TB are 2,304 TB. Twelve pieces of 16 are data, so one building holds 1,728. Two keep a whole copy and hold 864. With three, each keeps the other two mixed, and "
               "1,152 fit. With four, 1,296. Raw divided by data gives 1.33, 2.67, 2.00 and 1.78. Dell prints the last one as 1.77."),
    worked_out("With one of four buildings gone, 1,728 TB of disk are left. Keeping 1,296 TB safe in three places takes 2,592, so 864 are missing until a fourth building stands."),
    illustrative("24 nodes of 96 TB, drawn as 24 disks of 4 TB each, and new data coming in evenly at every building. All sizes are for full disks. A real cluster is kept under 80% full."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellObjectScaleX560.md, and why.
CHANGES = [
    "The ledger has a fourth row for disks that burned. The spec left the last step at the numbers of the plan, which would have shown 1,296 TB on disks that no longer exist.",
    "Reading a lost building's data by asking the others was the spec's own inference. A paper of Dell's on ECS describes it, so the twin now cites that. In the last step there were four buildings, so "
    "three are asked and not two.",
    "The table of overheads is still the one from the ECS 3.5 guide. Dell's papers on ObjectScale describe the same mixing, and no table could be read in them.",
    "The panel under the map adds a case the spec only mentions: everything written in one building. There a third building makes less room and not more.",
    "The squares in the drawing stand for 12 TB each, and in the step with three buildings two of the three colours are rounded by a third of a square.",
    "No picture of the node is shown, because no address of one was confirmed.",
]
