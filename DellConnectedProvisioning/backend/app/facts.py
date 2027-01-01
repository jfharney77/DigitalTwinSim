"""What the Connected Provisioning twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's average customer image, in gigabytes: Windows, and the company's own programs.
WINDOWS_GB = 10
PROGRAMS_GB = 7
TOTAL_GB = WINDOWS_GB + PROGRAMS_GB
#: The part that belongs to one person and can only come once that person signs in.
PERSONAL_GB = 0.5
COMMON_GB = PROGRAMS_GB - PERSONAL_GB
#: Microsoft's limit between the factory's part and the user's part.
LIMIT_MONTHS = 6
LINE_MBITS = 50

_SHEET = ("Dell, Connected Provisioning data sheet",
          "https://www.delltechnologies.com/en-bh/collaterals/unauth/data-sheets/services/connected-provisioning-data-sheet.pdf")
_PAGE = ("Dell, Connected Provisioning", "https://www.dell.com/en-us/lp/connected-provisioning")
_BLOG = ("Dell, Autopilot White Glove Comes of Age", "https://www.dell.com/en-au/blog/autopilot-white-glove-comes-of-age/")
_TERMS = ("Dell, ProDeploy Suite for PCs, service description", "https://i.dell.com/sites/csdocuments/Legal_Docs/en/pro-deploy-suite-for-pcs-sd-en.pdf")
_MS = ("Microsoft Learn, Windows Autopilot for pre-provisioned deployment", "https://learn.microsoft.com/en-us/autopilot/pre-provision")

FACTS = [
    from_dell("In its factory Dell loads Windows and drivers, registers and enrolls each PC, and adds programs, updates, rules and security settings. The user finishes with \"just a few keystrokes\".",
              *_SHEET, "2026-12-30"),
    from_dell("\"Productive in minutes, not hours.\" That is Dell's claim, and the page gives no measurement and no limit on storage.", *_PAGE, "2026-12-30"),
    from_dell("The average image customers asked for was 17 GB: about 10 GB of Windows and 7 GB of programs. The post is from about 2020.", *_BLOG, "2026-12-30"),
    from_dell("Loading a PC this way in Dell's building must not take longer than four hours.", *_TERMS, "2026-12-30"),
    from_other("\"Run the user flow within six months after the technician flow finishes.\" Later, certificates may no longer be valid, and programs then report errors.", *_MS, "2026-12-30"),
    from_other("The user's part should also not start sooner than 90 minutes after the factory's. It brings the rules and programs meant for that person.", *_MS, "2026-12-30"),
    from_other("A PC that was prepared this way can't enroll a second time until somebody deletes its old record in Microsoft Intune.", *_MS, "2026-12-30"),
    worked_out("Gigabytes times 8,000, divided by the megabits a second and by 60, are minutes: 1.3 for 0.5 GB at 50 Mb/s, and 18.7 for 7 GB. For 500 laptops 7 GB each are 3.5 TB."),
    illustrative("0.5 GB for the personal part, and a free home line of 50 Mb/s. Installing takes longer than the download that is counted here."),
    illustrative("A laptop that waited too long is set back to Windows and loads all programs at home. Microsoft only says that programs may fail, so this is the worse case. That Dell's service is bound to the six "
                 "months is inferred from its use of Autopilot; other management programs may have other limits."),
    illustrative("The three customers on the use-case page."),
]

#: What was built differently from product_specs/DellConnectedProvisioning.md, and why.
CHANGES = [
    "The act has six steps and not five: the months on the shelf are a step of their own, because nothing moves then and that is the trap.",
    "The question on the tour is how much still comes over the home line, because it stands right before the beat that answers it. The spec's question about the cupboard became the text of the next beat.",
    "New since the spec: Microsoft says that an old record has to be deleted before the laptop can enroll again, so the late laptop also needs somebody in the company's IT. The twin says so.",
    "New since the spec: Dell allows up to four hours for the loading in its factory. So the minutes here are download time and no promise about the morning.",
    "Open: Dell's own pages give no longest time on the shelf. The six months are Microsoft's.",
]
