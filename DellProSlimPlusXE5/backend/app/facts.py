"""What the Pro Slim Plus XE5 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The XE5's time on sale at its longest, in months.
LIFE = 60
#: The two spans its forerunner promised. The XE5's sheets give no months.
TRANSITION = 9
NOTICE = 6
UNCHANGED = LIFE - TRANSITION
NOTICE_AT = UNCHANGED - NOTICE

#: How often an ordinary line gets its next model, and the chips their next generation.
ORDINARY = 12
#: What one new round of tests costs in the story, in dollars.
TEST_COST = 60_000

_XE5 = ("Dell Pro Slim Plus XE5 brochure, July 2025",
        "https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-slim-plus-xe5-product-brochure.pdf")
_TOWER = ("Dell Pro Tower Plus XE5 data sheet, July 2025",
          "https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-tower-plus-xe5-desktop-product-datasheet.pdf.external")
_MICRO = ("Dell Pro Micro Plus XE data sheet, April 2025",
          "https://www.delltechnologies.com/asset/en-us/products/desktops-and-all-in-ones/technical-support/dell-pro-micro-plus-xe-desktop-datasheet.pdf")
_XE4 = ("OptiPlex XE4, OEM spec sheet",
        "https://delltechnologies.com/asset/it-it/solutions/oem-solutions/technical-support/optiplex-xe4-sff-mt-oem-unique-spec-sheet.pdf")

FACTS = [
    from_dell("\"An extended purchase lifecycle of up to five years\", and \"managed transitions\" are counted inside it. No months are named for them.", *_XE5, "2026-12-30"),
    from_dell("\"XE platforms provide extended transitions and stability for OEM Solutions customers\", which are firms that build the PC into something of their own.",
              *_XE5, "2026-12-30"),
    from_dell("It runs in rooms of 5 to 45 °C. A dust filter, a cover for the cables and a serial port are options. The case is 303.5 x 95 x 293 mm.", *_XE5, "2026-12-30"),
    from_dell("Processors from Core Ultra 5 235 to Core Ultra 9 285. Dell publishes a schedule for new drivers and downloads.", *_XE5, "2026-12-30"),
    from_dell("The tower version makes the same promise of up to five years, again with no months for the transition.", *_TOWER, "2026-12-30"),
    from_dell("The small Micro version promises less: up to three years.", *_MICRO, "2026-12-30"),
    from_dell("The model before, the OptiPlex XE4: \"minimum three-and-a-half-year purchase life cycle\", \"a nine-month managed product transition with static CPU "
              "stability\" and \"six months in-advance visibility to key component changes\".", *_XE4, "2026-12-30"),
    illustrative("Nine months of transition and six months of notice are used here for the XE5 too. They are the XE4's figures; ask Dell for this model's in writing."),
    worked_out("Five years are 60 months. With nine for the transition, 51 are left, and notice six months earlier falls in month 45."),
    from_other("Companies that want calm can buy PCs from a program of Intel's, with \"zero hardware changes for a minimum of 15 months\".",
               "Intel Stable IT Platform Program", "https://www.intel.com/content/www/us/en/architecture-and-technology/vpro/stable-it-platform-program/overview.html?iid=SEARCH", "2026-12-31"),
    illustrative("An ordinary office PC that gets its next model every 12 months, and processors that do the same. It is a round figure for this story and has exceptions, so the panel offers 18 and 24 months too."),
    worked_out("With a change every 12 months, 60 months hold five ordinary models: one test at the start and four more. Four times $60,000 is $240,000."),
    illustrative("The blood analyser, $60,000 for a round of tests, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellProSlimPlusXE5.md, and why.
CHANGES = [
    "A step was added for the notice in month 45, because one of the spec's own tests asks that no transition starts without one.",
    "The spec's question asked for whom the PC is worth most, which the story has given away by then. The question here asks what happened in three years.",
    "The ladder of faster chips became a small gauge that counts the newer generations.",
    "How long the transition and the notice are for the XE5 stays open. Its two sheets name no months, so the XE4's are used and marked as assumed.",
    "Whether its firmware stands still was settled in part: Dell publishes a schedule for updates, so they go on and the maker decides when to take one.",
]
