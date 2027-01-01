"""What the Dell Management Portal twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The company in the story. Illustrative.
PCS = 1000
WITH_OLD_PASSWORD = 100
SOLD = 50
#: One square of the map stands for this many PCs.
PER_SQUARE = 10

_READ = "2026-12-30"
_BROCHURE = ("Dell Management Portal brochure",
             "https://delltechnologies.com/asset/en-ie/solutions/business-solutions/educational-training/dell-management-portal-brochure.pdf")
_PAPER = ("Dell Management Portal technical paper, August 2024",
          "https://www.delltechnologies.com/asset/da-dk/solutions/business-solutions/technical-support/dell-management-portal-technical-paper.pdf")
_ENDPOINT = ("Dell Command | Endpoint Configure for Microsoft Intune, white paper",
             "https://www.delltechnologies.com/asset/da-dk/solutions/business-solutions/industry-market/dell-command-endpoint-configure-for-microsoft-intune-white-paper.pdf")
_ARTICLE = ("Dell Command | Endpoint Configure for Microsoft Intune, support article",
            "https://www.dell.com/support/kbdoc/en-us/000214308/dell-command-endpoint-configure-for-microsoft-intune")
_MICROSOFT = ("Microsoft Learn, BIOS configuration in Intune", "https://learn.microsoft.com/nb-no/mem/intune/configuration/bios-configuration")
_LOST = ("Dell BIOS Password Help: What to Do If You're Locked Out", "https://www.dell.com/support/kbdoc/en-us/000140298")

FACTS = [
    from_dell("The portal lists every managed Dell PC with its user, service tag and model. It shows the \"current and previous\" BIOS password of each, hidden until someone asks. It also puts "
              "Dell's programs into Intune at one click.", *_BROCHURE, _READ),
    from_dell("Whoever uses the portal needs Intune administrator rights.", *_PAPER, _READ),
    from_dell("Each PC gets \"a strong and unique per-device BIOS password that is automatically rotated every time it's used\".", *_ENDPOINT, _READ),
    from_dell("A small Dell program must be on each PC first, and an administrator has to install it.", *_ARTICLE, _READ),
    from_other("\"Intune generates a unique device password for each device\", and stores it. A PC that already has a BIOS password from elsewhere can't be managed this way.", *_MICROSOFT, _READ),
    from_other("\"Unenrolling the device from Intune doesn't remove the BIOS password.\" An administrator can still read it through a programming interface from Microsoft.", *_MICROSOFT, _READ),
    from_other("\"If the Intune subscription for your tenant ends, then there's no way to read or retrieve BIOS passwords. In this situation, your only option is to contact your OEM.\" Microsoft "
               "advises keeping a copy outside Intune.", *_MICROSOFT, _READ),
    from_other("One right lets a person read a single PC's password, called Read Bios Password. Reading all of them at once takes a full Intune administrator.", *_MICROSOFT, _READ),
    from_dell("For a lost BIOS password Dell asks for proof of ownership, PC by PC. \"If recovery isn't possible, motherboard replacement may be needed.\"", *_LOST, _READ),
    from_dell("Dell's program Command | Configure can clear a BIOS password, so nobody has to sit at the keyboard of each PC while it starts. \"It is not possible to clear the password without knowing the existing password.\"",
              "Dell Command | Configure 4.2, User's Guide", "https://dl.dell.com/topicspdf/command-configure-v42_users-guide_en-us.pdf", "2026-12-31"),
    from_other("An answer in Microsoft's forum names Dell's module for PowerShell scripts, which has a command for clearing a known password.",
               "Microsoft Q&A, How to clear known BIOS password (Dell)", "https://learn.microsoft.com/en-us/answers/questions/1374199/how-to-clear-known-bios-password-%28dell%29", "2026-12-31"),
    worked_out("900 PCs without a password and 100 with the old one are 1,000. One leaked password opened 100 PCs before and opens one afterwards, a thousandth of the fleet."),
    illustrative("The company with 1,000 PCs, the 100 with a common password, the 50 that are sold, the dates, and the two customers."),
]

#: What was built differently from product_specs/DellManagementPortal.md, and why.
CHANGES = [
    "A sixth step was added, in which one password gets out, because that is what the idea promises. It is the signature step.",
    "The question on the tour is about that leak. The spec's question, what becomes of the passwords when the subscription ends, is answered in the last step and in the tour's last stop.",
    "Dell's article on lost BIOS passwords answers the spec's open question: Dell asks for proof of ownership, and may have to replace the main board.",
    "Whether sold PCs stay visible in the portal was not found. The twin says that Microsoft's interface can still read them and leaves the portal open.",
]
