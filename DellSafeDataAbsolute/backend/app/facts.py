"""What the SafeData with Absolute twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example company, how many of its laptops are stolen, and how many thieves go online.
LAPTOPS = 100
STOLEN = 5
ONLINE = 4
#: How often the program calls its server, in minutes.
CALL_MINUTES = 15

_BIOS = ("Computrace: replaced by the Absolute module in newest BIOS revisions",
         "https://www.dell.com/support/kbdoc/de-de/000142862/computrace-replaced-by-absolute-module-in-newest-bios-revisions?lang=en")
_WHAT = ("What is Absolute", "https://www.dell.com/support/kbdoc/000130396/what-is-absolute")
_SHEET = ("Dell SafeData, Absolute data sheet",
          "https://www.delltechnologies.com/asset/en-ee/products/security/technical-support/absolute-visibility-control-resilience-datasheet.pdf")
_BLOG = ("Dell, Visibility is an Absolute must for security", "https://www.dell.com/en-us/blog/visibility-is-an-absolute-must-for-security/")
_REMOVE = ("How to uninstall Absolute", "https://www.dell.com/support/kbdoc/en-us/000131245/how-to-uninstall-absolute")
_TECH = ("Absolute Home & Office, How our technology works", "https://help.eu2.absolute.com/consumer/HTML5/en/GettingStarted/Technology.htm")
_AGENT = ("Absolute, Installing and managing the Secure Endpoint Agent", "https://help.absolute.com/corporate/html5/en/Content/AgentInstallation/Introduction.htm")
_PARTNER = ("Absolute, Dell as a device manufacturer", "https://absolute.com/partners/device-manufacturers/dell")
_EVENTS = ("Absolute, events logged to a SIEM application", "https://help.absolute.com/corporate/html5/en-us/Content/PDFs/EN/ABSSIEMEventDetails.en.pdf")
_DELETE = ("Absolute, Deleting files from devices", "https://help.absolute.com/corporate/html5/en/Content/Device%20Actions/DA_DeleteFiles.htm")

FACTS = [
    from_dell("The BIOS has an entry called Absolute with three settings: enabled, disabled, and permanently disabled, which can't be changed again. New laptops come with it enabled.", *_BIOS, "2026-12-30"),
    from_dell("Enabled isn't awake. Absolute's server has to send a signed packet, and only if the BIOS accepts it is the part activated. From then on the entry is greyed out.", *_BIOS, "2026-12-30"),
    from_other("The part becomes active when the program is installed and connects to Absolute's server for the first time. The program needs an internet connection and nothing else.", *_AGENT, "2026-12-30"),
    from_other("\"A BIOS setting of Enabled only means the device is ready.\" A license and the program can be added at purchase.", *_PARTNER, "2026-12-30"),
    from_other("The program comes back \"even if the firmware is flashed, the device is reimaged, or the hard drive is replaced\". It calls in every 15 minutes. This page is about the home version.",
               *_TECH, "2026-12-30"),
    from_dell("Dell's article on Absolute lists Windows as the system it is about, and says that the program is installed again after the laptop is reimaged or the program is removed.", *_WHAT, "2026-12-30"),
    from_dell("Dell sells it under the name SafeData in three plans: Visibility, Control and Resilience. Locking a laptop and deleting its data from afar need Control or Resilience.", *_SHEET, "2026-12-30"),
    from_dell("Dell can install and enable the program at the factory. Absolute can also put back other programs, among them Dell Trusted Device, Dell Encryption and CrowdStrike.", *_BLOG, "2026-12-30"),
    from_dell("The program is removed from a laptop with \"Unenroll Device\" in Absolute's console, and not at the laptop.", *_REMOVE, "2026-12-30"),
    from_other("An order to lock a laptop is logged with date and time, and so is the moment at which the laptop reports that it is locked.", *_EVENTS, "2026-12-31"),
    from_other("The state of an order to delete files can be followed in the console's History. A laptop carries the order out the next time it connects.", *_DELETE, "2026-12-31"),
    worked_out("95 laptops that were never stolen and 5 that were make 100. Of the five, the four that go online report, so 99 report and 1 is silent."),
    illustrative("The 100 laptops, the 5 that are stolen each time, the 4 thieves who go online, and the two customers. Every thief here wipes the disk and installs Windows again."),
]

#: What was built differently from product_specs/DellSafeDataAbsolute.md, and why.
CHANGES = [
    "The signature step is the theft from the box (step 4 of the act), because the question and the id are about the condition. The spec put the claim on the step before it.",
    "The spec closes the gap by having the program planted at the factory. Absolute's help says the part wakes at the first connection to its server, and no page says that this happens at the "
    "factory. So the twin has every laptop started once and online before it goes on the shelf, and names the factory as an option to ask about.",
    "Added a sixth step in which a laptop is sold without being released. It shows the price in trust that the spec only mentions.",
    "Settled: SafeData is Dell's name on its own data sheet, with the plans Visibility, Control and Resilience. The sheet has no date that could be read.",
    "Open: what happens when a thief installs something other than Windows. The pages read describe the return only for Windows.",
    "Open: whether the part in the firmware can bring the program back without the internet. It makes no difference here, since a laptop that is offline can't report either way.",
]
