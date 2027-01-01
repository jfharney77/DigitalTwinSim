"""What the Latitude 7455 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented company: 40 programs, sorted before the move.
PROGRAMS = 40
ARM_NOW = 22
NEED_DRIVER = 2
#: A year later: makers who shipped an Arm version, and makers who shipped an Arm driver.
PORTED = 4
DRIVERS_FIXED = 1
#: Blocks of one program that have to be translated on a start. Invented, to show the direction.
BLOCKS_FIRST = 1000
BLOCKS_AGAIN = 50

_SHOP = ("Latitude 7455, Dell shop", "https://www.dell.com/en-us/shop/laptop-computers/spd/latitude7455")
_MS = ("How emulation works on Arm, Microsoft Learn", "https://learn.microsoft.com/windows/arm/apps-on-arm-x86-emulation")
_COMPAT = ("Program compatibility settings on Arm, Microsoft Learn", "https://learn.microsoft.com/en-us/windows/arm/apps-on-arm-program-compat-troubleshooter")
_LIST = ("Dell article 000242885, compatibility of games and applications with ARM64 laptops", "https://www.dell.com/support/kbdoc/en-us/000242885")
_PRINTER = ("Dell article 000267953, HP printer cannot print from an Arm laptop",
            "https://www.dell.com/support/kbdoc/he-il/000267953/hp-printer-connected-to-latitude-or-xps-with-an-arm-processor-cannot-print")
_PROWESS = ("Prowess Consulting, Windows x64 or Windows on Arm, 2024",
            "https://prowessconsulting.com/wp-content/uploads/2024/09/230293-intel-windows-x64-or-windows-on-arm-best-user-experience-technical-research-report.pdf")

FACTS = [
    from_dell("Snapdragon X Elite X1E-80-100 with 12 cores, 32 GB of memory on the board, a 54 Wh battery and Windows 11 Pro in its ARM64 build. On sale from $2,258 to "
              "build your own, on a stored copy of the page from 2026-11-30. The page doesn't say which programs run.", *_SHOP, "2026-12-30"),
    from_other("Windows runs other processors' programs by \"just-in-time compiling blocks of x86 instructions into Arm64 instructions\". A service keeps the translated "
               "blocks for the next time.", *_MS, "2026-12-30"),
    from_other("\"Emulation only supports user mode code and doesn't support drivers. Any kernel mode components must be compiled as Arm64.\"", *_MS, "2026-12-30"),
    from_other("From Windows 11 24H2 on, translated programs can use AVX and AVX2, two groups of fast instructions that some programs insist on.", *_COMPAT, "2026-12-30"),
    from_dell("Dell keeps a list of 118 programs for its Arm laptops, the 7455 among them, each marked supported or not. Some large design programs and one security product are "
              "marked not supported. NordVPN and Cisco AnyConnect are marked supported.", *_LIST, "2026-12-30"),
    from_dell("An HP printer may not print from the 7455, because its driver \"may be incompatible with ARM processors\". The cure is a driver from HP made for ARM64.", *_PRINTER, "2026-12-30"),
    from_other("In one test of two laptops the Intel one was 13% faster in translated Lightroom Classic and up to 47% faster in translated MATLAB, and Photoshop built for Arm "
               "scored 14% higher on the Arm one. Intel paid for the test. It compares two laptops and not translation alone.", *_PROWESS, "2026-12-27"),
    worked_out("40 programs less 22 built for Arm and 2 that need a driver leaves 16 to translate. A year on: 22 + 4 + 1 = 27, 16 - 4 = 12 and 2 - 1 = 1."),
    illustrative("The company, its 40 programs and how they split, and the 1,000 and 50 blocks. No page gives a count of blocks; the two numbers only show that a second start "
                 "translates far less."),
]

#: What was built differently from product_specs/DellLatitude7455.md, and why.
CHANGES = [
    "The spec asked whether Dell keeps a list of tested software. It does, and the twin cites it. The invented VPN client carries no name, because Dell's list marks two "
    "well-known ones as supported.",
    "The first ledger row reads \"Built for this processor\" and not \"Built for Arm\", so that the panel can set the same 40 programs on an Intel laptop beside it.",
    "No page was found that gives the same program native and translated on this processor, so the twin says slower and gives no figure of its own.",
    "The shop still had the laptop with Buy buttons on a copy of 2026-11-30, the newest that would open. Check that it is still sold before showing the price as current.",
]
