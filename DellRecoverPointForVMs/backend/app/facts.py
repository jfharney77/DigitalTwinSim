"""What the RecoverPoint for VMs twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out, worked_out  # noqa: F401

#: Invented for the story.
JOURNAL_GB = 100
NORMAL_DAY_GB = 20
HEAVY_DAY_GB = 80
#: The part of the journal kept for what a test writes: a fifth, from an old answer on Dell's forum.
TEST_SHARE = 0.20
#: Dell's defaults for a new copy.
DEFAULT_JOURNAL_GB = 10
DEFAULT_LAG_S = 25

_COPIES = ("Dell RecoverPoint for VMs 6.0.3 Product Guide, Copies",
           "https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/copies?guid=guid-497d7042-fc3b-4735-9308-11b7dee9d31b&lang=en-us")
_SNAPSHOTS = ("Dell RecoverPoint for VMs 6.0.3 Product Guide, Snapshots",
              "https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_product_guide_6_0_3/snapshots?guid=guid-0ec4c1a8-f799-4a39-9de6-66b4402e5747&lang=en-us")
_PROTECT = ("Dell RecoverPoint for VMs 6.0.3 Administrator's Guide, Protect a VM in a new group",
            "https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp4vms_vsphere_html5_admin_guide_6_0_3/protect-a-vm-in-a-new-group?guid=guid-1344bd56-a1d4-46e6-8e10-724d29d3c5da&lang=en-us")
_TEST = ("Dell RecoverPoint for VMs Administrator's Guide, Test a copy",
         "https://www.dell.com/support/manuals/en-us/recoverpoint-for-virtual-machines/rp_p_rp4vms_vsphere_html5_administrators_guide/test-a-copy?guid=guid-c83b7d8f-5f47-4745-9040-9e72da6b222a&lang=en-us")
_RETENTION = ("Dell support article 000208357, retention policy keeps older snapshots",
              "https://www.dell.com/support/kbdoc/en-us/000208357/recoverpoint-for-virtual-machines-retention-policy-keeps-older-snapshots")
_FORUM = ("Dell Community, RecoverPoint for VM image access log",
          "https://www.dell.com/community/en/conversations/recoverpoint/recoverpoint-for-vm-image-access-log/647f51cef4ccf8a8deae3c38")
_OLD_GUIDE = ("RecoverPoint for VMs 5.2 Administrator's Guide",
              "https://www.delltechnologies.com/asset/en-us/products/storage/technical-support/docu89973.pdf")
_PRODUCT = ("Dell, RecoverPoint for Virtual Machines", "https://www.dell.com/en-us/lp/dt/data-protection-suite-recoverpoint-for-virtual-machines")

FACTS = [
    from_dell("The journal \"receives successive writes that are written to production\". Because their order is kept, writes can be applied or undone \"so that the copy "
              "image can reflect any point in time\".", *_COPIES, "2026-12-29"),
    from_dell("In version 6.0.3 a new copy gets a journal of 10 GB and may lag by 25 seconds, unless changed. \"The larger the copy journal, the more history can be "
              "saved.\"", *_PROTECT, "2026-12-29"),
    from_dell("\"It uses the entire Journal to keep as many snapshots as possible.\" The retention setting is a minimum and not a cap.", *_RETENTION, "2026-12-29"),
    from_dell("A copy can be opened at a moment you choose, for a test. What the test writes goes to a log, and when the log is full \"all writes to the copy fail\".",
              *_TEST, "2026-12-29"),
    from_dell("That log is by default 20% of the journal, according to one answer on Dell's forum from March 2015.", *_FORUM, "2026-12-29"),
    from_dell("Older history can be merged, for example into one point a day, so that a longer history fits.", *_SNAPSHOTS, "2026-12-29"),
    from_dell("Merging is an option that has to be selected, and it leaves the last two days alone unless changed. A required window can be set, and \"you will be "
              "notified if the current window is less than the required window\". Read in the guide for version 5.2.", *_OLD_GUIDE, "2026-12-29"),
    from_dell("It protects virtual machines that run on VMware.", *_PRODUCT, "2026-12-27"),
    worked_out("A journal of 100 GB with a fifth kept for tests holds 80 GB of writes. At 20 GB a day that is four days, and at 80 GB a day it is one."),
    from_other("A piece of software in the VMware host copies each write. Virtual helper machines, called vRPAs, pass the copies on. One helper can both send and "
               "receive.",
               "Futurum Group, Dell RecoverPoint product brief",
               "https://futurumgroup.com/wp-content/uploads/documents/EGL1_Dell_RecoverPoint-2.pdf", "2026-12-30"),
    illustrative("The journal of 100 GB, days of 20 and 80 GB, the week of the story, and the two customers on the use-case page. Real journals can also "
                 "compress what they hold, which the twin leaves out."),
]

#: What was built differently from product_specs/DellRecoverPointForVMs.md, and why.
CHANGES = [
    "The spec asked whether merging old history is on by default. Dell's guide for 5.2 has it as an option to select, so step 5 loses whole days, as drawn.",
    "The 10 GB and the 25 seconds were read again in the guide for 6.0.3 and still hold.",
    "Dell's guide has a warning for a history that has become shorter than required. The spec did not know it. It is in the last step, in the options and in the tour.",
    "The share kept for tests still rests on one forum answer from 2015. No Dell guide read gives it as a number.",
    "The story runs from Monday to Saturday, so that the deleted table of step 4 is itself out of reach in step 5.",
    "Dell's drawing of the parts was not found, so this twin has no picture to compare with.",
]
