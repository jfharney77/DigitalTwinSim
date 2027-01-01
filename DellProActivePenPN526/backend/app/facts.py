"""What the PN526 pen twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The kinds of signal a pen in this story can send, and a screen can listen for.
AES, WGP, MPP, USI = "AES", "WGP", "MPP", "USI"

#: Dell's two battery figures for the PN526, in months. Both are "up to".
LIFE_MONTHS = 12
LIFE_MONTHS_MPP = 8

#: The illustrative office: which kind each laptop's screen listens for.
OFFICE = {AES: 12, MPP: 12, USI: 6}

_PAGE = ("Dell Pro Active Pen PN526, product page", "https://www.dell.com/en-us/shop/p/APD/750-BBWX/")
_GUIDE = ("Dell support, How to fix a Dell Active Pen that's not working (KB 000126601)",
          "https://www.dell.com/support/kbdoc/en-in/000126601/dell-active-pen-identification-control-panel-installation-and-troubleshooting")
_OLD = ("Dell support, PN579X not working with supported Inspiron systems (KB 000134974)",
        "https://www.dell.com/support/kbdoc/en-in/000134974/dell-active-pen-pn579x-not-working-with-supported-inspiron-systems?lang=en")
_BROCHURE = ("Dell Pen Compatibility Brochure",
             "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/briefs-summaries/Dell_Pen_Compatibility_Brochure.pdf")
_MANUAL = ("Dell Pro Active Pen PN526 User's Guide, May 2026, copy at a parts dealer",
           "https://cdn.iceshop.nl/objects/mmo_146620885_1780663812_0072_3531767.pdf")
_PREMIUM = ("Dell support, Dell Pro Premium Active Pen PN7522W (KB 000197901)",
            "https://www.dell.com/support/kbdoc/en-us/000197901/dell-premier-rechargeable-active-pen-pn7522w-support-center")
_USI = ("Wikipedia, Universal Stylus Initiative", "https://en.wikipedia.org/wiki/Universal_Stylus_Initiative")
_WIKI = ("Wikipedia, Active pen", "https://en.wikipedia.org/wiki/Active_pen")

FACTS = [
    from_dell("The PN526 sends five kinds of signal: AES 1.0, AES 2.0, WGP, USI 2.0 and MPP 2.0. It costs $39.99.", *_PAGE, "2026-12-30"),
    from_dell("One AAAA battery lasts up to 12 months, and up to 8 months on laptops that use MPP.", *_PAGE, "2026-12-30"),
    from_dell("The pen is 5.5 inches long (14 cm) and weighs about 0.37 oz (10 g). Spare tips, a tool to pull the tip and a battery are in the box.", *_PAGE, "2026-12-30"),
    from_dell("4,096 steps of pressure, two buttons, a tip that can be replaced. For Windows 10, Windows 11 and ChromeOS.", *_PAGE, "2026-12-30"),
    from_dell("Dell's settings program for pens does not support this pen on laptops that use USI or MPP.", *_PAGE, "2026-12-30"),
    from_dell("\"Using the wrong protocol means the pen will not be detected at all.\"", *_GUIDE, "2026-12-30"),
    from_dell("An older pen, the PN579X, knows AES and MPP. On an Inspiron that uses MPP it does not write until both buttons have been held for two seconds.",
              *_OLD, "2026-12-30"),
    from_dell("Dell's PN5122W and PN7522W pens know AES 1.0, AES 2.0 and WGP. Its PN350M knows MPP.", *_BROCHURE, "2026-12-30"),
    from_other("The screen notices the tip at a height of 5 to 10 mm on AES. The guide names two causes for a pen that does not write, an unsupported laptop and an "
               "empty battery. It gives no way to change the kind of signal.", *_MANUAL, "2026-12-30"),
    from_other("A pen with a battery makes a signal that the touch layer of the screen picks up, and sends pressure and buttons along with it.", *_WIKI, "2026-12-28"),
    from_dell("Dell's page for the PN7522W pen calls WGP a protocol of Wacom's.", *_PREMIUM, "2026-12-31"),
    from_dell("Dell's guide for pens names the kinds: Wacom AES, WGP, Microsoft Pen Protocol, or MPP for short, and USI.", *_GUIDE, "2026-12-31"),
    from_other("USI was started in 2015 by makers of computers, pens and touch circuits together. Google, Intel, Lenovo and Samsung are among them, and the first Chromebooks with it came in 2019.", *_USI, "2026-12-31"),
    worked_out("12 + 12 + 6 = 30 laptops. Two years are 2 batteries at 12 months each, and 3 at 8 months each."),
    illustrative("The office of 30 laptops: 12 that listen for AES, 12 for MPP and 6 Chromebooks for USI. Which of Dell's laptops use which kind is not in a table that could "
                 "be read, so look it up for your own models."),
    illustrative("In the panel for trying your own numbers, the older pens are given the same battery life as the PN526."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellProActivePenPN526.md, and why.
CHANGES = [
    "The spec asked how the pen finds the right kind of signal. Dell's guide for the pen names no button and no setting, so step 4 says only that it writes and that "
    "the guide gives nothing to switch.",
    "The map shows one listening layer for each kind of laptop and not the glass in all its layers, because the idea rests on what the glass listens for.",
    "The first pen in the trace is a real one, Dell's PN5122W, which also knows WGP. No laptop in the office uses WGP, so the count is the spec's.",
    "The question is asked about the six Chromebooks. The one in the spec was already answered by the first two steps.",
]
