"""What the DD9410 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's figure for a change of controller.
TAKEOVER_MIN = 10
#: Invented for the story: the night, the hour of the failure, and how long the first backup program waits.
NIGHT_MIN = 480
FAILS_AT_MIN = 120
PATIENCE_MIN = 30

_PAPER = ("Dell PowerProtect Data Domain DD9410 and DD9910, white paper",
          "https://www.dell.com/en-us/infohub/articles/dell-powerprotect-data-domain-dd9410-and-dd9910")
_FEATURES = ("Dell DD OS 8.0 specifications, DD9410 system features",
             "https://www.dell.com/support/manuals/en-us/dd-os-8.0/dd_p_8.0_spec_guide/dd9410-system-features?guid=guid-2641cbc5-0ac1-43f1-bf73-81f1f5d690a9&lang=en-us")
_FAMILY = ("Dell Integrated Data Protection Product Guide, Data Domain high availability features",
           "https://www.dell.com/support/manuals/en-us/vxblock-system-1000/dell_emc_integrated_data_protection_product_guide/data-domain-high-availability-features?guid=guid-36fe4405-8a6a-4127-9742-9d0f398f7e38&lang=en-us")
_REBOOT = ("Dell support article 000506042, how to reboot HA pairs",
           "https://www.dell.com/support/kbdoc/en-us/000506042/how-to-reboot-ha-pairs-downtime-and-no-downtime-approach")
_UPGRADE = ("Dell support article 000009653, OS upgrade guide for HA systems", "https://www.dell.com/support/kbdoc/en-us/000009653")
_MANAGER = ("PowerProtect Data Manager 19.12 Administration Guide, high availability support",
            "https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.12_ag/high-availability-powerprotect-dd-support?guid=guid-34572b78-a6b2-4365-a371-235f717ea179&lang=en-us")

FACTS = [
    from_dell("The DD9410 can be bought alone or as an \"Active-Passive high availability configuration\". The two nodes are joined by four 25 Gb/s ports: two copy "
              "the protected memory across, and two let each node see that the other is alive.", *_PAPER, "2026-12-29"),
    from_dell("A single DD9410 has its five cache drives inside. In a pair they sit in a shelf outside, an FS240. The store holds 186 to 748 TB on its own shelves. Each controller "
              "has two processors of 16 cores and 768 GB of memory.",
              *_FEATURES, "2026-12-29"),
    from_dell("\"Failover within 10 minutes for most operations\", by itself. \"Data Domain Boost applications may take longer than this.\" \"CIFS, DD VTL and NDMP must be "
              "manually restarted.\" Written for the family, not for this model.", *_FAMILY, "2026-12-29"),
    from_dell("\"HA failover does not provide zero downtime.\" Plan about 10 minutes, and about 10 more to change back.", *_REBOOT, "2026-12-29"),
    from_dell("\"The expected file system downtime for each failover is around 10 minutes.\" If a backup program gives up sooner, \"the clients time out and the user must "
              "manually resume workloads\". How long it waits can often be set.", *_UPGRADE, "2026-12-29"),
    from_dell("Backups by Dell's Data Manager that are running when the pair changes over go on.", *_MANAGER, "2026-12-29"),
    worked_out("Eight hours are 480 minutes. A failure after 120 leaves 360, and ten minutes of silence leave 350."),
    from_dell("RAID 6 survives two failed disks, and each shelf has a spare drive that steps in. This protection is separate from the controllers.", *_PAPER, "2026-12-30"),
    worked_out("Both controllers use the same disks in the same room. So a second one doesn't help with a third failed disk in a group, a power cut in the room, or a "
               "backup deleted by mistake."),
    illustrative("The night from midnight to 08:00, the failure at 02:00, a backup program that waits 30 minutes, a person who comes at 08:00, and the two customers on "
                 "the use-case page."),
]

#: What was built differently from product_specs/DellPowerProtectDD9410.md, and why.
CHANGES = [
    "The spec says that whether a job goes on depends on its protocol alone. Dell's upgrade article says that a Boost backup fails too if its program gives up before the "
    "takeover is over. So the twin asks two things of a job: can its protocol wait, and does its program wait long enough.",
    "Dell's product guide adds that Boost applications may take longer than ten minutes. The twin keeps ten as the usual case, says so, and lets the reader try twenty.",
    "The ten minutes are still not stated for this model by name. Three Dell pages give them for the family, and one of them is a current support article.",
    "The night runs from midnight to 08:00 so that the failure falls at 02:00, as in the spec's question.",
    "Dell's drawing of the pair is linked in the spec but was not looked at, so this twin has no picture to compare with.",
]
