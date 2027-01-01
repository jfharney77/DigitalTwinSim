"""What the Server Configuration Profile twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented fleet.
SERVERS = 20
DRIFTED = 4
HOURS_BY_HAND = 1

_CLONING = ("Dell, Server Cloning using Server Configuration Profiles",
            "https://dl.dell.com/manuals/common/dellemc-server-cloning-using-server-config-profile.pdf")
_REFERENCE = ("Dell, Server Configuration Profiles Reference Guide", "https://dl.dell.com/manuals/common/dellemc-server-config-profile-refguide.pdf")
_ARTICLE = ("Dell, How to configure, manage and deploy server profiles from the iDRAC console",
            "https://www.dell.com/support/kbdoc/en-us/000188050/how-to-configure-manage-and-deploy-server-profiles-from-the-idrac-console?lang=en")
_ANSIBLE = ("Ansible, module idrac_server_config_profile", "https://docs.ansible.com/projects/ansible/latest/collections/dellemc/openmanage/idrac_server_config_profile_module.html")

FACTS = [
    from_dell("\"Setting RAIDresetConfig to True is destructive and will erase all virtual disks on the controller.\"", *_REFERENCE, "2026-12-30"),
    from_dell("In a file written as a clone, \"Virtual Disk creation action is set to CreateAuto, and ResetConfig is set to True\". In an ordinary export the same entries are set so that nothing is erased.",
              *_CLONING, "2026-12-30"),
    from_dell("Clone and replacement files \"are potentially 'data destructive' and should be used with awareness of the potential impacts to the target server\".", *_CLONING, "2026-12-30"),
    from_dell("\"Single file that holds configuration value for BIOS, iDRAC, NIC, Alerting, and RAID configuration.\" \"Remove RAID Config unless you want to include it on purpose.\"", *_ARTICLE, "2026-12-30"),
    from_dell("Dell's three kinds: basic, \"non-destructive\"; clone, \"golden image to deploy\"; replacement, \"rarely used\", for putting one server in the place of another. Passwords go along only on request, as hashes.",
              *_ARTICLE, "2026-12-30"),
    from_dell("A preview checks the file against a server. It \"will not cause any reboots or application of the settings\".", *_CLONING, "2026-12-30"),
    from_dell("A restart is needed only if the file holds settings that require one. Settings of the iDRAC itself do not. For an orderly shutdown the import waits five minutes by default.", *_REFERENCE, "2026-12-30"),
    from_dell("A clone leaves out the addresses of the network cards, and it keeps the sign-in details. \"Duplication of this information may cause a conflict on the network.\"", *_CLONING, "2026-12-30"),
    from_other("The same file can be sent to many servers by a script. One can choose which parts are applied.", *_ANSIBLE, "2026-12-29"),
    worked_out("20 servers at one hour each are 20 hours by hand. With the file it is one hour and 19 imports. The file in full on the 4 that have drifted: 4 right again, and 4 empty."),
    worked_out("The file says that the disk controller is to be reset. It does not say \"if it differs\". So the disks are erased even when they were already put together as the file wants them. This follows from Dell's sentence on "
               "RAIDresetConfig; no test of it was read."),
    illustrative("Twenty servers, an hour each by hand, four that drift, a backup from the same night, and the two customers on the use-case page. The new servers get the operating system and their data after step 2."),
]

#: What was built differently from product_specs/DellServerConfigurationProfile.md, and why.
CHANGES = [
    "The spec asked whether a RAID that already matches is left alone. Dell's guide says that the entry for a reset erases all virtual disks on the controller, and a clone file has that entry set. So step 4 needs no extra condition.",
    "The danger belongs to the clone and replacement files, not to every profile. An ordinary export doesn't erase, and the page and the panel say so.",
    "The spec asked what the preview shows. Dell says it checks the file against the server and changes nothing. No page read says that it warns of data that would be lost, and the page says that too.",
    "A second row of twenty squares shows the data on the servers. In step 4 the settings are all green and the data are not, which a single row could not show.",
]
