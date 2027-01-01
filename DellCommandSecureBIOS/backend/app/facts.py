"""What the Secure BIOS Configuration twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The company of the story: how many PCs, and how many can be given a lock.
PCS = 1000
REACHED = 900
#: Dell's limits for one PC.
SETUP_KEYS = 1
MAX_ORDER_KEYS = 7

_SHEET = ("Dell Command | Secure BIOS Configuration data sheet",
          "https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/technical-support/dell-command-secure-bios-configuration-data-sheet.pdf")
_PAPER = ("Dell Command | Secure BIOS Configuration white paper",
          "https://delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-command-secure-bios-configuration-white-paper.pdf")
_KEYS = ("Dell support article 000227845, Secure BIOS Configuration with Dell Command | Configure",
         "https://www.dell.com/support/kbdoc/en-us/000227845/dell-command-secure-bios-configuration-support-with-dell-command-configure")
_CLOUD = ("Dell support article 000502117, Secure BIOS Configuration in the cloud",
          "https://www.dell.com/support/kbdoc/en-us/000502117/dell-command-secure-bios-configuration")

FACTS = [
    from_dell("\"Whatever configuration that is being made must be signed by a private key that the BIOS will verify through a public key.\"", *_SHEET, "2026-12-30"),
    from_dell("\"BIOS passwords are stored, which implies they can be intercepted by others.\" No program has to be installed on the PC for signed orders.", *_SHEET, "2026-12-30"),
    from_dell("Every order carries a random number that \"expires as soon as any payload reaches the BIOS\", so an order cannot be played a second time.", *_SHEET, "2026-12-30"),
    from_dell("An order is made for one PC. That PC fetches it from the company's server, and no BIOS password is needed.", *_PAPER, "2026-12-30"),
    from_dell("One PC holds one key for setting up and at most seven for orders.", *_KEYS, "2026-12-30"),
    from_dell("The cloud version: the private key stays in the customer's own safe at Microsoft, and Dell has no access. A signed order can remove all keys from a PC again.",
              *_CLOUD, "2026-12-30"),
    worked_out("If the only private key is lost, no new order can be sealed. This follows from how seals work. Dell's four pages do not say what to do then, "
               "so ask Dell before you depend on one key."),
    illustrative("The company: 1,000 PCs, 100 of them too old or out of reach. Dell says that a PC needs a BIOS that knows the procedure; no list of models was found."),
    illustrative("The old way for comparison: one password for all 1,000 PCs, sent out inside the package that changes the setting."),
]

#: What was built differently from product_specs/DellCommandSecureBIOS.md, and why.
CHANGES = [
    "A sixth step was added: the same loss with a second order key in a second safe, because the spec names that remedy and the map can show it.",
    "The spec's note that an order is made for one PC is now read from Dell's white paper, which adds that the PC fetches its order from the company's server.",
    "Left open: which models know the procedure, whether a BIOS password already set is needed once, and what Dell can do when every key is lost. Four Dell pages were "
    "read on 2026-12-30 and none says.",
]
