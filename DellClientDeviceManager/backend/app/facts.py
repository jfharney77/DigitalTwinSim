"""What the Dell Client Device Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented company.
PCS = 1000
FIRST = 50
REST = PCS - FIRST
WAIT_DAYS = 14
#: One PC in this many hundredths breaks on the faulty update.
FAULT_PERCENT = 12
#: When IT blocks the faulty update.
BLOCK_DAY = 2
#: Dell's range for the waiting rule.
MAX_WAIT_DAYS = 45

_ARTICLE = ("Dell, What is Dell Client Device Manager", "https://www.dell.com/support/kbdoc/en-in/000256137/dell-client-device-manager")
_RULES = ("Dell, Reference for Dell Client Device Manager Group Policy Objects",
          "https://www.dell.com/support/kbdoc/en-bd/000302110/reference-for-dell-client-device-managers-group-policy-objects-and-admx-configurations")
_BLOCKING = ("Dell Client Device Manager User's Guide, Locally blocking specific software updates",
             "https://www.dell.com/support/manuals/en-us/dell-client-device-manager/dell_client-device-manager-v1_0_ug/locally-blocking-specific-software-updates-in-dcdm?guid=guid-16644c1e-8c25-4ffb-9009-2297594374c8&lang=en-us")
_RESTORE = ("Dell Client Device Manager User's Guide, Advanced Driver Restore",
            "https://www.dell.com/support/manuals/en-us/dell-client-device-manager/dell_client-device-manager-v1_0_ug/advanced-driver-restore-for-windows-reinstallation?guid=guid-3a42a0ac-56db-4480-a1f3-4ba9c1724547&lang=en-us")
_BROCHURE = ("Dell Client Device Manager brochure",
             "https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/educational-training/dell-client-device-manager-brochure.pdf")

FACTS = [
    from_dell("One program takes over the work of Dell Command Update and Dell Trusted Device. It is downloaded from Dell's support page and runs on "
              "Dell's business PCs with Intel or AMD chips, not yet with Qualcomm chips.", *_ARTICLE, "2026-12-30"),
    from_dell("A rule for the PCs reads \"Show Updates Older Than [X] Days\" and takes 0 to 45. Another switches rings on. Security, critical, "
              "recommended and optional updates can each be included or left out. The list doesn't say that the days can differ by kind.", *_RULES, "2026-12-30"),
    from_dell("A blocked update is skipped when a PC looks for updates and when it installs them, and that is written to a log.", *_BLOCKING, "2026-12-30"),
    from_dell("The guide's driver restore puts drivers on a newly installed Windows. It is not described as a way back to an older driver.", *_RESTORE, "2026-12-30"),
    from_dell("\"Fast/Slow ring settings\", and updates pause while a Teams, Zoom or Avaya call is running.", *_BROCHURE, "2026-12-30"),
    worked_out("12% of 1,000 PCs are 120, and 12% of 50 are 6. Waiting costs 950 PCs times 14 days, which is 13,300 days on which a PC lacks an update that exists."),
    from_other("Microsoft's own example for Windows updates has three rings that wait 0, 5 and 10 days.",
               "Microsoft Learn, Use Group Policy to configure Windows Update for Business", "https://learn.microsoft.com/en-us/windows/deployment/update/waas-wufb-group-policy", "2026-12-31"),
    illustrative("The two rings here wait 0 and 14 days. Dell's pages name a fast and a slow ring and don't say how many days either has."),
    illustrative("The company of 1,000 PCs, the first group of 50, the 14 days, the fault that hits 12%, and the call on the second day."),
]

#: What was built differently from product_specs/DellClientDeviceManager.md, and why.
CHANGES = [
    "After IT blocks the update the spec counted all 1,000 PCs as without it. Dell's guide says a blocked update is skipped, not removed, so the 44 healthy PCs "
    "of the first group keep it and only the six are repaired by hand.",
    "The spec thought of the guide's driver restore for bringing the six back. That function is for a newly installed Windows, so the twin says IT does it by hand.",
    "Whether a security repair can skip the waiting days is still open. Dell's list has one number of days and doesn't mention an exception, and the twin says so.",
    "The large group is drawn with five PCs to a square, because 950 squares would be too small to see.",
]
