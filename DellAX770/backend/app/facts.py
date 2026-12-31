"""What the AX-770 twin rests on, and how each thing is known. Capacities in terabytes."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The pair in the story.
SERVERS = 2
DRIVES = 8
DRIVE_TB = 4
#: One drive in each server is kept free, so that a lost one can be made up for.
RESERVE = 1
#: Copies of every piece of data: a plain mirror across two servers, and one that is also mirrored inside each.
PLAIN = 2
NESTED = 4

_AX = ("AX System for Azure Local, Dell", "https://www.dell.com/en-us/shop/storage-servers-and-networking-for-business/sf/ax-system-for-azure-local")
_SHEET = ("AX for Azure Local spec sheet, Dell",
          "https://www.delltechnologies.com/asset/fr-ch/products/converged-infrastructure/technical-support/ax-for-azure-local-spec-sheet.pdf")
_CABLE = ("Deployment and operations guide with switchless networking, Dell InfoHub",
          "https://www.dell.com/en-us/infohub/articles/deployment-and-operations-guide-with-switchless-networking")
_KB = ("Calculating Cluster Shared Volume disk size, Dell support",
       "https://www.dell.com/support/kbdoc/da-dk/000227068/calculating-cluster-shared-volume-disk-size?lang=en")
_NESTED = ("Nested resiliency for Azure Local, Microsoft", "https://learn.microsoft.com/en-us/azure/azure-local/concepts/nested-resiliency")
_PLAN = ("Plan volumes on Azure Local, Microsoft", "https://learn.microsoft.com/en-us/azure/azure-local/concepts/plan-volumes")
_TODAY = "2026-12-29"

FACTS = [
    from_dell("The AX-770 is Dell's server for Azure Local with two Intel Xeon 6 processors and NVMe drives only, 245 TB at most.", *_AX, _TODAY),
    from_dell("Up to 16 drives in a server, the largest of 15.36 TB. A cluster has 1 to 16 servers.", *_SHEET, _TODAY),
    from_dell("Two servers can be joined back to back for storage, with no switch between them. Up to four can do without one.", *_CABLE, _TODAY),
    from_dell("Dell's own example for two servers uses the plain mirror: it takes off one drive for each server and halves the rest. The other form isn't mentioned there.", *_KB, _TODAY),
    from_other("\"If two drives fail at the same time, or if a server goes down and a drive fails, volumes that use nested resiliency stay online and accessible\", unlike with a plain mirror.",
               *_NESTED, _TODAY),
    from_other("Four copies, two in each server on different drives. A quarter of the space is usable. A mixed form with parity gives about 35 to 40%.", *_NESTED, _TODAY),
    from_other("It is offered for exactly two servers. A plain mirror cannot be turned into it later: new space is made and the data moved. Each server needs at least four drives.", *_NESTED, _TODAY),
    from_other("Microsoft recommends it for two servers doing real work, and advises keeping one drive for each server free. A plain mirror across two servers gives half the space, and three copies, for three servers or more, a third.", *_PLAN, _TODAY),
    worked_out("2 x 8 x 4 is 64 TB. One free drive in each server is 8. The other 56 hold 14 TB of data four times, or 28 TB twice."),
    worked_out("Data and free room are spread evenly over all drives, so a dead drive takes 3.5 TB of copies and 0.5 TB of free room with it."),
    worked_out("That missing copies are made again while the other server is off is this twin's assumption. The pages describe the free room and not what happens in that hour."),
    from_other("With three copies on three servers, a server and a drive can fail at the same time and the data stays available. Two of three servers failing at once "
               "is too much.",
               "Microsoft, fault tolerance and storage efficiency",
               "https://learn.microsoft.com/en-us/azure/azure-local/concepts/fault-tolerance", "2026-12-30"),
    from_other("A witness is an extra vote kept outside the two servers. When they lose contact, it settles which one goes on. Microsoft requires one for two servers.",
               "Microsoft, cluster and pool quorum",
               "https://learn.microsoft.com/en-us/windows-server/storage/storage-spaces/quorum", "2026-12-30"),
    illustrative("The branch office, the update and the hour in which a drive dies. Drives of 4 TB make round numbers; the nearest size sold is 3.84."),
]

#: What was built differently from product_specs/DellAX770.md, and why.
CHANGES = [
    "The spec asked whether Dell's setup offers the form with four copies. Dell's support page works out space for two servers with the plain mirror and does not mention the other, so the twin says that "
    "somebody has to choose it. Dell's setup program itself was not seen.",
    "The question is asked with the four copies already in place, because the page shows that state. The case of the plain mirror comes two steps later.",
    "What the server does with its free room while the other is off was not settled. Step 4 of the act says that it is assumed.",
]
