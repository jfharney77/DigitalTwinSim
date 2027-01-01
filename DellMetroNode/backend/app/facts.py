"""What the metro node twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The story's data, and the share of it on both arrays when the mirror is still growing.
DATA_TB = 100
HALFWAY = 0.4
#: Servers whose storage is moved behind the metro node, and how often arrays are replaced.
SERVERS = 3
YEARS_BETWEEN = 5
#: The smallest metro node, in rack units and machines.
RACK_UNITS = 6
MACHINES = 2

_SHEET = ("Dell metro node spec sheet, H18593", "https://www.delltechnologies.com/asset/en-ie/products/storage/technical-support/h18593-metro-node-ss.pdf")
_GUIDE = ("Dell Metro node 9.1 Product Guide, Metro node overview",
          "https://www.dell.com/support/manuals/en-us/dell-mn-216/mn_p_product_guide_9.1/metro-node-overview?guid=guid-d39e7876-74f8-48f1-b3fc-971064bda7a5&lang=en-us")
_ORACLE = ("Dell PowerStore, metro node with Oracle", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-metro-node-with-oracle")
_ADMIN = ("Dell metro node Administrator Guide", "https://dl.dell.com/topicspdf/dell-emc-metro-node_Administrator-Guide6_en-us.pdf")
_FORUM = ("Dell Community, using VPLEX for a storage upgrade", "https://www.dell.com/community/en/conversations/vplex/using-vplex-for-storage-upgrade/647f793df4ccf8a8de7549e4")
_CUT = ("Dell Community, VPLEX encapsulation", "https://www.dell.com/community/en/conversations/vplex/vplex-encapsulation/647f565ef4ccf8a8de037796")
_BRIEF = ("Dell metro node solution brief, H19316", "https://www.delltechnologies.com/asset/en-ie/products/storage/briefs-summaries/h19316-metro-node-appliance-sb.pdf")
_ARTICLES = ("Dell support, articles for the metro node mn-216", "https://www.dell.com/support/product-details/en-ca/product/dell-mn-216/resources/articles")
_EOL = ("Dell, end-of-life security support policy for storage", "https://www.dell.com/support/kbdoc/en-us/000208328")
_DATES = ("EOSL.date, Dell metro node", "https://eosl.date/storage/san-storage/vendor/dell-emc/metro-node/")

FACTS = [
    from_dell("\"Move data non-disruptively between Dell storage arrays and non-Dell storage arrays without any downtime for the host.\" \"The virtual volumes retain the same identities, and the same access goes to the "
              "host.\"", *_GUIDE, "2026-12-30"),
    from_dell("\"Deploying metro node after the Oracle database is in production will cause an application outage.\" Across two sites the links may take 5 ms at most, there and back. Writes go through to the disks before "
              "they are confirmed.", *_ORACLE, "2026-12-30"),
    from_dell("Model mn-216: two machines in 6U or four in 14U, which bring two network switches along. With two there are eight ports of 32 gigabits to the servers and eight to the arrays. PowerMax, PowerStore, Unity XT, PowerVault and many other makers' arrays may "
              "stand behind it.", *_SHEET, "2026-12-30"),
    from_dell("Up to 12,000 storage volumes, of 64 TB at most each.", *_SHEET, "2026-12-30"),
    from_dell("Renewing storage is one of the uses that Dell names for it.", *_BRIEF, "2026-12-29"),
    from_dell("\"All device migrations are synchronous.\" A migration can be paused or canceled until it is committed.", *_ADMIN, "2026-12-30"),
    from_dell("A move is a mirror for a time: \"the commit step detaches the source leg of the RAID 1\". From a thread about VPLEX, the product before it.", *_FORUM, "2026-12-30"),
    from_dell("Putting an existing disk behind it begins with \"Bring down host and native LUN access\". The data stay where they are, but the disk gets a new identity, so the server has to take it in again. Also about VPLEX.",
              *_CUT, "2026-12-30"),
    from_dell("Dell's list of storage that is no longer sold, last changed on September 9, 2026, does not name the metro node.", *_EOL, "2026-12-30"),
    from_dell("Security updates for it came out in August 2026.", *_ARTICLES, "2026-12-30"),
    from_other("The older models mn-114 and mn-215 have an end-of-life date, in 2024 and 2025. For the mn-216 there is none.", *_DATES, "2026-12-30"),
    worked_out("Each renewal without the metro node costs every server one interruption. With it there is one for each server in all, on the first day. Three servers and three renewals: 9 against 3."),
    from_other("VMware's Storage vMotion moves the disks of virtual machines from one array to another \"without virtual machine downtime\". A server whose storage is all virtual may need no metro node for a renewal.",
               "VMware vSphere 8.0, migrating virtual machines", "https://docs.vmware.com/en/VMware-vSphere/8.0/vsphere-vcenter-esxi-management/GUID-AB266895-BAA4-4BF3-894E-47F99DC7B77F.html", "2026-12-31"),
    from_dell("A new PowerStore can join an existing cluster and take over volumes in a way that is \"non-disruptive and transparent to the host\". Then the old one can be removed from the cluster.",
               "Dell PowerStore, clustering and high availability", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-clustering-and-high-availability", "2026-12-31"),
    illustrative("100 TB, three servers, a renewal every five years, the days and times in the story, and the two customers on the use-case page. No Dell page read says how much time the way through the metro node adds to a request."),
]

#: What was built differently from product_specs/DellMetroNode.md, and why.
CHANGES = [
    "The spec asked whether it is still sold. Dell's list of withdrawn storage doesn't name it, the current spec sheet offers the mn-216, and only the two older models have end dates. Dell's full list is a spreadsheet that could "
    "not be opened here, so ask Dell before an order.",
    "The interruption on the first day was inferred in the spec. A Dell paper now says it for a database, and a forum answer describes the steps for the product before it.",
    "A disk can be taken over with its data on it. That was an open question, and the same forum answer settles it for the product before it.",
    "A sixth step was added on the day after, because the price of the last interruption is that every request goes through the two machines from then on.",
    "The tour asks what the servers do when the old array goes. The spec's question, when the interruption falls, would already be answered by the counter on the map.",
    "The panel asks when the old array may go, and its answer counts the interruptions over several renewals. That is where the gain begins, which one renewal can't show.",
]
