"""What the HBA465i twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's count of drives on one card without an expander.
DISKS = 16
#: The story's disks, in TB. Illustrative.
DISK_TB = 4
#: RAID 6 spends two disks on protection and stands two dead ones.
RAID6_SPARE = 2
#: The software in the story keeps everything twice, on two servers.
COPIES = 2

_READ = "2026-12-30"
_LIST = ("Dell article SLN292279, list of PowerEdge RAID controller types", "https://www.dell.com/support/article/SLN292279")
_VSAN = ("Broadcom article 424920, storage controllers for vSAN", "https://knowledge.broadcom.com/external/article/424920")
_FORUM = ("Dell Community, Storage Spaces Direct on R6525, 2022",
          "https://dell.com/community/en/conversations/poweredge-hddscsiraid/storage-spaces-direct-on-r6525/647f9ff4f4ccf8a8de4e39fc")
_CEPH = ("Red Hat Ceph Storage 7, Hardware Guide, general principles",
         "https://docs.redhat.com/en/documentation/red_hat_ceph_storage/7/html/hardware_guide/general-principles-for-selecting-hardware")
_GUIDE = ("Dell HBA355 and HBA350 User's Guide", "https://dl.dell.com/topicspdf/hba355_ug_en-us.pdf")
_R760 = ("PowerEdge R760, US order page", "https://www.dell.com/en-us/shop/ipovw/poweredge-r760")
_RESELL = ("Enterasource, Dell PERC HBA465i 24G front controller", "https://enterasource.com/dell-perc-hba465i-24g-front-hba-controller")
_R770 = ("PowerEdge R770 Technical Guide", "https://www.delltechnologies.com/asset/en-au/products/servers/technical-support/poweredge-r770-technical-guide.pdf")

FACTS = [
    from_dell("The HBA465i has no RAID and no cache. It takes up to 16 drives, SAS at up to 22.5 Gb/s or SATA at 6, and more with an expander.", *_LIST, _READ),
    from_dell("In the same list the PERC H965i has 8 GB of cache, RAID 0, 1, 5, 6, 10, 50 and 60, and the same speeds for these drives. It also takes NVMe drives, and the HBA465i doesn't.", *_LIST, _READ),
    from_other("VMware \"strongly recommends\" for the older form of vSAN that a controller passes the disks through, so that vSAN has \"direct control over individual physical disks\". Read in a copy from 2026-10-26.", *_VSAN, _READ),
    from_other("Red Hat on RAID under its Ceph software: RAID \"duplicates this functionality on the block level and reduces available capacity\".", *_CEPH, _READ),
    from_dell("A customer's words from 2022: behind a RAID controller in a PowerEdge R6525, disks set to non-RAID still showed up as RAID, and Windows Storage Spaces Direct refused them. The thread has no solution.", *_FORUM, _READ),
    from_dell("From the guide of the older HBA355: its drives \"are individual disks that cannot be combined into a RAID volume\". A new card of the same type takes over the firmware and settings of the broken one, and the guide "
              "names no step for bringing disks back in.", *_GUIDE, _READ),
    from_other("A dealer in used parts lists the HBA465i for the R660, R760, R6615, R6625 and R7625.", *_RESELL, _READ),
    from_dell("For the newer R770 Dell's guide names only the outside model, the HBA465e, and RAID controllers inside.", *_R770, _READ),
    from_dell("On Dell's order page for the R760 the outside model, the HBA465e, costs $794.83. No price from Dell was seen for the HBA465i.", *_R760, _READ),
    worked_out("16 disks of 4 TB are 64 TB. RAID 6 spends two of them, 8 TB, and 56 are left. Software that keeps everything twice on two servers leaves each server 32 TB of its own files and 32 TB of copies for the others."),
    from_dell("A RAID controller finds out how the disks belong together \"from the configuration data on the physical disks\". Disks that come from another controller count as foreign until somebody has them taken over. The guide is for the older PERC H830.",
              "Dell PERC 9, H830 User's Guide", "https://dl.dell.com/manuals/all-products/esuprt_ser_stor_net/esuprtl_adapters/poweredge-rc-h830_User%27s%20Guide_en-us.pdf", "2026-12-31"),
    from_other("\"A standard vSAN cluster must contain a minimum of three hosts that contribute capacity to the cluster.\" The story takes three servers for the same reason.",
               "VMware, Planning and Deploying vSAN 8.0, cluster requirements", "https://docs.vmware.com/en/VMware-vSphere/8.0/vsan-planning/GUID-24F074B0-E04C-440E-A1DD-8047E8615485.html", "2026-12-31"),
    illustrative("Disks of 4 TB, full to the brim, three servers with the same disks, and one disk that dies in each picture. Software of this kind usually wants some free room, which is left out here."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellHBA465i.md, and why.
CHANGES = [
    "The same disk dies in all three pictures, so that the three can be compared. The spec has a dead disk only in the second.",
    "The question on the tour is asked about the servers with software above the card, because its answer has to be the signature step. It is the spec's question with the same right answer: the card does nothing.",
    "That nothing is written on the disks was from memory in the spec. The guide of the older HBA355 supports the change of cards. No guide for the HBA465i itself was found, and the twin says so.",
    "The spec's price of $2,399 for the HBA465e was a shop price for the single card. The twin gives the price seen today on the order page of a server, $794.83.",
    "The HBA465i was not seen on an order page of Dell's today. No page says that it has been withdrawn, and Dell's list still has it. The options say so.",
    "Whether a PERC of today can pass disks through so that all such software accepts them is still open.",
]
