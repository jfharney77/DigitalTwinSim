"""What the Keep Your Hard Drive twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The invented five years: how many drives fail, and how many of those still take an order.
FAILED = 40
ANSWERING = 14

_SHEET = ("Dell data sheet, Keep Your Hard Drive and Keep Your Component for Enterprise",
          "https://www.delltechnologies.com/resources/en-us/asset/data-sheets/services/kyhd-kyc-for-enterprise-datasheet.pdf")
_IRISH = ("Dell Ireland, Keep Your Hard Drive for Enterprise", "https://www.dell.com/en-ie/lp/hmc-keep-your-hard-drive-enterprise")
_WIPING = ("Dell's statement on wiping returned drives",
           "https://www.delltechnologies.com/asset/de-de/solutions/business-solutions/legal-pricing/customer-facing-media-sanitization-statement.pdf")
_CONTRACT = ("Dell service description, Keep Your Hard Drive", "https://i.dell.com/sites/content/shared-content/services/en/Documents/hard-drive-service-contract.pdf")
_READ = "2026-12-30"

FACTS = [
    from_dell("With the service a failed drive stays with the customer, the replacement costs nothing extra, and this holds for \"multiple failures throughout the life of your product\".", *_SHEET, _READ),
    from_dell("It is sold \"at time of system purchase or before a failure occurs\". A larger version, Keep Your Component, also covers memory, main boards, boot cards and power supplies. Both are for Dell products only and need at least Basic Support.", *_SHEET, _READ),
    from_dell("ProSupport Plus, Dell's fullest support contract, \"includes hard drive retention after replacement\".", *_IRISH, _READ),
    from_dell("Without the service, customers should see that data is \"removed, encrypted or properly sanitized\" before a drive goes back, and \"should not attempt to disable or physically destroy\" it. "
              "Drives that are damaged or not returned are charged.", *_WIPING, _READ),
    from_dell("Dell wipes the drives it uses again, by known standards, and crushes or shreds the others. It has no contractual duty to wipe a returned drive and takes no liability for data left on it.", *_WIPING, _READ),
    from_dell("With the service, \"disposal or destruction of the failed/retained hard drive\" is the customer's job.", *_CONTRACT, _READ),
    worked_out(f"{ANSWERING} of the {FAILED} broken drives still take an order and can be wiped, and {FAILED - ANSWERING} don't."),
    illustrative(f"The {FAILED} failures in five years, the {ANSWERING} drives that still answer, the server that had already lost a drive, and the two drives missing from the cupboard. "
                 "No page that was read says how many broken drives can still be wiped."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellKeepYourHardDrive.md, and why.
CHANGES = [
    "The signature step is the first one of the act, without the service, because that is where a drive can neither be wiped nor smashed. The spec said the second step makes the claim.",
    "A block for destroying the kept drives was added. Dell's service description says in so many words that this is the customer's job.",
    "No price was found, and no number of days within which a drive has to be back. The twin names neither.",
]
