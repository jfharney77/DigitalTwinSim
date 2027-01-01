"""What the access zones twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The two firms in the story.
FIRST_FIRM = 600
SECOND_FIRM = 400
#: Numbers that both firms have given to somebody.
USED_TWICE = 50
SHARED_TB = 10
#: Zones on one cluster: the usual limit, and the one for clusters that serve NFS only.
MOST_ZONES, MOST_ZONES_NFS = 50, 500

_IDENTITY = ("Dell, PowerScale OneFS: Authentication, Identity Management, and Authorization",
             "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-authentication-identity-management-and-authorization")
_SMB = ("Dell PowerScale: Design and Considerations for SMB Environments",
        "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h17463-powerscale-design-and-considerations-for-smb.pdf")
_FORUM = ("Dell Community, Impact of having same path for two Access zones", "https://www.dell.com/community/Isilon/Impact-of-having-same-path-for-two-Access-zones/td-p/7125809")

FACTS = [
    from_dell("Each zone has its own part of the folder tree and its own services that say who somebody is. Dell's newer papers call it a multi-tenant access zone.", *_IDENTITY, "2026-12-30"),
    from_dell("If the numbers of users and groups overlap, some users could reach files that weren't meant for them. Dell's advice is to keep the ranges apart.", *_IDENTITY, "2026-12-30"),
    from_dell("What is written on the disk depends on the user. As delivered, OneFS writes the number for somebody who has a real one, for example from a UNIX list. For somebody known only to a "
              "Windows directory it writes a Windows identity.", *_IDENTITY, "2026-12-30"),
    from_dell("Up to 50 zones on a cluster, and up to 500 from OneFS 9.16 if only NFS is used.", *_IDENTITY, "2026-12-30"),
    from_dell("A zone can ask only one Active Directory domain, and Dell recommends at most one of each kind of directory service for a zone.", *_SMB, "2026-12-30"),
    from_dell("Two zones may overlap, and should only where data must be shared. If they ask different directories, Windows identities should be written on the disk and not numbers.", *_SMB, "2026-12-30"),
    from_dell("The zone called System should be kept for running the cluster and not for files.", *_SMB, "2026-12-30"),
    from_dell("In Dell's forum a guide is quoted in 2015: a zone's folder must not be the same as another zone's or lie inside it, apart from System. An answer there says that the rule had "
              "changed before and would change again.", *_FORUM, "2026-12-30"),
    worked_out("600 and 400 make 1,000 people. 50 numbers used twice are 100 people, one in ten. A folder of 10 TB kept twice costs 10 TB more."),
    from_dell("Over NFS in its plain form, called AUTH_SYS, \"the UID will be included in every NFS operation and checked by the server\". Whoever makes an account with the same number on another computer reaches the same files.",
              "Dell PowerScale OneFS: NFS Design Considerations and Best Practices", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-nfs-design-considerations-and-best-practices", "2026-12-31"),
    illustrative("The two firms, their people, the 50 numbers, the folder of 10 TB and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerScaleAccessZones.md, and why.
CHANGES = [
    "The spec asked what is usual on the disk. Dell's paper says it: a real number is written for users who have one, and a Windows identity for users known only to a Windows directory. So "
    "the story's two firms use UNIX lists, and the panel lets the reader change to Windows identities, which puts nobody at risk.",
    "The spec has the overlap as a broken rule. Dell's newer paper on Windows shares says that overlapping zones are supported and should be used only to share data. The twin shows the overlap as "
    "allowed and risky.",
    "Whether OneFS gives a warning when zones overlap wasn't found. The chapter exists in the 9.7 guide, and its text couldn't be read.",
    "In the step with the shared folder the twin counts all 100 people as at risk. That is the most it can be, since only owners of files in that folder are touched, and the text says so.",
    "Each square of people stands for ten.",
]
